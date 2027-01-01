"""
智賦香江｜無密鑰 Mock 風險推理模組（已接入 B 模組真實離線取證工具，並對齊 docs/17 繁體口徑）

用途：
- 在 MODEL_PROVIDER=mock（無大模型 API Key）時，消費 B 模組離線工具
  （url_check / search_scam_db / lookup_official）的真實結果，
  基於客觀證據生成合法的 9 字段繁體中文 AnalysisResult。
- 嚴格標註 is_mock=True（表示最終結論由本地規則彙總而非外部大模型生成），
  同時如實保留每個離線工具的真實 tool_status 與可追溯來源。
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from privacy import format_redaction_summary_zh_hk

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

# 高風險話術線索（繁簡兼顧，僅作本地規則兜底，避免把「自動轉帳」「正常掛號郵局通知」誤判為高危）
_HIGH_RISK_CUES = (
    "验证码", "驗證碼", "缴费", "繳費", "补缴", "補繳", "补交", "補交",
    "冻结", "凍結", "涉案", "点击链接", "點擊連結", "保证金", "保證金",
    "资产审查", "資產審查", "银行密码", "銀行密碼", "猜猜我是谁", "猜猜我是誰",
    "更新资料", "更新資料", "未能派送", "无法派送", "無法派送",
    "地址错误", "地址錯誤", "否则退回", "否則退回",
)
# 需進一步核實話術線索（不含純 URL 前綴，URL 統一交由 B 模組 url_check / lookup_official 判斷）
_CHECK_CUES = (
    "核实", "核實", "核对", "核對", "尽快", "盡快", "紧急", "緊急",
    "异常波动", "異常波動", "回电", "回電", "借钱", "借錢", "急用",
    "高回报", "高回報", "稳赚", "穩賺", "到期", "点击", "點擊",
)
# 明確表示資料殘缺/資訊不足的線索詞
_INSUFFICIENT_INFO_CUES = (
    "信息不足", "资料不足", "資料不足", "内容不完整", "內容不完整",
    "残缺", "殘缺", "看不清", "模糊", "无法辨认", "無法辨認",
    "只有半句", "缺少上下文", "没有写明", "沒有寫明", "未说明", "未說明",
    "截断", "截斷", "乱码", "亂碼", "不确定是谁", "不確定是誰",
)
# 缺少主語/上下文的極短模糊表達（配合長度閾值判定為資訊不足）
_VAGUE_SHORT_CUES = (
    "在吗", "在嗎", "帮我看看", "幫我看看", "有事找你", "回我",
    "联系我", "聯絡我", "联系我们", "聯絡我們", "这个", "這個", "那个", "那個",
    "处理一下", "處理一下", "收到请回", "收到請回",
)

# url_check 中直接指向高危釣魚的訊號集合
_HIGH_URL_SIGNALS = frozenset(
    {
        "brand_impersonation",
        "punycode_or_homograph",
        "embedded_userinfo",
        "non_http_scheme",
    }
)

_SIGNAL_LABELS: Dict[str, str] = {
    "brand_impersonation": "疑似仿冒官方或機構域名",
    "url_shortener": "偵測到短連結（離線無法展開真實去向）",
    "suspicious_tld": "偵測到常見高濫用頂級域",
    "punycode_or_homograph": "偵測到 Punycode 或同形字元偽裝域名",
    "ip_or_local_host": "偵測到 IP 直連或本地位址",
    "non_http_scheme": "偵測到非 HTTP/HTTPS 可疑協定",
    "embedded_userinfo": "偵測到 URL 內嵌用戶資訊偽裝",
    "excessive_subdomains": "偵測到多層可疑子域名",
    "insecure_http_with_sensitive_path": "偵測到明文 HTTP 敏感操作路徑",
}

_DEMO_PREFIX_RE = re.compile(r"^[【\[]\s*(?:虚构|虛構|测试|測試|演示|样例|樣例)[^】\]]*[】\]]\s*")
_PLACEHOLDER_RE = re.compile(r"\[(?:HKID|TRAVEL_DOC|BANK_CARD|OTP|FPS_ID|PHONE|EMAIL)\]")
_NON_MEANINGFUL_RE = re.compile(r"[\s\W_]+", re.UNICODE)

# P0 安全根因修復：冒認親友「換號／急用錢／轉帳／唔好打」組合話術規則（繁簡粵語兼顧）
# 嚴格排除「自動轉帳」「唔急」「切勿轉帳」等正常語境以防誤報。
_TRANSFER_ACTION_RE = re.compile(r"轉[帳賬]|转[账帐]|過數|过数|匯款|汇款|轉錢|转钱|借錢|借钱")
_TRANSFER_SAFE_CONTEXT_RE = re.compile(r"自動轉[帳賬]|自动转[账帐]|切勿轉[帳賬]|切勿转[账帐]|不要轉[帳賬]|不要转[账帐]|唔急|不急")
_PHONE_CHANGE_RE = re.compile(
    r"(?:換|换)(?:咗|左|了)?.{0,6}(?:電話|电话|號碼|号码|號|号)"
    r"|新(?:電話|电话|號碼|号码|號|号)|轉用新|转用新"
)
_URGENT_OR_SECRECY_RE = re.compile(
    r"急住|好急|急用|急需|盡快|尽快|立即|馬上|马上|快啲|唔好打|不要打|保密|秘密|唔好話|不要告訴|唔好講"
)


def _is_urgent_transfer_impersonation(cleaned: str) -> bool:
    """識別「換號／催促／保密 ＋ 轉帳過數」高危親友冒認話術，從 A 模組根源防堵漏報。"""
    if not cleaned or _TRANSFER_SAFE_CONTEXT_RE.search(cleaned):
        return False
    return bool(
        _TRANSFER_ACTION_RE.search(cleaned)
        and (_PHONE_CHANGE_RE.search(cleaned) or _URGENT_OR_SECRECY_RE.search(cleaned))
    )


def _extract_meaningful_text(text: str) -> str:
    """去除演示標籤、脫敏佔位符和標點空白，提取用於評估資訊完整度的核心字元。"""
    stripped = _DEMO_PREFIX_RE.sub("", text.strip())
    stripped = _PLACEHOLDER_RE.sub("", stripped)
    return _NON_MEANINGFUL_RE.sub("", stripped)


def _is_insufficient_info(cleaned: str) -> bool:
    """判斷輸入是否屬於資訊不足/殘缺/缺乏上下文而無法下結論的邊界樣本。"""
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
    """從 B 模組真實離線工具結果中提取可追溯證據與風險訊號。"""
    evidence: List[EvidenceItem] = []
    tool_recs: List[str] = []
    has_scam_match = False
    has_high_url_signal = False
    has_suspicious_url = False
    has_unverified_url = False
    all_urls_official = False

    # 1. search_scam_db 證據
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
                ind_text = f"（命中特徵：{', '.join(matched_inds[:4])}）" if matched_inds else ""
                evidence.append(
                    EvidenceItem(
                        source_type=EvidenceSourceType.SCAM_DB.value,
                        label=f"命中本地案例 {m.get('case_id', '')}：{m.get('title', '詐騙警示')}",
                        detail=f"{m.get('summary', '與已知官方警示案例特徵相似')}{ind_text}",
                        source_url=str(src_url) if src_url else None,
                        confidence=str(m.get("confidence", ConfidenceLevel.HIGH.value)),
                    )
                )
                for rec in m.get("recommended_actions") or []:
                    if isinstance(rec, str):
                        tool_recs.append(rec)
        else:
            scanned = db_out.get("data", {}).get("total_cases_scanned")
            scanned_text = f" {scanned} 條" if isinstance(scanned, int) and scanned > 0 else ""
            evidence.append(
                EvidenceItem(
                    source_type=EvidenceSourceType.SCAM_DB.value,
                    label="本地案例庫：未命中已知案例",
                    detail=f"已掃描{scanned_text}本地官方警示案例且未見相符記錄；未命中不等於安全。",
                    source_url=None,
                    confidence=ConfidenceLevel.LOW.value,
                )
            )

    # 2. url_check 證據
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
                label = f"偵測到 {len(malformed_urls)} 個畸形連結"
            else:
                readable = [_SIGNAL_LABELS.get(s, s) for s in all_signals[:2]]
                label = "；".join(readable) if readable else "偵測到可疑連結特徵"
            evidence.append(
                EvidenceItem(
                    source_type=EvidenceSourceType.URL_CHECK.value,
                    label=label,
                    detail=str(url_data.get("summary") or "離線網址檢查發現可疑特徵，請勿直接點擊。"),
                    source_url=src_url,
                    confidence=ConfidenceLevel.HIGH.value if has_high_url_signal else ConfidenceLevel.MEDIUM.value,
                )
            )
        elif urls_found:
            label = "網址命中本地官方清單" if all_urls_official else "本地清單未匹配該網址"
            evidence.append(
                EvidenceItem(
                    source_type=EvidenceSourceType.URL_CHECK.value,
                    label=label,
                    detail=str(url_data.get("summary") or "已完成離線網址檢查。"),
                    source_url=src_url,
                    confidence=ConfidenceLevel.MEDIUM.value,
                )
            )
        else:
            evidence.append(
                EvidenceItem(
                    source_type=EvidenceSourceType.URL_CHECK.value,
                    label="離線網址檢查：未檢出網址或域名",
                    detail=str(url_data.get("summary") or "訊息中未檢測到網址或域名；未發現異常不等於安全。"),
                    source_url=None,
                    confidence=ConfidenceLevel.LOW.value,
                )
            )

    # 3. lookup_official 證據
    off_out = tool_outputs.get("lookup_official")
    if isinstance(off_out, dict) and off_out.get("ok"):
        off_data = off_out.get("data", {})
        matched = bool(off_data.get("matched", False))
        query_domain = str(off_data.get("query_domain") or "")
        src_url = _first_source_url(off_out.get("sources"))
        if matched:
            matches = off_data.get("matches") or []
            org = matches[0].get("organization", "官方機構") if matches and isinstance(matches[0], dict) else "官方機構"
            evidence.append(
                EvidenceItem(
                    source_type=EvidenceSourceType.OFFICIAL_SOURCE.value,
                    label=f"域名屬於本地已登記官方來源（{org}）",
                    detail=str(off_data.get("note") or "僅核對本地已登記官方來源表，不能單獨作為安全保證。"),
                    source_url=src_url,
                    confidence=ConfidenceLevel.HIGH.value,
                )
            )
        elif query_domain:
            evidence.append(
                EvidenceItem(
                    source_type=EvidenceSourceType.OFFICIAL_SOURCE.value,
                    label=f"本地資料未有相符記錄（{query_domain}）",
                    detail="本地清單未匹配，不能據此斷言域名歸屬，亦不能當作安全證據。",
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
    redaction_counts: Optional[Dict[str, int]] = None,
    tool_outputs: Optional[Dict[str, Dict[str, Any]]] = None,
    tool_status: Optional[ToolStatusMap] = None,
) -> AnalysisResult:
    """
    基於脫敏文本與 B 模組真實離線工具結果，生成對齊 docs/17 繁體口徑的 9 字段 AnalysisResult（is_mock=True）。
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
            reason="請先貼上訊息，目前輸入為空，暫時無法判斷。",
            tool_status=effective_status,
            is_mock=True,
            summary="請先貼上訊息。",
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
    urgent_transfer_hit = _is_urgent_transfer_impersonation(cleaned)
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
            f"今次未能完成檢查：部分離線工具執行失敗（{', '.join(failed_tools)}），缺少完整證據，請自行核實。"
        )
    elif ran_real_tools:
        limitations.append("演示模式，以下為模擬結果；已運行本地離線取證工具，未調用外部大模型。")
    else:
        limitations.append("演示模式，以下為模擬結果；未執行外部大模型推理或離線工具查詢。")
    limitations.append("本次僅核對本地離線案例庫與官方來源表，未能即時確認號碼是否已被官方列入詐騙名單。")
    if redacted_types:
        zh_summary = format_redaction_summary_zh_hk(redaction_counts, redacted_types)
        limitations.append(
            f"分析前已先在這部電腦自動遮蓋可識別的個人資料（{zh_summary}）；規則可能漏掉姓名同自由文本中的個人資料。"
        )

    # 1. 高風險分支：真實案例庫命中 / 高危仿冒連結 / 強高危話術 / 換號催促轉帳組合
    if not explicit_insufficient and (has_scam_match or has_high_url_signal or matched_high or urgent_transfer_hit):
        evidence = list(tool_evidence)
        if urgent_transfer_hit and not has_scam_match:
            evidence.insert(
                0,
                EvidenceItem(
                    source_type=EvidenceSourceType.MOCK.value,
                    label="本地規則命中「換號／催促＋轉帳過數」高危冒認特徵",
                    detail="常見冒認親友騙案會聲稱換電話、急用錢、要求即時轉帳並叫人唔好打電話核實。",
                    source_url=None,
                    confidence=ConfidenceLevel.HIGH.value,
                ),
            )
        if not evidence:
            cue_label = matched_high[0] if matched_high else "催促轉帳或換號"
            evidence.append(
                EvidenceItem(
                    source_type=EvidenceSourceType.MOCK.value,
                    label=f"本地規則命中高風險催促或敏感操作特徵（如：{cue_label}）",
                    detail="常見詐騙會冒充機構，或以限時派送失敗、更新資料、繳費或驗證碼施壓。",
                    source_url=None,
                    confidence=ConfidenceLevel.MEDIUM.value,
                )
            )
        recs = _dedupe_keep_order(
            [
                "請先停手，不要按連結、轉帳或提供驗證碼",
                "用自己找到的官方電話或網站核實，切勿回撥訊息內號碼",
                "如有疑問，可先與家人商量或致電香港警方防騙易熱線 18222",
            ]
            + tool_recs
        )[:4]
        result = AnalysisResult(
            risk_level=RiskLevel.HIGH.value,
            summary=DEFAULT_RISK_SUMMARIES[RiskLevel.HIGH.value],
            evidence=evidence,
            recommendations=recs,
            voice_text="呢個訊息好可疑，唔好撳連結，唔好過數。",
            guardian_alert=True,
            limitations=limitations,
            tool_status=effective_status,
            is_mock=True,
        )
        result.validate()
        return result

    # 2. 需要核實分支：可疑連結 / 未知非官方域名 / 催促核實話術 / 離線工具報錯導致證據不足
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
                        label="今次未能完成檢查，無法確認訊息安全",
                        detail=f"以下離線工具執行失敗：{', '.join(failed_tools)}。為免漏報，請先用自己找到的官方電話查詢。",
                        source_url=None,
                        confidence=ConfidenceLevel.LOW.value,
                    )
                )
            else:
                evidence.append(
                    EvidenceItem(
                        source_type=EvidenceSourceType.MOCK.value,
                        label=f"本地規則命中需核實線索（如：{matched_check[0]}）",
                        detail="單憑現有內容未能確認發訊人真偽，請透過獨立官方渠道核實。",
                        source_url=None,
                        confidence=ConfidenceLevel.LOW.value,
                    )
                )
        recs = _dedupe_keep_order(
            [
                "先停一停，不要急於回覆、按連結或回撥陌生號碼",
                "請用自己找到的官方電話查詢，或致電親友原有號碼確認",
            ]
            + tool_recs
        )[:4]
        result = AnalysisResult(
            risk_level=RiskLevel.CHECK.value,
            summary=DEFAULT_RISK_SUMMARIES[RiskLevel.CHECK.value],
            evidence=evidence,
            recommendations=recs,
            voice_text="等一等，自己搵官方電話問清楚先。",
            guardian_alert=False,
            limitations=limitations,
            tool_status=effective_status,
            is_mock=True,
        )
        result.validate()
        return result

    # 3. 資訊不足 / 殘缺 / 缺乏上下文分支（必須在 NO_OBVIOUS_RISK 之前攔截）
    if _is_insufficient_info(cleaned):
        return build_unknown_fallback(
            reason="演示模式，以下為模擬結果；輸入內容殘缺、過短或缺少上下文，暫時無法判斷。",
            tool_status=effective_status,
            is_mock=True,
        )

    # 4. 暫未發現明顯風險分支（嚴禁宣稱「絕對安全」）
    evidence = list(tool_evidence)
    if not evidence:
        evidence.append(
            EvidenceItem(
                source_type=EvidenceSourceType.MOCK.value,
                label="本地資料未有相符記錄，亦未見可疑連結特徵",
                detail="暫未發現明顯風險不等於安全保證，仍請核對發訊人和內容。",
                source_url=None,
                confidence=ConfidenceLevel.LOW.value,
            )
        )
    result = AnalysisResult(
        risk_level=RiskLevel.NO_OBVIOUS_RISK.value,
        summary=DEFAULT_RISK_SUMMARIES[RiskLevel.NO_OBVIOUS_RISK.value],
        evidence=evidence,
        recommendations=[
            "仍請核對發訊人和內容是否合理",
            "如對方其後要求按連結、轉帳或提供個人資料，請先停手再核查",
        ],
        voice_text="暫時睇唔到明顯風險，記得核對邊個發畀你。",
        guardian_alert=False,
        limitations=limitations,
        tool_status=effective_status,
        is_mock=True,
    )
    result.validate()
    return result
