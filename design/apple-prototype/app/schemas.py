"""
智赋香江｜长者反诈 AI 助手 — 统一数据契约与 Schema 校验层 (V1.1)

本模块是全系统（A / B / C / D 四个模块）共享的单一数据契约（Single Source of Truth），
对应 SPEC.md 与 docs/03_TECH_SPEC_DRAFT.md 中的接口规范。

设计原则：
1. 零第三方强依赖：优先使用 Python 标准库（dataclasses / enum / json），确保仅装有基础环境即可运行；
   若团队后续统一引入 pydantic，可按相同字段与校验规则平滑迁移。
2. 严守字段边界：A → C 输出严格固定为 9 个字段，防止大模型输出幻觉字段或上下游字段漂移。
3. 隐私与溯源底线：禁止在脱敏结果/错误码中回显原始敏感信息，强制区分工具客观证据与模型推测。

12/22 后续改进说明：
- ToolResult.data 为宽泛 Dict[str, Any]，12/19 尚未与 B 模块锁死每个工具内部的子字段名；
  与 B 对齐后，可细化为 UrlCheckData、ScamDbData、OfficialLookupData 三个强类型子类，连工具内部字段也做强校验。
- ToolResult.sources 暂接收 List[Dict]，方便 B 模块初期直接返回从 JSON/CSV 读取的字典；
  联调稳定后可收紧为 List[SourceReference]，强制拦截缺少 organization/url/checked_date 的脏数据。
- 基于标准库 dataclasses 而非 pydantic，避免在团队确认依赖前擅改 requirements.txt；
  引入 pydantic 后可无缝切换为 BaseModel，并直接调用 .model_json_schema() 生成 JSON Schema 喂给大模型的 Structured Outputs / Function Calling。
- DEFAULT_RISK_SUMMARIES 与禁词表内联在常量里，先按 SPEC.md 草案占位；
  待 D 定稿正式三档文案（含繁/简体与粤语短句）后，可抽成独立配置文件或由 D 统一维护。
- 输入形态与 P1 字段未写死，P0 仅处理纯文字；
  P1 接入截图 OCR 或语音输入时，可平滑增加 InputPayload（区分 text/ocr_text）及对应的脱敏前置状态。
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


# =============================================================================
# 1. 枚举与常量定义（约束全系统合法取值，防止拼写错误与大模型乱造枚举）
# =============================================================================


class RiskLevel(str, Enum):
    """四档风险等级枚举（对应 SPEC.md 的三档提示 + 异常回退）。"""

    HIGH = "HIGH"                        # 高度可疑：建议停止点击、付款或提供验证码
    CHECK = "CHECK"                      # 需要进一步核实：通过自己查到的官方渠道确认
    NO_OBVIOUS_RISK = "NO_OBVIOUS_RISK"  # 暂未发现明显风险：不代表绝对安全
    UNKNOWN = "UNKNOWN"                  # 异常回退：信息不足、脱敏失败或关键工具/模型不可用


class ToolName(str, Enum):
    """P0 阶段允许 Agent 调用的离线工具白名单（对应 B 模块的三个工具）。"""

    URL_CHECK = "url_check"
    SEARCH_SCAM_DB = "search_scam_db"
    LOOKUP_OFFICIAL = "lookup_official"


class ToolExecutionStatus(str, Enum):
    """单个工具的实际执行状态（须如实反映，模拟结果不得冒充真实查询）。"""

    SUCCESS = "success"  # 工具已执行且成功返回
    FAILED = "failed"    # 工具执行失败、超时或数据文件异常
    NOT_RUN = "not_run"  # 本次分析未调用该工具（如 Mock 模式或未触发）


class EvidenceSourceType(str, Enum):
    """证据来源类别（对应 docs/09_PRIVACY_AND_SAFETY.md，防止模型推测伪装成官方事实）。"""

    URL_CHECK = "url_check"              # 本地 URL / 域名规则检查
    SCAM_DB = "scam_db"                  # 本地香港诈骗案例库检索
    OFFICIAL_SOURCE = "official_source"  # 本地官方来源白名单核对
    MODEL = "model"                      # 模型生成的语义分析解释
    MOCK = "mock"                        # 演示模式下的模拟证据


class ConfidenceLevel(str, Enum):
    """证据置信度枚举。"""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


# D 模組在 docs/17_COPY_REVIEW.md 定稿的繁體長者提示口徑（與 C 模組 ui/texts.py 一致）
DEFAULT_RISK_SUMMARIES: Dict[str, str] = {
    RiskLevel.HIGH.value: "高度可疑。請先停手，不要按連結、轉帳或提供驗證碼。",
    RiskLevel.CHECK.value: "需要核實。請用自己找到的官方電話查詢。",
    RiskLevel.NO_OBVIOUS_RISK.value: "暫未發現明顯風險。仍請核對發訊人和內容。",
    RiskLevel.UNKNOWN.value: "暫時無法判斷。請先暫停操作，找可信任的人幫忙核實。",
}

# PRD 禁止出現的絕對化安全表述（繁簡兼顧，用於輸出合規校驗）
FORBIDDEN_ABSOLUTE_PHRASES: tuple[str, ...] = (
    "百分百安全",
    "100%安全",
    "绝对安全",
    "絕對安全",
    "绝对不是诈骗",
    "絕對不是詐騙",
    "完全安全",
)


# =============================================================================
# 2. 隐私脱敏契约（privacy.py -> agent/）
# =============================================================================


@dataclass
class RedactionResult:
    """
    本地隐私脱敏函数的统一返回结构：redact_sensitive_text(text) -> RedactionResult

    安全约束：
    - 仅保存脱敏后的文本和命中的规则类型，严禁包含原始敏感值（如完整 HKID、手机号、银行卡号）。
    - 若 ok=False，A 模块编排器必须触发熔断，停止向外部模型发送任何文本。
    """

    ok: bool                                      # 脱敏是否成功执行
    redacted_text: str                            # 脱敏后的文本（脱敏失败时应为空字符串）
    matched_types: List[str] = field(default_factory=list)  # 命中的脱敏规则类型，如 ["hkid", "phone"]
    redaction_counts: Dict[str, int] = field(default_factory=dict)  # 各类型实际遮盖次数（不含明文）
    error_code: Optional[str] = None              # 失败时的脱敏错误码（不含原文）
    note: str = "僅覆蓋明確格式欄位（如香港身份證、電話、銀行卡、驗證碼），不保證識別自由文本中的姓名。"

    def validate(self) -> None:
        if not isinstance(self.ok, bool):
            raise ValueError("RedactionResult.ok 必须是布尔值")
        if not isinstance(self.redacted_text, str):
            raise ValueError("RedactionResult.redacted_text 必须是字符串")
        if not isinstance(self.redaction_counts, dict):
            raise ValueError("RedactionResult.redaction_counts 必须是字典")
        if not self.ok and not self.error_code:
            raise ValueError("脱敏失败（ok=False）时必须提供 error_code")

    def to_dict(self) -> Dict[str, Any]:
        self.validate()
        return asdict(self)


# =============================================================================
# 3. 离线取证工具契约（B 模块 tools/ -> A 模块 agent/）
# =============================================================================


@dataclass
class SourceReference:
    """
    官方引用来源结构（SPEC.md 要求每条外部来源必须保留机构、标题、官方 URL 和核查日期）。
    """

    organization: str  # 官方机构名称，如 "香港警务处（防骗视伏器）"
    title: str         # 来源页面或通报标题
    url: str           # 官方可追溯 URL
    checked_date: str  # 团队核查日期，格式建议 YYYY-MM-DD

    def validate(self) -> None:
        for attr in ("organization", "title", "url", "checked_date"):
            val = getattr(self, attr)
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f"SourceReference.{attr} 不能为空")

    def to_dict(self) -> Dict[str, Any]:
        self.validate()
        return asdict(self)


@dataclass
class ToolResult:
    """
    B 模块三个离线工具（url_check / search_scam_db / lookup_official）的统一返回契约。

    标准 JSON 形态（对应 SPEC.md）：
    {"ok": true, "tool": "lookup_official", "data": {"matches": []}, "sources": [], "error": null}
    """

    ok: bool                                                    # 工具调用是否成功（未命中但查询正常仍为 True）
    tool: str                                                   # 工具名，必须属于 ToolName 白名单
    data: Dict[str, Any] = field(default_factory=dict)          # 工具返回的结构化业务数据
    sources: List[Dict[str, Any]] = field(default_factory=list) # 官方出处列表（元素结构对齐 SourceReference）
    error: Optional[str] = None                                 # 失败时仅填不含用户原文的错误码，成功时为 None

    def validate(self) -> None:
        valid_tools = {t.value for t in ToolName}
        if self.tool not in valid_tools:
            raise ValueError(f"非法工具名 '{self.tool}'，允许值: {sorted(valid_tools)}")
        if not isinstance(self.ok, bool):
            raise ValueError("ToolResult.ok 必须是布尔值")
        if not isinstance(self.data, dict):
            raise ValueError("ToolResult.data 必须是字典")
        if not isinstance(self.sources, list):
            raise ValueError("ToolResult.sources 必须是列表")
        if not self.ok and not self.error:
            raise ValueError("工具执行失败（ok=False）时必须提供 error 错误码")
        if self.ok and self.error is not None:
            raise ValueError("工具执行成功（ok=True）时 error 应为 None")

    def to_dict(self) -> Dict[str, Any]:
        self.validate()
        return asdict(self)

    def to_json(self, ensure_ascii: bool = False) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=ensure_ascii)


# =============================================================================
# 4. 风险分析结果契约（A 模块 agent/ -> C 模块 ui/，严格 9 个顶层字段）
# =============================================================================


@dataclass
class EvidenceItem:
    """
    单条可解释证据（展示给长者与评审，证明“为什么判断可疑”）。
    """

    source_type: str                # 来源类别，必须属于 EvidenceSourceType
    label: str                      # 简短证据标题（如 "发现仿冒香港邮政域名"）
    detail: str                     # 具体说明（不可把模型推测写成官方已确认）
    source_url: Optional[str] = None  # 官方出处链接；无外部链接时为 None
    confidence: str = ConfidenceLevel.MEDIUM.value  # 置信度：high / medium / low

    def validate(self) -> None:
        valid_sources = {s.value for s in EvidenceSourceType}
        if self.source_type not in valid_sources:
            raise ValueError(f"非法 source_type '{self.source_type}'，允许值: {sorted(valid_sources)}")
        valid_conf = {c.value for c in ConfidenceLevel}
        if self.confidence not in valid_conf:
            raise ValueError(f"非法 confidence '{self.confidence}'，允许值: {sorted(valid_conf)}")
        if not self.label.strip() or not self.detail.strip():
            raise ValueError("EvidenceItem.label 和 detail 均不能为空")

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "EvidenceItem":
        item = cls(
            source_type=raw["source_type"],
            label=raw["label"],
            detail=raw["detail"],
            source_url=raw.get("source_url"),
            confidence=raw.get("confidence", ConfidenceLevel.MEDIUM.value),
        )
        item.validate()
        return item


@dataclass
class ToolStatusMap:
    """
    记录本次分析中三个离线工具的实际执行状态，供 C 端透明展示。
    """

    url_check: str = ToolExecutionStatus.NOT_RUN.value
    search_scam_db: str = ToolExecutionStatus.NOT_RUN.value
    lookup_official: str = ToolExecutionStatus.NOT_RUN.value

    def validate(self) -> None:
        valid_status = {s.value for s in ToolExecutionStatus}
        for tool_field in ("url_check", "search_scam_db", "lookup_official"):
            val = getattr(self, tool_field)
            if val not in valid_status:
                raise ValueError(
                    f"tool_status.{tool_field} 状态非法 '{val}'，允许值: {sorted(valid_status)}"
                )

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "ToolStatusMap":
        status = cls(
            url_check=raw.get("url_check", ToolExecutionStatus.NOT_RUN.value),
            search_scam_db=raw.get("search_scam_db", ToolExecutionStatus.NOT_RUN.value),
            lookup_official=raw.get("lookup_official", ToolExecutionStatus.NOT_RUN.value),
        )
        status.validate()
        return status


@dataclass
class AnalysisResult:
    """
    A 模块 analyze_message(text) 的最终统一输出结构，供 C 模块直接消费。

    严格包含 SPEC.md 与 docs/03_TECH_SPEC_DRAFT.md 约定的 9 个顶层字段，不另造字段：
    1. risk_level      : 风险等级（HIGH / CHECK / NO_OBVIOUS_RISK / UNKNOWN）
    2. summary         : 面向长者的简短风险结论
    3. evidence        : 可追溯证据列表
    4. recommendations : 下一步安全核实建议列表
    5. voice_text      : 供粤语 TTS 朗读的脱敏短提示（不含个人资料）
    6. guardian_alert  : 是否触发模拟守护人预警卡片（仅 HIGH 时应为 True）
    7. limitations     : 本次判断的局限性与未核验说明
    8. tool_status     : 三个离线工具的实际执行状态
    9. is_mock         : 是否为演示/Mock 输出（True 时前端须醒目标注「演示模式」）
    """

    risk_level: str
    summary: str
    evidence: List[EvidenceItem]
    recommendations: List[str]
    voice_text: str
    guardian_alert: bool
    limitations: List[str]
    tool_status: ToolStatusMap
    is_mock: bool

    def validate(self) -> None:
        # 1. 校验风险等级枚举
        valid_levels = {lvl.value for lvl in RiskLevel}
        if self.risk_level not in valid_levels:
            raise ValueError(f"非法 risk_level '{self.risk_level}'，允许值: {sorted(valid_levels)}")

        # 2. 校验基础文案与合规红线（禁止出现绝对安全承诺）
        if not isinstance(self.summary, str) or not self.summary.strip():
            raise ValueError("AnalysisResult.summary 不能为空")
        for phrase in FORBIDDEN_ABSOLUTE_PHRASES:
            if phrase in self.summary or phrase in self.voice_text:
                raise ValueError(f"输出文案包含禁止的绝对化表述: '{phrase}'")

        # 3. 校验列表字段与嵌套对象
        if not isinstance(self.evidence, list):
            raise ValueError("AnalysisResult.evidence 必须是列表")
        for item in self.evidence:
            if not isinstance(item, EvidenceItem):
                raise ValueError("evidence 元素必须是 EvidenceItem 实例")
            item.validate()

        if not isinstance(self.recommendations, list) or not self.recommendations:
            raise ValueError("AnalysisResult.recommendations 必须为非空建议列表")
        if not isinstance(self.limitations, list):
            raise ValueError("AnalysisResult.limitations 必须是列表")
        if not isinstance(self.voice_text, str) or not self.voice_text.strip():
            raise ValueError("AnalysisResult.voice_text 不能为空")

        # 4. 校验守护人预警逻辑（SPEC.md: 仅高风险触发模拟守护人卡片）
        if not isinstance(self.guardian_alert, bool):
            raise ValueError("AnalysisResult.guardian_alert 必须是布尔值")
        if self.guardian_alert and self.risk_level != RiskLevel.HIGH.value:
            raise ValueError("仅当 risk_level 为 HIGH 时，guardian_alert 才可为 True")

        # 5. 校验工具状态与 Mock 标记
        if not isinstance(self.tool_status, ToolStatusMap):
            raise ValueError("AnalysisResult.tool_status 必须是 ToolStatusMap 实例")
        self.tool_status.validate()

        if not isinstance(self.is_mock, bool):
            raise ValueError("AnalysisResult.is_mock 必须是布尔值")

    def to_dict(self) -> Dict[str, Any]:
        """校验后导出为严格 9 键的标准字典。"""
        self.validate()
        return asdict(self)

    def to_json(self, indent: int = 2, ensure_ascii: bool = False) -> str:
        """校验后序列化为 JSON 字符串（供 CLI 输出、日志摘要或测试断言使用）。"""
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=ensure_ascii)

    @classmethod
    def from_dict(cls, raw: Dict[str, Any]) -> "AnalysisResult":
        """从字典反序列化并强制执行 Schema 校验（常用于校验模型输出 JSON）。"""
        expected_keys = {
            "risk_level",
            "summary",
            "evidence",
            "recommendations",
            "voice_text",
            "guardian_alert",
            "limitations",
            "tool_status",
            "is_mock",
        }
        extra_keys = set(raw.keys()) - expected_keys
        missing_keys = expected_keys - set(raw.keys())
        if missing_keys:
            raise ValueError(f"AnalysisResult 缺少必要字段: {sorted(missing_keys)}")
        if extra_keys:
            raise ValueError(f"AnalysisResult 包含未定义字段（禁止另造字段）: {sorted(extra_keys)}")

        result = cls(
            risk_level=raw["risk_level"],
            summary=raw["summary"],
            evidence=[EvidenceItem.from_dict(e) for e in raw["evidence"]],
            recommendations=list(raw["recommendations"]),
            voice_text=raw["voice_text"],
            guardian_alert=raw["guardian_alert"],
            limitations=list(raw["limitations"]),
            tool_status=ToolStatusMap.from_dict(raw["tool_status"]),
            is_mock=raw["is_mock"],
        )
        result.validate()
        return result


# =============================================================================
# 5. 便捷工厂函数（用于异常降级与 12/19 首轮 Mock CLI 验收）
# =============================================================================


def build_unknown_fallback(
    reason: str,
    tool_status: Optional[ToolStatusMap] = None,
    is_mock: bool = False,
    summary: Optional[str] = None,
    recommendations: Optional[List[str]] = None,
) -> AnalysisResult:
    """
    當脫敏失敗、輸入超長、模型逾時或關鍵工具不可用時，生成合法的 UNKNOWN 回退結果，
    對齊 docs/17_COPY_REVIEW.md 繁體口徑，確保系統優雅降級。
    """
    result = AnalysisResult(
        risk_level=RiskLevel.UNKNOWN.value,
        summary=summary or DEFAULT_RISK_SUMMARIES[RiskLevel.UNKNOWN.value],
        evidence=[],
        recommendations=recommendations or [
            "請先暫停操作，不要按連結、轉帳或提供驗證碼",
            "找可信任的人或用自己找到的官方電話幫忙核實",
        ],
        voice_text="暫時判斷唔到，停一停，搵信得過嘅人幫手。",
        guardian_alert=False,
        limitations=[reason],
        tool_status=tool_status or ToolStatusMap(),
        is_mock=is_mock,
    )
    result.validate()
    return result


def build_mock_sample() -> AnalysisResult:
    """
    返回對齊 docs/17_COPY_REVIEW.md 的繁體演示樣例（無密鑰即可運行驗證）。
    """
    result = AnalysisResult(
        risk_level=RiskLevel.HIGH.value,
        summary=DEFAULT_RISK_SUMMARIES[RiskLevel.HIGH.value],
        evidence=[
            EvidenceItem(
                source_type=EvidenceSourceType.MOCK.value,
                label="演示樣例中對方催促立即繳費",
                detail="演示模式，以下為模擬結果；未執行真實工具查詢。",
                source_url=None,
                confidence=ConfidenceLevel.MEDIUM.value,
            )
        ],
        recommendations=[
            "不要按連結、轉帳或提供驗證碼",
            "用自己找到的官方電話或網站核實",
        ],
        voice_text="呢個訊息好可疑，唔好撳連結，唔好過數。",
        guardian_alert=True,
        limitations=["演示模式，以下為模擬結果；本次未能確認發訊號碼是否已被官方列入詐騙名單。"],
        tool_status=ToolStatusMap(),
        is_mock=True,
    )
    result.validate()
    return result


if __name__ == "__main__":
    # 直接运行 `python3 Schemas.py` 可快速自检 Schema 序列化与校验是否正常
    print(build_mock_sample().to_json())
