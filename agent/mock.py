"""
智赋香江｜无密钥 Mock 风险推理模块

用途：
- 满足 12/19 首轮交付（无 API Key 也能从 CLI 和前端跑通完整流程）。
- 支持覆盖三档风险提示（HIGH / CHECK / NO_OBVIOUS_RISK）与异常回退（UNKNOWN）。
- 严格标注 is_mock=True、source_type="mock" 且 tool_status 为 not_run，
  绝不将模拟结果伪装成真实工具查询。
"""

from __future__ import annotations

import re
from typing import List, Optional

try:
    from schemas import (
        AnalysisResult,
        ConfidenceLevel,
        DEFAULT_RISK_SUMMARIES,
        EvidenceItem,
        EvidenceSourceType,
        RiskLevel,
        ToolStatusMap,
        build_unknown_fallback,
    )
except ImportError:
    from Schemas import (
        AnalysisResult,
        ConfidenceLevel,
        DEFAULT_RISK_SUMMARIES,
        EvidenceItem,
        EvidenceSourceType,
        RiskLevel,
        ToolStatusMap,
        build_unknown_fallback,
    )

# 演示用关键词线索（仅用于无密钥 Mock 展示三档差异，不作为正式生产风控模型）
_HIGH_RISK_CUES = (
    "验证码", "驗證碼", "缴费", "繳費", "付款", "转账", "轉賬",
    "冻结", "凍結", "包裹", "邮局", "郵政", "入境处", "入境處",
    "警方", "公安局", "涉案", "点击链接", "點擊連結", "补交", "補交",
)
_CHECK_CUES = (
    "http://", "https://", "www.", "bit.ly", "tinyurl", "核实", "核實",
    "尽快", "盡快", "紧急", "緊急", "账号", "賬號", "借钱", "借錢", "急用",
)
# 明确表示资料残缺/信息不足的线索词
_INSUFFICIENT_INFO_CUES = (
    "信息不足", "资料不足", "資料不足", "内容不完整", "內容不完整",
    "残缺", "殘缺", "看不清", "模糊", "无法辨认", "無法辨認",
    "只有半句", "缺少上下文", "没有写明", "沒有寫明", "未说明", "未說明",
    "截断", "截斷", "乱码", "亂碼", "不确定是谁", "不確定是誰",
)
# 缺少主语/上下文的极短模糊表达（配合长度阈值判定为信息不足）
_VAGUE_SHORT_CUES = (
    "在吗", "在嗎", "帮我看看", "幫我看看", "有事找你", "回我",
    "联系我", "聯絡我", "这个", "這個", "那个", "那個",
    "处理一下", "處理一下", "收到请回", "收到請回",
)

_DEMO_PREFIX_RE = re.compile(r"^[【\[]\s*(?:虚构|虛構|测试|測試|演示|样例|樣例)[^】\]]*[】\]]\s*")
_PLACEHOLDER_RE = re.compile(r"\[(?:HKID|TRAVEL_DOC|BANK_CARD|OTP|FPS_ID|PHONE|EMAIL)\]")
_NON_MEANINGFUL_RE = re.compile(r"[\s\W_]+", re.UNICODE)


def _extract_meaningful_text(text: str) -> str:
    """去除演示标签、脱敏占位符和标点空白，提取用于评估信息完整度的核心字符。"""
    stripped = _DEMO_PREFIX_RE.sub("", text.strip())
    stripped = _PLACEHOLDER_RE.sub("", stripped)
    return _NON_MEANINGFUL_RE.sub("", stripped)


def _is_insufficient_info(cleaned: str) -> bool:
    """判断输入是否属于信息不足/残缺/缺乏上下文而无法下结论的边界样本。"""
    if not cleaned:
        return True
    if any(cue in cleaned for cue in _INSUFFICIENT_INFO_CUES):
        return True

    meaningful = _extract_meaningful_text(cleaned)
    if len(meaningful) < 8 or meaningful.isdigit():
        return True
    if len(meaningful) < 12 and any(cue in cleaned for cue in _VAGUE_SHORT_CUES):
        return True
    return False


def run_mock_analysis(
    redacted_text: str,
    redacted_types: Optional[List[str]] = None,
) -> AnalysisResult:
    """
    基于脱敏后的文本生成合法的 9 字段 Mock 风险 JSON。
    """
    cleaned = redacted_text.strip()
    if not cleaned:
        return build_unknown_fallback(
            reason="演示模式：输入为空，暂时无法判断。",
            tool_status=ToolStatusMap(),
            is_mock=True,
        )

    lowered = cleaned.lower()
    matched_high = [kw for kw in _HIGH_RISK_CUES if kw in lowered]
    matched_check = [kw for kw in _CHECK_CUES if kw in lowered]
    explicit_insufficient = any(cue in cleaned for cue in _INSUFFICIENT_INFO_CUES)

    limitations: List[str] = [
        "当前为无密钥演示模式（Mock），未执行真实大模型推理或离线工具查询。",
        "本次未能确认发件号码是否已被官方列入诈骗名单。",
    ]
    if redacted_types:
        limitations.append(
            f"分析前已在本地对以下格式字段完成脱敏：{', '.join(redacted_types)}。"
        )

    # 1. 高风险演示分支（若无明确信息不足标记，优先识别高危话术）
    if matched_high and not explicit_insufficient:
        result = AnalysisResult(
            risk_level=RiskLevel.HIGH.value,
            summary="这条消息有明显可疑之处，请先不要点击链接、付款或提供验证码。",
            evidence=[
                EvidenceItem(
                    source_type=EvidenceSourceType.MOCK.value,
                    label=f"演示样例命中高风险催促/敏感操作特征（如：{matched_high[0]}）",
                    detail="模拟情景，未执行真实查询；常见诈骗会冒充机构或以紧急缴费、验证码施压。",
                    source_url=None,
                    confidence=ConfidenceLevel.MEDIUM.value,
                )
            ],
            recommendations=[
                "立即停止点击链接、转账或提供验证码及个人资料",
                "请通过机构官方网站自行查找电话核实，不要回拨短信内号码",
                "如有疑虑，可先与家人商量或致电香港警方防骗易热线 18222",
            ],
            voice_text="呢條訊息有明顯可疑地方，請先唔好撳入面條連結，亦唔好過數或者俾驗證碼。",
            guardian_alert=True,
            limitations=limitations,
            tool_status=ToolStatusMap(),
            is_mock=True,
        )
        result.validate()
        return result

    # 2. 需要进一步核实分支
    if matched_check and not explicit_insufficient:
        result = AnalysisResult(
            risk_level=RiskLevel.CHECK.value,
            summary=DEFAULT_RISK_SUMMARIES[RiskLevel.CHECK.value],
            evidence=[
                EvidenceItem(
                    source_type=EvidenceSourceType.MOCK.value,
                    label=f"演示样例包含需核实线索（如：{matched_check[0]}）",
                    detail="模拟情景，未执行真实查询；仅凭当前内容不足以确认真伪，建议先独立核实。",
                    source_url=None,
                    confidence=ConfidenceLevel.LOW.value,
                )
            ],
            recommendations=[
                "先暂停操作，不要直接点击消息中的网址",
                "自行搜索相关机构或直接致电亲友原有号码确认",
            ],
            voice_text="呢條訊息需要再核實清楚，請暫時唔好操作，自己搵官方渠道確認。",
            guardian_alert=False,
            limitations=limitations,
            tool_status=ToolStatusMap(),
            is_mock=True,
        )
        result.validate()
        return result

    # 3. 信息不足 / 残缺 / 缺乏上下文分支（必须在 NO_OBVIOUS_RISK 之前拦截，避免误判为无明显风险）
    if _is_insufficient_info(cleaned):
        return build_unknown_fallback(
            reason="演示模式：输入内容残缺、过短或缺少上下文，信息不足，暂时无法判断。",
            tool_status=ToolStatusMap(),
            is_mock=True,
        )

    # 4. 暂未发现明显风险分支（严禁宣称“绝对安全”）
    result = AnalysisResult(
        risk_level=RiskLevel.NO_OBVIOUS_RISK.value,
        summary=DEFAULT_RISK_SUMMARIES[RiskLevel.NO_OBVIOUS_RISK.value],
        evidence=[
            EvidenceItem(
                source_type=EvidenceSourceType.MOCK.value,
                label="演示样例未命中常见催促付款或高危话术",
                detail="模拟情景，未执行真实查询；暂未发现明显风险不等于绝对安全。",
                source_url=None,
                confidence=ConfidenceLevel.LOW.value,
            )
        ],
        recommendations=[
            "仍请核对发件人身份与上下文是否合理",
            "如后续对方要求转账、点链接或索取验证码，请立即停止并重新核查",
        ],
        voice_text="暫時未發現明顯風險，但都請核對清楚發件人同內容。",
        guardian_alert=False,
        limitations=limitations,
        tool_status=ToolStatusMap(),
        is_mock=True,
    )
    result.validate()
    return result
