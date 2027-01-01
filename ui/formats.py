"""Pure helpers for validating input and formatting an AnalysisResult.

Keeping these functions free of Streamlit calls makes them directly testable.
The result shape follows docs/03_TECH_SPEC_DRAFT.md (nine fields).
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from .texts import (
    CAUTION_ACTIONS,
    CAUTION_DETAIL,
    CAUTION_NOTE,
    CAUTION_TITLE,
    CAUTION_VOICE,
    CONFIDENCE_LABELS,
    EMPTY_INPUT_MESSAGE,
    HANDOFF_DEMO,
    HANDOFF_FOOTER,
    HANDOFF_NOTE,
    HANDOFF_TITLE,
    HOTLINE,
    MAX_INPUT_CHARS,
    RISK_COPY,
    SOURCE_TYPE_LABELS,
    TOO_LONG_MESSAGE,
    TOOL_EVIDENCE_TYPES,
    TOOL_KEYS,
    TOOL_LABELS,
    TOOL_NO_MATCH_MESSAGE,
    TOOL_STATUS_LABELS,
    TOOL_UNKNOWN,
)

RISK_LEVELS = ("HIGH", "CHECK", "NO_OBVIOUS_RISK", "UNKNOWN")


def validate_input(text: str | None) -> str | None:
    """Return an input-validation message, or None when the text is usable."""
    value = (text or "").strip()
    if not value:
        return EMPTY_INPUT_MESSAGE
    if len(value) > MAX_INPUT_CHARS:
        return TOO_LONG_MESSAGE
    return None


def normalize_risk_level(value: Any) -> str:
    return value if value in RISK_LEVELS else "UNKNOWN"


def risk_copy(value: Any) -> str:
    return RISK_COPY[normalize_risk_level(value)]


def guardian_should_show(result: Mapping[str, Any]) -> bool:
    """Only HIGH + guardian_alert=True may produce the simulated card."""
    return (
        normalize_risk_level(result.get("risk_level")) == "HIGH"
        and result.get("guardian_alert") is True
    )


def source_label(value: Any) -> str:
    return SOURCE_TYPE_LABELS.get(str(value), "其他來源")


def confidence_label(value: Any) -> str:
    return CONFIDENCE_LABELS.get(str(value), "未提供")


def _evidence_list(result: Mapping[str, Any]) -> list[dict[str, Any]]:
    evidence = result.get("evidence")
    if not isinstance(evidence, list):
        return []
    return [item for item in evidence if isinstance(item, dict)]


def evidence_items(result: Mapping[str, Any]) -> list[dict[str, str | None]]:
    items: list[dict[str, str | None]] = []
    for item in _evidence_list(result):
        url = item.get("source_url")
        items.append(
            {
                "source": source_label(item.get("source_type")),
                "label": str(item.get("label") or ""),
                "detail": str(item.get("detail") or ""),
                "confidence": confidence_label(item.get("confidence")),
                "source_url": str(url) if isinstance(url, str) and url.strip() else None,
            }
        )
    return items


def tool_rows(result: Mapping[str, Any]) -> list[dict[str, str]]:
    """Return three display rows, preserving not-run/failure honesty.

    A successful lookup with no matching evidence gets the reviewed no-match
    wording. It is never presented as a safety conclusion.
    """
    statuses = result.get("tool_status")
    if not isinstance(statuses, Mapping):
        statuses = {}
    evidence_types = {
        item.get("source_type") for item in _evidence_list(result)
    }
    rows: list[dict[str, str]] = []
    for key in TOOL_KEYS:
        raw_status = statuses.get(key, "not_run")
        status = raw_status if raw_status in TOOL_STATUS_LABELS else "unknown"
        status_label = (
            TOOL_STATUS_LABELS.get(status, TOOL_UNKNOWN)
            if status != "unknown"
            else TOOL_UNKNOWN
        )
        note = ""
        evidence_type = TOOL_EVIDENCE_TYPES.get(key)
        if status == "success" and evidence_type not in evidence_types:
            note = TOOL_NO_MATCH_MESSAGE.get(key, "")
        rows.append(
            {
                "key": key,
                "label": TOOL_LABELS[key],
                "status": status,
                "status_label": status_label,
                "note": note,
            }
        )
    return rows


def recommendations(result: Mapping[str, Any]) -> list[str]:
    values = result.get("recommendations")
    if not isinstance(values, list):
        return []
    return [str(value) for value in values if str(value).strip()]


def limitations(result: Mapping[str, Any]) -> list[str]:
    values = result.get("limitations")
    if not isinstance(values, list):
        return []
    return [str(value) for value in values if str(value).strip()]


def voice_text(result: Mapping[str, Any], *, caution: bool = False) -> str:
    """Return the short Cantonese prompt that matches what is on screen.

    On a caution card, A's low-risk voice_text would say "no obvious risk" and
    contradict the verify-first notice, so the spoken line switches to the
    caution phrase. Without caution, A's own voice_text is used unchanged.
    """
    if caution:
        return CAUTION_VOICE
    value = result.get("voice_text")
    return str(value).strip() if isinstance(value, str) else ""


def summary_text(result: Mapping[str, Any]) -> str:
    value = result.get("summary")
    return str(value).strip() if isinstance(value, str) else ""


def is_mock_result(result: Mapping[str, Any]) -> bool:
    return result.get("is_mock") is True


# Narrow C-side safety net for a known A-mock false negative: "change phone /
# urgent money / transfer / don't call". It mirrors the wording the static
# prototype uses, without adding a risk level or altering A's result.
_TRANSFER_RE = re.compile(r"轉[帳賬]|转[账帐]|過數|过数|匯款|汇款|轉錢|转钱|借錢|借钱")
_CHANGE_RE = re.compile(
    r"(?:換|换)(?:咗|左|了)?.{0,6}(?:電話|电话|號碼|号码|號|号)"
    r"|新(?:電話|电话|號碼|号码|號|号)|轉用新|转用新"
)
_URGENT_RE = re.compile(
    r"急住|好急|急用|急需|盡快|尽快|立即|馬上|马上|快啲|唔好打|唔好打電話"
    r"|保密|秘密|唔好話|不要告訴|唔好講"
)


def caution_should_show(text: str | None, result: Mapping[str, Any]) -> bool:
    """Show the transfer caution only on a low A judgement plus a narrow pattern.

    This is a UI supplement, not a fifth risk level. A's original judgement is
    still rendered below the caution card and remains the source of truth.
    """
    if normalize_risk_level(result.get("risk_level")) != "NO_OBVIOUS_RISK":
        return False
    if not isinstance(text, str):
        return False
    return bool(
        _TRANSFER_RE.search(text)
        and (_CHANGE_RE.search(text) or _URGENT_RE.search(text))
    )


_CLUE_RULES: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    (
        "限時或緊急施壓",
        "訊息用「24 小時內」「立即」「否則退回」等字眼催促，容易令人無暇核實。",
        re.compile(r"24\s*小時|24\s*小时|限時|限时|立即|馬上|马上|盡快|尽快|否則退回|否则退回|急住|急用|好急|快啲|今晚到期"),
    ),
    (
        "要求提供敏感資料或付款",
        "提及驗證碼、信用卡、密碼、保證金或補繳費用；官方機構不會透過陌生短訊索取。",
        re.compile(r"驗證碼|验证码|信用卡|銀行密碼|银行密码|登入密碼|登录密码|保證金|保证金|補繳|补缴|補交|补交|安全碼|CVV|一次性密碼"),
    ),
    (
        "涉及換號、保密或催促轉帳",
        "要求轉帳、過數或聲稱換了新電話並叫人不要致電核實，屬典型冒認親友手法。",
        re.compile(r"換咗電話|换咗电话|換了新電話|换了新电话|換咗新電話|换咗新电话|新號碼|新号码|唔好打|唔好話|不要告訴|不要告诉|代收|轉數快|转数快"),
    ),
)

# 香港本土已核對機構核實名片（對應 data/official_sources.csv 與 privacy.PUBLIC_HOTLINE_WHITELIST）
# 每項只存已核實官方公開資訊，不含任何虛構號碼，離線即可向長者提供安全自查路徑。
_HK_OFFICIAL_PROFILES: tuple[dict[str, Any], ...] = (
    {
        "id": "hkpost",
        "name": "香港郵政（Hongkong Post）",
        "pattern": re.compile(r"香港郵政|香港邮政|郵政|邮政|hkpost|包裹", re.IGNORECASE),
        "ssrs_prefix": "#HKPost",
        "ssrs_rule": "已參與香港通訊辦「短訊發送人登記制（SSRS）」：官方短訊開頭為 #HKPost，且絕不會透過短訊超連結要求繳費。",
        "domain": "hongkongpost.hk",
        "hotline": "2921 2222",
    },
    {
        "id": "hketoll",
        "name": "運輸署「易通行」（HKeToll）",
        "pattern": re.compile(r"易通行|hketoll|隧道費|隧道费|車輛貼|车辆贴|運輸署|运输署", re.IGNORECASE),
        "ssrs_prefix": "#HKeToll",
        "ssrs_rule": "易通行及運輸署絕不會向車主發出附帶超連結的短訊或電郵要求繳交隧道費。",
        "domain": "hketoll.gov.hk",
        "hotline": "3853 7333",
    },
    {
        "id": "immd",
        "name": "香港入境事務處",
        "pattern": re.compile(r"入境事務處|入境事务处|入境處|入境处|出入境|回鄉證|回乡证|回鄉卡|回乡卡", re.IGNORECASE),
        "ssrs_prefix": None,
        "ssrs_rule": "入境處不會以非預約預錄語音轉駁至境外執法部門，亦不會要求提交銀行密碼或保證金。",
        "domain": "immd.gov.hk",
        "hotline": "2824 6111",
    },
    {
        "id": "bank_hkma",
        "name": "香港金融管理局／本港持牌銀行",
        "pattern": re.compile(r"金管局|金融管理局|網上銀行|网上银行|網銀|网银|銀行戶口|银行户口|帳戶凍結|账户冻结|戶口凍結|户口冻结|hsbc|匯豐|滙豐|中銀|恒生", re.IGNORECASE),
        "ssrs_prefix": "「#」號已登記銀行名稱",
        "ssrs_rule": "本港持牌銀行發出的已登記短訊均以「#」號開頭，且不會在短訊附超連結要求輸入密碼或一次性驗證碼。",
        "domain": "hkma.gov.hk",
        "hotline": "2878 8196（銀行事宜請撥銀行卡背面熱線）",
    },
    {
        "id": "sfc",
        "name": "香港證券及期貨事務監察委員會（SFC）",
        "pattern": re.compile(r"證監會|证监会|投資|投资|股評|股评|老師帶單|老师带单|虛擬資產|虚拟资产|加密貨幣|加密货币|內幕|内幕|解凍費|解冻费", re.IGNORECASE),
        "ssrs_prefix": None,
        "ssrs_rule": "任何聲稱「保證高回報」「內幕貼士」的投資群組皆屬高危；投資前請先於證監會可疑網站名單核查。",
        "domain": "sfc.hk/tc/alert-list",
        "hotline": "2231 1222",
    },
    {
        "id": "ird",
        "name": "香港稅務局（IRD）",
        "pattern": re.compile(r"稅務局|税务局|退稅|退税|評稅|评税|報稅|报税|ird", re.IGNORECASE),
        "ssrs_prefix": "#IRD",
        "ssrs_rule": "香港稅務局不會透過附帶超連結的短訊或電郵要求市民提供信用卡或銀行戶口資料辦理退稅。",
        "domain": "ird.gov.hk",
        "hotline": "187 8088",
    },
)

_ADCC_DEFAULT_PROFILE: dict[str, str | None] = {
    "id": "adcc",
    "name": "香港警務處反詐騙協調中心（ADCC）",
    "ssrs_prefix": None,
    "ssrs_rule": "收到可疑短訊或來電時，可自行於「防騙視伏器」核查電話、網址或轉數快號碼。",
    "domain": "cyberdefender.hk/scameter/",
    "hotline": "18222（24 小時防騙易熱線）",
}

_HAS_HASH_SENDER_RE = re.compile(r"#[A-Za-z][A-Za-z0-9_-]{1,20}")


def _safe_redacted_text(text: str | None) -> str:
    if not isinstance(text, str) or not text.strip():
        return ""
    try:
        from privacy import redact_sensitive_text

        red = redact_sensitive_text(text)
        return red.redacted_text if red.ok else ""
    except Exception:
        return ""


def hk_ssrs_missing_notice(text: str | None, result: Mapping[str, Any]) -> dict[str, str] | None:
    """Detect Hong Kong OFCA SSRS '#' sender-prefix mismatch on institution claims.

    Returns a PII-free clue dict when a message invokes a Hong Kong SSRS-covered
    institution without a '#' registered sender prefix (or pairs it with risky
    links/payment cues), else None.
    """
    level = normalize_risk_level(result.get("risk_level"))
    if level == "NO_OBVIOUS_RISK":
        return None
    safe_text = _safe_redacted_text(text)
    if not safe_text:
        return None
    has_hash_sender = bool(_HAS_HASH_SENDER_RE.search(safe_text))
    for profile in _HK_OFFICIAL_PROFILES:
        prefix = profile.get("ssrs_prefix")
        if prefix and profile["pattern"].search(safe_text):
            if not has_hash_sender:
                return {
                    "title": "未見香港「#」號已登記發送人識別",
                    "detail": (
                        f"訊息提及{profile['name']}但未見「#」號發送人前綴（參考通訊辦 SSRS 登記制：{prefix}）；"
                        "且官方不會經短訊超連結要求繳費或交驗證碼。"
                    ),
                }
            break
    return None


def official_verify_cards(
    text: str | None,
    result: Mapping[str, Any],
    *,
    caution: bool = False,
) -> list[dict[str, str | None]]:
    """Return 1-2 verified offline Hong Kong official self-check cards.

    Never echoes user input or PII. Only uses reviewed entries matching
    data/official_sources.csv and privacy.PUBLIC_HOTLINE_WHITELIST.
    """
    level = normalize_risk_level(result.get("risk_level"))
    if level == "NO_OBVIOUS_RISK" and not caution:
        return []

    safe_text = _safe_redacted_text(text)
    cards: list[dict[str, str | None]] = []
    seen_ids: set[str] = set()

    if safe_text:
        for profile in _HK_OFFICIAL_PROFILES:
            if profile["pattern"].search(safe_text) and profile["id"] not in seen_ids:
                seen_ids.add(profile["id"])
                cards.append(
                    {
                        "name": str(profile["name"]),
                        "ssrs_prefix": profile["ssrs_prefix"],
                        "ssrs_rule": str(profile["ssrs_rule"]),
                        "domain": str(profile["domain"]),
                        "hotline": str(profile["hotline"]),
                    }
                )
                if len(cards) >= 1:
                    break

    cards.append(
        {
            "name": str(_ADCC_DEFAULT_PROFILE["name"]),
            "ssrs_prefix": None,
            "ssrs_rule": str(_ADCC_DEFAULT_PROFILE["ssrs_rule"]),
            "domain": str(_ADCC_DEFAULT_PROFILE["domain"]),
            "hotline": str(_ADCC_DEFAULT_PROFILE["hotline"]),
        }
    )
    return cards


def cantonese_reply_coach(
    text: str | None,
    result: Mapping[str, Any],
    *,
    caution: bool = False,
) -> dict[str, str] | None:
    """Return a concise, contextual Cantonese defensive reply script for elders.

    Addresses cognitive freeze under scammer urgency without echoing user text.
    """
    level = normalize_risk_level(result.get("risk_level"))
    if level == "NO_OBVIOUS_RISK" and not caution:
        return None
    if level == "UNKNOWN" and not caution:
        return {
            "title": "資料未夠齊全？先用呢句穩住陣腳",
            "script": "「我而家唔方便處理，你等我搵屋企人同自己查清楚先再覆你。」",
            "why": "遇到講得含糊不清嘅陌生訊息，先暫停同屋企人商量最穩陣。",
        }

    safe_text = _safe_redacted_text(text)
    ev_joined = " ".join(str(item.get("label") or "") for item in _evidence_list(result))

    if (
        "HK-SCAM-0008" in ev_joined
        or (safe_text and re.search(r"騎劫|骑劫|轉移碼|转移码|登入碼|登录码|二維碼|二维码|仿聲|仿声|深度偽造", safe_text))
    ):
        return {
            "title": "對方叫你掃二維碼、交轉移碼或語音催借錢？用呢句保護自己",
            "script": "「我唔會掃陌生二維碼，亦唔會交出任何六位數驗證碼；借錢我會收線用舊電話直接問返本人。」",
            "why": "騙徒常用假網頁版二維碼或轉移碼騎劫 WhatsApp，甚至配合 AI 仿聲冒認親友，收線回撥舊號即可拆穿。",
        }

    if (
        "HK-SCAM-0007" in ev_joined
        or (safe_text and re.search(r"老師帶單|老师带单|內幕|内幕|保證回報|保证回报|假投資|虛擬資產|虚拟资产|解凍費|解冻费|穩賺|稳赚", safe_text))
    ):
        return {
            "title": "有人拉你入投資群話「穩賺高回報」？照講呢句即刻拒絕",
            "script": "「我唔會轉錢去陌生戶口投資，亦唔會裝陌生投資程式；我要先同屋企人商量同上證監會網站查清楚。」",
            "why": "香港長者投資騙案單宗損失極高，凡標榜內幕貼士或要交解凍費先可提現的幾乎全屬騙局。",
        }

    if caution or "HK-SCAM-0001" in ev_joined or (
        safe_text and (_TRANSFER_RE.search(safe_text) or _CHANGE_RE.search(safe_text))
    ):
        return {
            "title": "對方催你過數或話換咗電話？照講呢句就得",
            "script": "「我而家先收線，用返通訊錄原本個舊電話打畀你，亦會問吓屋企人先，唔會直接過數。」",
            "why": "冒認親友騙徒最怕你用原有電話核實，講完呢句即可安全拉開時間差。",
        }

    if (
        "HK-SCAM-0003" in ev_joined
        or "HK-SCAM-0004" in ev_joined
        or (safe_text and re.search(r"入境|回鄉證|回乡证|公安|執法|执法|保證金|保证金|通緝|通缉", safe_text))
    ):
        return {
            "title": "聲稱官員或執法部門嚇你？用呢句即刻收線",
            "script": "「執法同政府部門唔會叫市民交保證金或講密碼，我而家收線，自己打 18222 問清楚。」",
            "why": "真執法部門絕不會要求保密轉帳或網上查驗資產，收線就已經脫險。",
        }

    if (
        any(cid in ev_joined for cid in ("HK-SCAM-0002", "HK-SCAM-0005", "HK-SCAM-0006"))
        or any(
            item.get("source_type") == "url_check"
            and any(k in str(item.get("label") or "") for k in ("仿冒", "短連結", "可疑", "畸形"))
            for item in _evidence_list(result)
        )
    ):
        return {
            "title": "收到可疑繳費或帳戶連結？記住呢句就夠",
            "script": "「我唔會撳陌生短訊入面嘅連結，亦唔會交驗證碼；我會自己開官網或打官方熱線查核。」",
            "why": "香港郵政、易通行及本港銀行均不會經短訊超連結要求補費或輸入一次性密碼。",
        }

    return {
        "title": "未肯定係咪真？先用呢句拖慢節奏",
        "script": "「我唔急住處理，先同屋企人商量，再自己搵官方電話核實清楚先。」",
        "why": "凡是催你「即刻決定」的陌生訊息，停一停、問一問最安全。",
    }


def privacy_shield_summary(text: str | None) -> dict[str, Any]:
    """Compute a PII-free privacy shield receipt from local redaction counts.

    Never returns raw user text or raw sensitive values—only masked field counts
    and which Hong Kong public hotlines (from PUBLIC_HOTLINE_WHITELIST) were
    safely preserved for verification.
    """
    if not isinstance(text, str) or not text.strip():
        return {
            "ok": True,
            "masked_total": 0,
            "summary_zh": "未偵測到結構化敏感證件或銀行卡號（仍請自行留意人名與住址）。",
            "counts": {},
            "preserved_hotlines": [],
        }
    try:
        from privacy import (
            PUBLIC_HOTLINE_WHITELIST,
            format_redaction_summary_zh_hk,
            redact_sensitive_text,
        )

        red = redact_sensitive_text(text)
        counts = dict(red.redaction_counts) if red.ok else {}
        total = sum(counts.values())
        preserved: list[str] = []
        compact = re.sub(r"[\s-]+", "", text)
        for hotline in sorted(PUBLIC_HOTLINE_WHITELIST):
            if len(hotline) >= 4 and hotline in compact:
                preserved.append(hotline)
        if not red.ok:
            return {
                "ok": False,
                "masked_total": 0,
                "summary_zh": "本機脫敏熔斷保護已觸發，已停止任何外發處理。",
                "counts": {},
                "preserved_hotlines": preserved,
            }
        if total > 0:
            zh = format_redaction_summary_zh_hk(counts, red.matched_types)
            summary_zh = f"分析前已於本機遮蓋 {zh}（零明文外發；規則未必覆蓋人名與住址）。"
        else:
            summary_zh = "本機脫敏護盾已掃描：未發現結構化證件、電話或銀行卡號（仍請留意人名與住址）。"
        return {
            "ok": True,
            "masked_total": total,
            "summary_zh": summary_zh,
            "counts": counts,
            "preserved_hotlines": preserved,
        }
    except Exception:
        return {
            "ok": False,
            "masked_total": 0,
            "summary_zh": "本機脫敏模組暫未能讀取摘要。",
            "counts": {},
            "preserved_hotlines": [],
        }


def suspicious_clues(
    text: str | None,
    result: Mapping[str, Any],
    *,
    caution: bool = False,
) -> list[dict[str, str]]:
    """Extract 0-4 elder-readable suspicious clues without echoing raw PII.

    Built only from verified tool evidence, HK OFCA SSRS rules, and reviewed
    pattern rules; never invents an AI confidence percentage or echoes raw PII.
    """
    level = normalize_risk_level(result.get("risk_level"))
    if level == "NO_OBVIOUS_RISK" and not caution:
        return []

    clues: list[dict[str, str]] = []
    seen_titles: set[str] = set()

    def _add(title: str, detail: str) -> None:
        if title not in seen_titles and len(clues) < 4:
            seen_titles.add(title)
            clues.append({"title": title, "detail": detail})

    for item in _evidence_list(result):
        src = str(item.get("source_type") or "")
        label = str(item.get("label") or "")
        if src == "scam_db" and "命中本地案例" in label:
            _add("與已知香港官方警示案例相似", label)
        elif src == "url_check" and any(
            kw in label for kw in ("仿冒", "短連結", "畸形", "可疑", "高濫用", "Punycode", "IP", "非 HTTP")
        ):
            _add("訊息附帶可疑或仿冒連結", f"{label}；請勿直接點擊。")
        elif src == "official_source" and "未有相符記錄" in label:
            _add("網域未在本地官方清單中", "本地官方清單找不到該網址；未找到不等於安全，請自行查官網。")

    ssrs_clue = hk_ssrs_missing_notice(text, result)
    if ssrs_clue:
        _add(ssrs_clue["title"], ssrs_clue["detail"])

    safe_text = _safe_redacted_text(text)
    if safe_text:
        for title, detail, pattern in _CLUE_RULES:
            if pattern.search(safe_text):
                _add(title, detail)

    if caution:
        _add("轉帳前請先核實身分", "同時涉及轉帳與催促／換號，請先用舊聯絡方式致電對方確認。")

    return clues


def handoff_card(result: Mapping[str, Any], *, caution: bool = False) -> str:
    """Build a safe, user-initiated family card without the original message.

    Deliberately receives no input text, evidence details or links. The elder
    decides whether to download/share it; the tool never sends it.
    """
    level = normalize_risk_level(result.get("risk_level"))
    lines = [f"智賦香江｜{HANDOFF_TITLE}"]
    if is_mock_result(result):
        lines.append(HANDOFF_DEMO)
    lines.append("")
    if caution:
        lines.append(f"風險提示：{CAUTION_TITLE}")
        lines.append(CAUTION_DETAIL)
        steps = list(CAUTION_ACTIONS)
    else:
        # Keep the family card short: use the reviewed heading only. The full
        # risk sentence stays in the main result card; the steps below carry
        # the action. This also avoids repeating the same paragraph twice.
        short_risk = risk_copy(level).split("。", 1)[0]
        lines.append(f"風險提示：{short_risk}")
        steps = recommendations(result)[:3]
    if steps:
        lines.append("")
        lines.append("下一步：")
        lines.extend(f"{index}. {step}" for index, step in enumerate(steps, 1))
    if caution:
        lines.extend(["", CAUTION_NOTE])
    elif not any("18222" in step for step in steps):
        lines.extend(["", HOTLINE])
    lines.extend(["", HANDOFF_NOTE, HANDOFF_FOOTER])
    return "\n".join(lines)
