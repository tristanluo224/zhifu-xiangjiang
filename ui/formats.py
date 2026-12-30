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
