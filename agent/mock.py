"""
智赋香江｜无密钥 Mock 风险推理模块

用途：
- 满足 12/19 首轮交付（无 API Key 也能从 CLI 和前端跑通完整流程）。
- 支持覆盖三档风险提示（HIGH / CHECK / NO_OBVIOUS_RISK）与异常回退（UNKNOWN）。
- 严格标注 is_mock=True、source_type="mock" 且 tool_status 为 not_run，
  绝不将模拟结果伪装成真实工具查询。
"""

from __future__ import annotations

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


def run_mock_analysis(
    redacted_text: str,
    redacted_types: Optional[List[str]] = None,
) -> AnalysisResult:
    """
    基于脱敏后的文本生成合法的 9 字段 Mock 风险 JSON。
    """
    cleaned = redacted_text.strip()
    if len(cleaned) < 4:
        return build_unknown_fallback(
            reason="演示模式：输入内容过短或信息不完整，暂时无法判断。",
            tool_status=ToolStatusMap(),
            is_mock=True,
        )

    lowered = cleaned.lower()
    matched_high = [kw for kw in _HIGH_RISK_CUES if kw in lowered]
    matched_check = [kw for kw in _CHECK_CUES if kw in lowered]

    limitations: List[str] = [
        "当前为无密钥演示模式（Mock），未执行真实大模型推理或离线工具查询。",
        "本次未能确认发件号码是否已被官方列入诈骗名单。",
    ]
    if redacted_types:
        limitations.append(
            f"分析前已在本地对以下格式字段完成脱敏：{', '.join(redacted_types)}。"
        )

    # 1. 高风险演示分支
    if matched_high:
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
    if matched_check:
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

    # 3. 暂未发现明显风险分支（严禁宣称“绝对安全”）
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
