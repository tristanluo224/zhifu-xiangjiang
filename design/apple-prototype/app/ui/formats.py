"""Pure helpers for validating input and formatting an AnalysisResult.

Keeping these functions free of Streamlit calls makes them directly testable.
The result shape follows docs/03_TECH_SPEC_DRAFT.md (nine fields).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .texts import (
    CONFIDENCE_LABELS,
    EMPTY_INPUT_MESSAGE,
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


def voice_text(result: Mapping[str, Any]) -> str:
    value = result.get("voice_text")
    return str(value).strip() if isinstance(value, str) else ""


def summary_text(result: Mapping[str, Any]) -> str:
    value = result.get("summary")
    return str(value).strip() if isinstance(value, str) else ""


def is_mock_result(result: Mapping[str, Any]) -> bool:
    return result.get("is_mock") is True
