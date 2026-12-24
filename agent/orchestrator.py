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

# 允许调用的工具白名单（禁止 shell、任意 Python 执行、任意 URL fetch）
ALLOWED_TOOLS = frozenset(t.value for t in ToolName)
MAX_TOOL_ROUNDS = 4
DEFAULT_TOOL_TIMEOUT_SECONDS = 5.0

_SYSTEM_PROMPT = (
    "你是香港长者反诈 AI 助手。请严格根据脱敏后的消息和离线工具返回的客观证据，"
    "输出符合 9 字段契约的 JSON（risk_level 只能为 HIGH/CHECK/NO_OBVIOUS_RISK/UNKNOWN）。"
    "规则：1) 不得编造未执行的工具证据，不得伪装成官方或警方通报；"
    "2) 禁止出现“百分百安全”“绝对不是诈骗”等绝对化表述；"
    "3) 仅当 risk_level 为 HIGH 时 guardian_alert 才可为 true；"
    "4) voice_text 须为简短、无个人资料的粤语提醒。"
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
    """从 url_check 结果或脱敏文本中提取首个待查域名，供 lookup_official 使用。"""
    if url_result and url_result.ok:
        domains = url_result.data.get("domains") or url_result.data.get("extracted_domains")
        if isinstance(domains, list) and domains:
            first = domains[0]
            if isinstance(first, str) and first.strip():
                return first.strip().lower()
            if isinstance(first, dict) and first.get("domain"):
                return str(first["domain"]).strip().lower()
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
    A 模块对外唯一主函数：接收长者端文字输入，返回经 schemas.py 校验的 9 字段 AnalysisResult。
    """
    effective_config = config or load_model_config()
    adapter = ModelProviderAdapter(effective_config)

    # 第一步：强制本地脱敏；失败即熔断，绝不外发
    redaction = redact_sensitive_text(text)
    if not redaction.ok:
        return build_unknown_fallback(
            reason=f"本地隐私脱敏失败（{redaction.error_code}），为保护个人资料已中止分析。",
            tool_status=ToolStatusMap(),
            is_mock=adapter.is_mock,
        )

    # 第二步：收集白名单内的真实离线工具（Mock 与真实模型模式共用同一条离线取证流水线）
    active_tools = tools if tools is not None else _discover_default_tools()
    filtered_tools = {k: v for k, v in active_tools.items() if k in ALLOWED_TOOLS}

    if not redaction.redacted_text.strip():
        return build_unknown_fallback(
            reason="输入内容为空，暂时无法判断。",
            tool_status=ToolStatusMap(),
            is_mock=adapter.is_mock,
        )

    tool_outputs, status_map, _audit_log = _run_fixed_tool_pipeline(
        redacted_text=redaction.redacted_text,
        tools=filtered_tools,
        tool_timeout_seconds=tool_timeout_seconds,
    )

    # 第三步：无密钥 Mock 模式基于真实离线工具结果生成可演示 JSON
    if adapter.is_mock:
        return run_mock_analysis(
            redacted_text=redaction.redacted_text,
            redacted_types=redaction.matched_types,
            tool_outputs=tool_outputs,
            tool_status=status_map,
        )

    user_payload = {
        "redacted_message": redaction.redacted_text,
        "redacted_types": redaction.matched_types,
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
            reason=f"模型服务暂时不可用（{resp.error_code}），已触发安全降级。",
            tool_status=status_map,
            is_mock=False,
        )

    try:
        parsed_json = json.loads(resp.content)
        # 强制用真实工具执行状态覆盖模型输出，防止模型虚报工具状态
        parsed_json["tool_status"] = {
            "url_check": status_map.url_check,
            "search_scam_db": status_map.search_scam_db,
            "lookup_official": status_map.lookup_official,
        }
        parsed_json["is_mock"] = False
        return AnalysisResult.from_dict(parsed_json)
    except (json.JSONDecodeError, ValueError, TypeError, KeyError):
        return build_unknown_fallback(
            reason="模型输出格式不符合安全契约，已触发安全降级。",
            tool_status=status_map,
            is_mock=False,
        )
