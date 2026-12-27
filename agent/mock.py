"""
智赋香江｜无密钥 Mock 风险推理模块（已接入 B 模块真实离线取证工具）

用途：
- 在 MODEL_PROVIDER=mock（无大模型 API Key）时，消费 B 模块离线工具
  （url_check / search_scam_db / lookup_official）的真实结果，
  基于客观证据生成合法的 9 字段 AnalysisResult。
- 严格标注 is_mock=True（表示最终结论由本地规则汇总而非外部大模型生成），
  同时如实保留每个离线工具的真实 tool_status 与可追溯来源。
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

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

# 高风险话术线索（仅作本地规则兜底，避免把“自动转账”“正常挂号邮局通知”误判为高危）
_HIGH_RISK_CUES = (
    "验证码", "驗證碼", "缴费", "繳費", "补缴", "補繳", "补交", "補交",
    "冻结", "凍結", "涉案", "点击链接", "點擊連結", "保证金", "保證金",
    "资产审查", "資產審查", "银行密码", "銀行密碼", "猜猜我是谁", "猜猜我是誰",
    "更新资料", "更新資料", "未能派送", "无法派送", "無法派送",
    "地址错误", "地址錯誤", "否则退回", "否則退回",
)
# 需进一步核实话术线索（不含纯 URL 前缀，URL 统一交由 B 模块 url_check / lookup_official 判断）
_CHECK_CUES = (
    "核实", "核實", "核对", "核對", "尽快", "盡快", "紧急", "緊急",
    "异常波动", "異常波動", "回电", "回電", "借钱", "借錢", "急用",
    "高回报", "高回報", "稳赚", "穩賺", "到期", "点击", "點擊",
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
    "联系我", "聯絡我", "联系我们", "聯絡我們", "这个", "這個", "那个", "那個",
    "处理一下", "處理一下", "收到请回", "收到請回",
)

# url_check 中直接指向高危钓鱼的信号集合
_HIGH_URL_SIGNALS = frozenset(
    {
        "brand_impersonation",
        "punycode_or_homograph",
        "embedded_userinfo",
        "non_http_scheme",
    }
)

_SIGNAL_LABELS: Dict[str, str] = {
    "brand_impersonation": "疑似仿冒官方或机构域名",
    "url_shortener": "检测到短链接（离线无法展开真实去向）",
    "suspicious_tld": "检测到常见高滥用顶级域",
    "punycode_or_homograph": "检测到 Punycode 或同形字符伪装域名",
    "ip_or_local_host": "检测到 IP 直连或本地地址",
    "non_http_scheme": "检测到非 HTTP/HTTPS 可疑协议",
    "embedded_userinfo": "检测到 URL 内嵌用户信息伪装",
    "excessive_subdomains": "检测到多层可疑子域名",
    "insecure_http_with_sensitive_path": "检测到明文 HTTP 敏感操作路径",
}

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


def _first_source_url(sources: Any) -> Optional[str]:
    if isinstance(sources, list):
        for item in sources:
            if isinstance(item, dict) and item.get("url"):
                return str(item["url"])
    return None


def _dedupe_keep_order(items: List[str]) -> List[str]:
    seen = set()
    out: List[str] = []
    for item in items:
        s = item.strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _collect_tool_evidence(
    tool_outputs: Dict[str, Dict[str, Any]],
) -> tuple[
    List[EvidenceItem],
    List[str],
    bool,  # has_scam_match
    bool,  # has_high_url_signal
    bool,  # has_suspicious_url
    bool,  # has_unverified_url
    bool,  # all_urls_official
]:
    """从 B 模块真实离线工具结果中提取可追溯证据与风险信号。"""
    evidence: List[EvidenceItem] = []
    tool_recs: List[str] = []
    has_scam_match = False
    has_high_url_signal = False
    has_suspicious_url = False
    has_unverified_url = False
    all_urls_official = False

    # 1. search_scam_db 证据
    db_out = tool_outputs.get("search_scam_db")
    if isinstance(db_out, dict) and db_out.get("ok"):
        matches = db_out.get("data", {}).get("matches", [])
        if isinstance(matches, list) and matches:
            has_scam_match = True
            for m in matches:
                if not isinstance(m, dict):
                    continue
                off_src = m.get("official_source") or {}
                src_url = off_src.get("url") if isinstance(off_src, dict) else None
                matched_inds = m.get("matched_indicators") or []
                ind_text = f"（命中特征：{', '.join(matched_inds[:4])}）" if matched_inds else ""
                evidence.append(
                    EvidenceItem(
                        source_type=EvidenceSourceType.SCAM_DB.value,
                        label=f"命中本地案例 {m.get('case_id', '')}：{m.get('title', '诈骗警示')}",
                        detail=f"{m.get('summary', '与已知官方警示案例特征相似')}{ind_text}",
                        source_url=str(src_url) if src_url else None,
                        confidence=str(m.get("confidence", ConfidenceLevel.HIGH.value)),
                    )
                )
                for rec in m.get("recommended_actions") or []:
                    if isinstance(rec, str):
                        tool_recs.append(rec)

    # 2. url_check 证据
    url_out = tool_outputs.get("url_check")
    if isinstance(url_out, dict) and url_out.get("ok"):
        url_data = url_out.get("data", {})
        urls_found = url_data.get("urls_found") or []
        malformed_urls = url_data.get("malformed_urls") or []
        has_suspicious_url = bool(url_data.get("has_suspicious_url", False))
        src_url = _first_source_url(url_out.get("sources"))

        all_signals: List[str] = []
        for item in urls_found:
            if isinstance(item, dict):
                for sig in item.get("risk_signals") or []:
                    if sig not in all_signals:
                        all_signals.append(sig)

        if any(sig in _HIGH_URL_SIGNALS for sig in all_signals):
            has_high_url_signal = True

        if urls_found and not malformed_urls:
            all_urls_official = all(
                bool(item.get("is_official_whitelist", False))
                for item in urls_found
                if isinstance(item, dict)
            )
            has_unverified_url = not all_urls_official

        if has_suspicious_url:
            if malformed_urls and not all_signals:
                label = f"检测到 {len(malformed_urls)} 个畸形链接"
            else:
                readable = [_SIGNAL_LABELS.get(s, s) for s in all_signals[:2]]
                label = "；".join(readable) if readable else "检测到可疑链接特征"
            evidence.append(
                EvidenceItem(
                    source_type=EvidenceSourceType.URL_CHECK.value,
                    label=label,
                    detail=str(url_data.get("summary") or "离线 URL 检查发现可疑特征，请勿直接点击。"),
                    source_url=src_url,
                    confidence=ConfidenceLevel.HIGH.value if has_high_url_signal else ConfidenceLevel.MEDIUM.value,
                )
            )
        elif urls_found:
            label = "网址命中本地官方白名单" if all_urls_official else "检测到未在官方表确认的网址"
            evidence.append(
                EvidenceItem(
                    source_type=EvidenceSourceType.URL_CHECK.value,
                    label=label,
                    detail=str(url_data.get("summary") or "已完成离线 URL 检查。"),
                    source_url=src_url,
                    confidence=ConfidenceLevel.MEDIUM.value,
                )
            )

    # 3. lookup_official 证据
    off_out = tool_outputs.get("lookup_official")
    if isinstance(off_out, dict) and off_out.get("ok"):
        off_data = off_out.get("data", {})
        matched = bool(off_data.get("matched", False))
        query_domain = str(off_data.get("query_domain") or "")
        src_url = _first_source_url(off_out.get("sources"))
        if matched:
            matches = off_data.get("matches") or []
            org = matches[0].get("organization", "官方机构") if matches and isinstance(matches[0], dict) else "官方机构"
            evidence.append(
                EvidenceItem(
                    source_type=EvidenceSourceType.OFFICIAL_SOURCE.value,
                    label=f"域名属于已登记官方来源（{org}）",
                    detail=str(off_data.get("note") or "仅核对本地已登记官方来源表，不代表绝对安全。"),
                    source_url=src_url,
                    confidence=ConfidenceLevel.HIGH.value,
                )
            )
        elif query_domain:
            evidence.append(
                EvidenceItem(
                    source_type=EvidenceSourceType.OFFICIAL_SOURCE.value,
                    label=f"域名未在本地官方来源表收录（{query_domain}）",
                    detail=str(off_data.get("note") or "未命中不代表安全，也不代表已证实为诈骗。"),
                    source_url=None,
                    confidence=ConfidenceLevel.MEDIUM.value,
                )
            )

    return (
        evidence,
        _dedupe_keep_order(tool_recs),
        has_scam_match,
        has_high_url_signal,
        has_suspicious_url,
        has_unverified_url,
        all_urls_official,
    )


def run_mock_analysis(
    redacted_text: str,
    redacted_types: Optional[List[str]] = None,
    *,
    tool_outputs: Optional[Dict[str, Dict[str, Any]]] = None,
    tool_status: Optional[ToolStatusMap] = None,
) -> AnalysisResult:
    """
    基于脱敏文本与 B 模块真实离线工具结果，生成合法的 9 字段 AnalysisResult（is_mock=True）。
    """
    effective_status = tool_status or ToolStatusMap()
    effective_outputs = tool_outputs or {}
    ran_real_tools = any(
        status != "not_run"
        for status in (
            effective_status.url_check,
            effective_status.search_scam_db,
            effective_status.lookup_official,
        )
    )

    cleaned = redacted_text.strip()
    if not cleaned:
        return build_unknown_fallback(
            reason="演示模式：输入为空，暂时无法判断。",
            tool_status=effective_status,
            is_mock=True,
        )

    (
        tool_evidence,
        tool_recs,
        has_scam_match,
        has_high_url_signal,
        has_suspicious_url,
        has_unverified_url,
        all_urls_official,
    ) = _collect_tool_evidence(effective_outputs)

    lowered = cleaned.lower()
    matched_high = [kw for kw in _HIGH_RISK_CUES if kw in lowered]
    matched_check = [kw for kw in _CHECK_CUES if kw in lowered]
    explicit_insufficient = any(cue in cleaned for cue in _INSUFFICIENT_INFO_CUES)

    failed_tools = [
        name
        for name, status in (
            ("url_check", effective_status.url_check),
            ("search_scam_db", effective_status.search_scam_db),
            ("lookup_official", effective_status.lookup_official),
        )
        if status == "failed"
    ]
    has_tool_failure = bool(failed_tools)

    limitations: List[str] = []
    if has_tool_failure:
        limitations.append(
            f"部分离线取证工具执行失败（{', '.join(failed_tools)}），当前结论证据不完整，请务必自行核实。"
        )
    elif ran_real_tools:
        limitations.append("当前为无密钥演示模式（Mock），已运行本地离线取证工具，但未调用外部大模型。")
    else:
        limitations.append("当前为无密钥演示模式（Mock），未执行外部大模型推理或离线工具查询。")
    limitations.append("本次仅核对本地离线案例库与官方来源表，未能实时确认号码是否已被官方列入诈骗名单。")
    if redacted_types:
        limitations.append(
            f"分析前已在本地对以下格式字段完成脱敏：{', '.join(redacted_types)}。"
        )

    # 1. 高风险分支：真实案例库命中 / 高危仿冒链接 / 强高危话术
    if not explicit_insufficient and (has_scam_match or has_high_url_signal or matched_high):
        evidence = list(tool_evidence)
        if not evidence:
            evidence.append(
                EvidenceItem(
                    source_type=EvidenceSourceType.MOCK.value,
                    label=f"演示规则命中高风险催促/敏感操作特征（如：{matched_high[0]}）",
                    detail="本地规则提示：常见诈骗会冒充机构或以紧急缴费、更新资料或验证码施压。",
                    source_url=None,
                    confidence=ConfidenceLevel.MEDIUM.value,
                )
            )
        recs = _dedupe_keep_order(
            tool_recs
            + [
                "立即停止点击链接、转账或提供验证码及个人资料",
                "请通过机构官方网站自行查找电话核实，不要回拨短信内号码",
                "如有疑虑，可先与家人商量或致电香港警方防骗易热线 18222",
            ]
        )[:4]
        result = AnalysisResult(
            risk_level=RiskLevel.HIGH.value,
            summary="这条消息有明显可疑之处，请先不要点击链接、付款或提供验证码。",
            evidence=evidence,
            recommendations=recs,
            voice_text="呢條訊息有明顯可疑地方，請先唔好撳入面條連結，亦唔好過數或者俾驗證碼。",
            guardian_alert=True,
            limitations=limitations,
            tool_status=effective_status,
            is_mock=True,
        )
        result.validate()
        return result

    # 2. 需要进一步核实分支：可疑链接 / 未知非官方域名 / 催促核实话术 / 离线工具报错导致证据不足
    if not explicit_insufficient and (
        has_suspicious_url
        or has_unverified_url
        or (matched_check and not all_urls_official)
        or has_tool_failure
    ):
        evidence = list(tool_evidence)
        if not evidence:
            if has_tool_failure:
                evidence.append(
                    EvidenceItem(
                        source_type=EvidenceSourceType.MOCK.value,
                        label="离线取证工具执行异常，无法确认消息安全",
                        detail=f"以下工具执行失败：{', '.join(failed_tools)}。为避免漏报，建议先通过官方渠道核实。",
                        source_url=None,
                        confidence=ConfidenceLevel.LOW.value,
                    )
                )
            else:
                evidence.append(
                    EvidenceItem(
                        source_type=EvidenceSourceType.MOCK.value,
                        label=f"演示规则命中需核实线索（如：{matched_check[0]}）",
                        detail="仅凭当前内容不足以确认真伪，建议通过独立官方渠道核实。",
                        source_url=None,
                        confidence=ConfidenceLevel.LOW.value,
                    )
                )
        recs = _dedupe_keep_order(
            tool_recs
            + [
                "先暂停操作，不要直接点击消息中的网址或回拨陌生号码",
                "自行搜索相关机构官网或直接致电亲友原有号码确认",
            ]
        )[:4]
        result = AnalysisResult(
            risk_level=RiskLevel.CHECK.value,
            summary=DEFAULT_RISK_SUMMARIES[RiskLevel.CHECK.value],
            evidence=evidence,
            recommendations=recs,
            voice_text="呢條訊息需要再核實清楚，請暫時唔好操作，自己搵官方渠道確認。",
            guardian_alert=False,
            limitations=limitations,
            tool_status=effective_status,
            is_mock=True,
        )
        result.validate()
        return result

    # 3. 信息不足 / 残缺 / 缺乏上下文分支（必须在 NO_OBVIOUS_RISK 之前拦截）
    if _is_insufficient_info(cleaned):
        return build_unknown_fallback(
            reason="演示模式：输入内容残缺、过短或缺少上下文，信息不足，暂时无法判断。",
            tool_status=effective_status,
            is_mock=True,
        )

    # 4. 暂未发现明显风险分支（严禁宣称“绝对安全”）
    evidence = list(tool_evidence)
    if not evidence:
        evidence.append(
            EvidenceItem(
                source_type=EvidenceSourceType.MOCK.value,
                label="离线检查未命中本地诈骗案例或可疑链接特征",
                detail="暂未发现明显风险不等于绝对安全，仍请结合上下文与发件人核对。",
                source_url=None,
                confidence=ConfidenceLevel.LOW.value,
            )
        )
    result = AnalysisResult(
        risk_level=RiskLevel.NO_OBVIOUS_RISK.value,
        summary=DEFAULT_RISK_SUMMARIES[RiskLevel.NO_OBVIOUS_RISK.value],
        evidence=evidence,
        recommendations=[
            "仍请核对发件人身份与上下文是否合理",
            "如后续对方要求转账、点链接或索取验证码，请立即停止并重新核查",
        ],
        voice_text="暫時未發現明顯風險，但都請核對清楚發件人同內容。",
        guardian_alert=False,
        limitations=limitations,
        tool_status=effective_status,
        is_mock=True,
    )
    result.validate()
    return result
