"""
智赋香江｜A 模块核心编排器 (Orchestrator)

核心入口：analyze_message(text: str) -> AnalysisResult

执行链路（对应 SPEC.md 与 docs/03_TECH_SPEC_DRAFT.md）：
1. 本地脱敏（privacy.redact_sensitive_text）：脱敏失败立即熔断返回 UNKNOWN，绝不外发。
2. 路由判断：
   - MODEL_PROVIDER=mock（默认）：走无密钥 Mock 分析，直接输出合法 9 字段 JSON。
   - 真实模型模式：
     a. 仅在白名单工具（url_check / search_scam_db / lookup_official）内执行有限轮次调用，
        并施加单工具超时保护；
     b. 若未配置 Function Calling 或工具编排异常，自动走固定流水线 Fallback；
     c. 严格记录每个工具的真实执行状态（success / failed / not_run），禁止模型伪造；
     d. 若外部模型超时、报错或返回非法 JSON，优雅降级到 UNKNOWN。
3. 零明文日志：仅记录工具名、耗时、状态和错误码，不记录用户原始短信。
"""

from __future__ import annotations

import json
import re
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from agent.mock import run_mock_analysis
from agent.provider import ModelConfig, ModelProviderAdapter, load_model_config
from privacy import redact_sensitive_text

try:
    from schemas import (
        AnalysisResult,
        ToolExecutionStatus,
        ToolName,
        ToolResult,
        ToolStatusMap,
        build_unknown_fallback,
    )
except ImportError:
    from Schemas import (
        AnalysisResult,
        ToolExecutionStatus,
        ToolName,
        ToolResult,
        ToolStatusMap,
        build_unknown_fallback,
    )

# 允許調用的工具白名單（禁止 shell、任意 Python 執行、任意 URL fetch）
ALLOWED_TOOLS = frozenset(t.value for t in ToolName)
MAX_TOOL_ROUNDS = 4
DEFAULT_TOOL_TIMEOUT_SECONDS = 5.0
# 與 C 模組 ui/texts.py（MAX_INPUT_CHARS = 2000）對齊的輸入字數上限
MAX_INPUT_CHARS = 2000

_SYSTEM_PROMPT = (
    "你是香港長者防騙 AI 助手。請嚴格根據本地脫敏後的訊息與離線工具返回的客觀證據，"
    "以繁體中文輸出符合 9 字段契約的 JSON（risk_level 只能為 HIGH/CHECK/NO_OBVIOUS_RISK/UNKNOWN）。"
    "規則：1) summary、evidence、recommendations、limitations 須使用繁體中文，並對齊香港長者提示口徑；"
    "2) 不得編造未執行的工具證據，不得偽裝成官方或警方通報，未命中不得寫成安全證據；"
    "3) 禁止出現「百分百安全」「絕對安全」「絕對不是詐騙」等絕對化表述；"
    "4) 僅當 risk_level 為 HIGH 時 guardian_alert 才可為 true；"
    "5) voice_text 須為簡短、不含個人資料的香港粵語提醒。"
)


@dataclass
class ToolAuditRecord:
    """单次工具调用的脱敏审计日志（不记录用户原始输入）。"""

    tool: str
    status: str
    duration_ms: int
    error_code: Optional[str] = None


def _discover_default_tools() -> Dict[str, Callable[..., Any]]:
    """
    尝试动态发现 B 模块的离线工具；若 B 模块尚未合并，返回空字典并在状态中标记 not_run。
    """
    discovered: Dict[str, Callable[..., Any]] = {}
    candidates = (
        (ToolName.URL_CHECK.value, "tools.url_check", "url_check"),
        (ToolName.SEARCH_SCAM_DB.value, "tools.scam_db", "search_scam_db"),
        (ToolName.LOOKUP_OFFICIAL.value, "tools.official_lookup", "lookup_official"),
    )
    for tool_name, module_path, func_name in candidates:
        try:
            mod = __import__(module_path, fromlist=[func_name])
            fn = getattr(mod, func_name, None)
            if callable(fn):
                discovered[tool_name] = fn
        except ImportError:
            continue
    return discovered


def _run_tool_safely(
    tool_name: str,
    tool_fn: Callable[..., Any],
    timeout_seconds: float,
    *args: Any,
    **kwargs: Any,
) -> tuple[ToolResult, ToolAuditRecord]:
    """
    在白名单与超时保护下执行单个离线工具，确保任何异常都转为结构化 ToolResult。
    """
    start = time.monotonic()
    if tool_name not in ALLOWED_TOOLS:
        elapsed = int((time.monotonic() - start) * 1000)
        res = ToolResult(ok=False, tool=ToolName.URL_CHECK.value, data={}, sources=[], error="TOOL_NOT_ALLOWED")
        return res, ToolAuditRecord(tool=tool_name, status="failed", duration_ms=elapsed, error_code="TOOL_NOT_ALLOWED")

    try:
        # 使用守护线程 + Event.wait 实现真正非阻塞超时：
        # 超时后立刻返回 TOOL_TIMEOUT，避免 ThreadPoolExecutor.__exit__ 默认 shutdown(wait=True)
        # 导致调用方继续干等已超时工具线程结束。
        result_holder: Dict[str, Any] = {}
        done_event = threading.Event()

        def _worker() -> None:
            try:
                result_holder["value"] = tool_fn(*args, **kwargs)
            except Exception as exc:  # noqa: BLE001
                result_holder["error"] = exc
            finally:
                done_event.set()

        worker = threading.Thread(target=_worker, daemon=True)
        worker.start()
        if not done_event.wait(timeout=timeout_seconds):
            elapsed = int((time.monotonic() - start) * 1000)
            err = ToolResult(ok=False, tool=tool_name, data={}, sources=[], error="TOOL_TIMEOUT")
            return err, ToolAuditRecord(tool=tool_name, status="failed", duration_ms=elapsed, error_code="TOOL_TIMEOUT")

        if "error" in result_holder:
            raise result_holder["error"]
        raw_res = result_holder.get("value")

        elapsed = int((time.monotonic() - start) * 1000)
        if isinstance(raw_res, ToolResult):
            raw_res.validate()
            status = ToolExecutionStatus.SUCCESS.value if raw_res.ok else ToolExecutionStatus.FAILED.value
            return raw_res, ToolAuditRecord(tool=tool_name, status=status, duration_ms=elapsed, error_code=raw_res.error)
        if isinstance(raw_res, dict):
            parsed = ToolResult(
                ok=bool(raw_res.get("ok", False)),
                tool=str(raw_res.get("tool", tool_name)),
                data=dict(raw_res.get("data", {})),
                sources=list(raw_res.get("sources", [])),
                error=raw_res.get("error"),
            )
            parsed.validate()
            status = ToolExecutionStatus.SUCCESS.value if parsed.ok else ToolExecutionStatus.FAILED.value
            return parsed, ToolAuditRecord(tool=tool_name, status=status, duration_ms=elapsed, error_code=parsed.error)

        err = ToolResult(ok=False, tool=tool_name, data={}, sources=[], error="INVALID_TOOL_RETURN_TYPE")
        return err, ToolAuditRecord(tool=tool_name, status="failed", duration_ms=elapsed, error_code="INVALID_TOOL_RETURN_TYPE")

    except Exception:
        elapsed = int((time.monotonic() - start) * 1000)
        err = ToolResult(ok=False, tool=tool_name, data={}, sources=[], error="TOOL_EXECUTION_ERROR")
        return err, ToolAuditRecord(tool=tool_name, status="failed", duration_ms=elapsed, error_code="TOOL_EXECUTION_ERROR")


def _extract_first_domain(url_result: Optional[ToolResult], redacted_text: str) -> Optional[str]:
    """
    從 url_check 結果或脫敏文本中提取優先待查域名，供 lookup_official 使用：
    - 優先挑選可疑或未命中官方白名單的域名，防止騙徒以「官網連結＋釣魚連結」掩護繞過；
    - 若 url_check 已成功運行但未提取到合法域名（如純畸形連結），不再用正則強塞畸形主機名以免誤觸 failed。
    """
    if url_result and url_result.ok:
        urls_found = url_result.data.get("urls_found")
        if isinstance(urls_found, list) and urls_found:
            for item in urls_found:
                if isinstance(item, dict) and item.get("suspicious") and item.get("domain"):
                    return str(item["domain"]).strip().lower()
            for item in urls_found:
                if isinstance(item, dict) and not item.get("is_official_whitelist") and item.get("domain"):
                    return str(item["domain"]).strip().lower()
        domains = url_result.data.get("domains") or url_result.data.get("extracted_domains")
        if isinstance(domains, list) and domains:
            first = domains[0]
            if isinstance(first, str) and first.strip():
                return first.strip().lower()
            if isinstance(first, dict) and first.get("domain"):
                return str(first["domain"]).strip().lower()
        return None
    match = re.search(r"https?://([^/\s:?#]+)", redacted_text, re.IGNORECASE)
    return match.group(1).lower() if match else None


def _run_fixed_tool_pipeline(
    redacted_text: str,
    tools: Dict[str, Callable[..., Any]],
    tool_timeout_seconds: float,
) -> tuple[Dict[str, Dict[str, Any]], ToolStatusMap, List[ToolAuditRecord]]:
    """
    固定编排流水线（最多 3 轮，严守 MAX_TOOL_ROUNDS 上限）：
    依次调用 url_check -> search_scam_db -> lookup_official，并记录真实状态。
    """
    tool_outputs: Dict[str, Dict[str, Any]] = {}
    status_map = ToolStatusMap()
    audit_log: List[ToolAuditRecord] = []
    rounds = 0

    # 1. url_check
    url_res: Optional[ToolResult] = None
    if ToolName.URL_CHECK.value in tools and rounds < MAX_TOOL_ROUNDS:
        rounds += 1
        url_res, rec = _run_tool_safely(
            ToolName.URL_CHECK.value, tools[ToolName.URL_CHECK.value], tool_timeout_seconds, redacted_text
        )
        tool_outputs[ToolName.URL_CHECK.value] = url_res.to_dict()
        status_map.url_check = rec.status
        audit_log.append(rec)

    # 2. search_scam_db
    if ToolName.SEARCH_SCAM_DB.value in tools and rounds < MAX_TOOL_ROUNDS:
        rounds += 1
        db_res, rec = _run_tool_safely(
            ToolName.SEARCH_SCAM_DB.value, tools[ToolName.SEARCH_SCAM_DB.value], tool_timeout_seconds, redacted_text, k=3
        )
        tool_outputs[ToolName.SEARCH_SCAM_DB.value] = db_res.to_dict()
        status_map.search_scam_db = rec.status
        audit_log.append(rec)

    # 3. lookup_official（仅当消息中提取到域名时运行）
    domain = _extract_first_domain(url_res, redacted_text)
    if domain and ToolName.LOOKUP_OFFICIAL.value in tools and rounds < MAX_TOOL_ROUNDS:
        rounds += 1
        off_res, rec = _run_tool_safely(
            ToolName.LOOKUP_OFFICIAL.value, tools[ToolName.LOOKUP_OFFICIAL.value], tool_timeout_seconds, domain
        )
        tool_outputs[ToolName.LOOKUP_OFFICIAL.value] = off_res.to_dict()
        status_map.lookup_official = rec.status
        audit_log.append(rec)

    return tool_outputs, status_map, audit_log


def analyze_message(
    text: str,
    *,
    config: Optional[ModelConfig] = None,
    tools: Optional[Dict[str, Callable[..., Any]]] = None,
    tool_timeout_seconds: float = DEFAULT_TOOL_TIMEOUT_SECONDS,
) -> AnalysisResult:
    """
    A 模組對外唯一主函數：接收長者端文字輸入，返回經 schemas.py 校驗的 9 字段 AnalysisResult。
    """
    effective_config = config or load_model_config()
    adapter = ModelProviderAdapter(effective_config)

    # 第零步：輸入長度守衛（與 C 模組 MAX_INPUT_CHARS = 2000 及 docs/17 繁體口徑一致）
    if isinstance(text, str) and len(text) > MAX_INPUT_CHARS:
        return build_unknown_fallback(
            reason=f"訊息太長，請分段檢查（最多支援 {MAX_INPUT_CHARS} 字）。",
            tool_status=ToolStatusMap(),
            is_mock=adapter.is_mock,
            summary="訊息太長，請分段檢查。",
            recommendations=[
                f"請將訊息分成 {MAX_INPUT_CHARS} 字以內的段落再逐段檢查",
                "切勿急於按連結、轉帳或提供驗證碼",
            ],
        )

    # 第一步：強制本地脫敏；失敗即熔斷，絕不外發
    redaction = redact_sensitive_text(text)
    if not redaction.ok:
        return build_unknown_fallback(
            reason=f"本地個人資料脫敏失敗（{redaction.error_code}），已停止外發並暫停分析。",
            tool_status=ToolStatusMap(),
            is_mock=adapter.is_mock,
        )

    if not redaction.redacted_text.strip():
        return build_unknown_fallback(
            reason="請先貼上訊息，目前輸入為空，暫時無法判斷。",
            tool_status=ToolStatusMap(),
            is_mock=adapter.is_mock,
            summary="請先貼上訊息。",
        )

    # 第二步：收集白名單內的真實離線工具（Mock 與真實模型模式共用同一條離線取證流水線）
    active_tools = tools if tools is not None else _discover_default_tools()
    filtered_tools = {k: v for k, v in active_tools.items() if k in ALLOWED_TOOLS}

    tool_outputs, status_map, _audit_log = _run_fixed_tool_pipeline(
        redacted_text=redaction.redacted_text,
        tools=filtered_tools,
        tool_timeout_seconds=tool_timeout_seconds,
    )

    # 第三步：無密鑰 Mock 模式基於真實離線工具結果生成繁體可演示 JSON
    if adapter.is_mock:
        return run_mock_analysis(
            redacted_text=redaction.redacted_text,
            redacted_types=redaction.matched_types,
            redaction_counts=redaction.redaction_counts,
            tool_outputs=tool_outputs,
            tool_status=status_map,
        )

    user_payload = {
        "redacted_message": redaction.redacted_text,
        "redacted_types": redaction.matched_types,
        "redaction_counts": redaction.redaction_counts,
        "tool_results": tool_outputs,
        "tool_status": {
            "url_check": status_map.url_check,
            "search_scam_db": status_map.search_scam_db,
            "lookup_official": status_map.lookup_official,
        },
    }

    resp = adapter.chat_json(
        [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
        ]
    )

    if not resp.ok or not resp.content:
        return build_unknown_fallback(
            reason=f"今次未能完成檢查：模型服務暫時不可用（{resp.error_code}），已安全降級。",
            tool_status=status_map,
            is_mock=False,
        )

    try:
        parsed_json = json.loads(resp.content)
        # 強制用真實工具執行狀態覆蓋模型輸出，防止模型虛報工具狀態
        parsed_json["tool_status"] = {
            "url_check": status_map.url_check,
            "search_scam_db": status_map.search_scam_db,
            "lookup_official": status_map.lookup_official,
        }
        parsed_json["is_mock"] = False
        return AnalysisResult.from_dict(parsed_json)
    except (json.JSONDecodeError, ValueError, TypeError, KeyError):
        return build_unknown_fallback(
            reason="今次未能完成檢查：模型輸出格式不符合安全契約，已安全降級。",
            tool_status=status_map,
            is_mock=False,
        )
