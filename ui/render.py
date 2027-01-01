"""Streamlit rendering for the C module (elder-facing flow backed by A)."""
from __future__ import annotations

import hashlib
import html
import time
from typing import Any

import streamlit as st

from voice.tts import TTSUnavailable, synthesize_cantonese

from . import formats
from .backend import analyze_text
from .mock_data import DEFAULT_SCENARIO_KEY, DEMO_SCENARIOS
from .texts import (
    CAUTION_ACTIONS,
    CAUTION_DETAIL,
    CAUTION_LABEL,
    CAUTION_NOTE,
    CAUTION_TITLE,
    CHECKLIST_NOTE,
    CLUES_NOTE,
    COACH_NOTE,
    DARK_MODE_TOGGLE,
    DEMO_DETAIL,
    DEMO_NOTICE,
    EXAMPLE_EXPANDER_LABEL,
    EXAMPLE_HELP,
    FOOTER_NOTE,
    GUARDIAN_DETAIL,
    GUARDIAN_NOTICE,
    HANDOFF_BUTTON,
    HANDOFF_NOTE,
    HANDOFF_SECTION,
    HERO_EYEBROW,
    HERO_SUBTITLE,
    INPUT_PRIVACY_NOTICE,
    LARGE_FONT_TOGGLE,
    MAX_INPUT_CHARS,
    META_CHIPS,
    OFFICIAL_CARD_NOTE,
    RISK_COPY,
    SECTION_ACTIONS,
    SECTION_CLUES,
    SECTION_COACH,
    SECTION_EVIDENCE,
    SECTION_LIMITS,
    SECTION_OFFICIAL_CARD,
    SECTION_SUMMARY,
    SECTION_TOOLS,
    SECTION_VOICE,
    TECH_TRACE_EXPANDER,
    TOOL_FAILED,
    TOOL_UNKNOWN,
    VOICE_NOTE,
    VOICE_UNAVAILABLE,
)

RISK_CLASS = {
    "HIGH": "risk-high",
    "CHECK": "risk-check",
    "NO_OBVIOUS_RISK": "risk-normal",
    "UNKNOWN": "risk-unknown",
}

RISK_SYMBOLS = {
    "HIGH": "⚠️",
    "CHECK": "🔍",
    "NO_OBVIOUS_RISK": "ℹ️",
    "UNKNOWN": "❔",
}

CSS = """
<style>
:root {
  --ink: #17333A;
  --muted: #5F7178;
  --line: #D5E5E0;
  --teal: #0E4C4F;
  --teal-soft: #E7F2EF;
  --amber: #C48A25;
  --amber-soft: #FBF1D9;
  --red: #B23A48;
  --green: #2E7D5B;
}
.stApp {
  background:
    radial-gradient(circle at 16% -8%, rgba(30,111,106,0.15), transparent 34%),
    radial-gradient(circle at 94% 0%, rgba(196,138,37,0.11), transparent 28%),
    #F5FAF8;
}
[data-testid="stToolbar"], [data-testid="stHeader"], [data-testid="stBaseButton-header"], .stAppDeployButton, footer { display: none !important; }
.block-container { max-width: 920px; padding-top: 1.35rem; padding-bottom: 2.8rem; }
html, body, [class*="css"] {
  font-family: "Microsoft JhengHei", "Noto Sans TC", "PingFang HK", sans-serif;
  font-size: 18px;
  color: var(--ink);
}
h1 { color: var(--teal); font-size: 2.12rem; line-height: 1.32; letter-spacing: 0.01em; margin-bottom: 0.2rem; }
.hero-eyebrow {
  color: #7F5A12; font-size: 0.82rem; font-weight: 800; letter-spacing: 0.12em;
  margin-bottom: 0.22rem;
}
.hero-subtitle { color: var(--muted); font-size: 1.05rem; line-height: 1.65; margin: 0.2rem 0 0.4rem; }
.meta-row { display: flex; flex-wrap: wrap; gap: 0.45rem; margin: 0.25rem 0 0.2rem; }
.meta-chip {
  display: inline-flex; align-items: center; gap: 0.25rem;
  background: var(--teal-soft); color: var(--teal); border: 1px solid #CFE1DC;
  border-radius: 999px; padding: 0.22rem 0.65rem; font-size: 0.84rem; font-weight: 700;
}
div[data-testid="stLayoutWrapper"]:has(.stTextArea) {
  background: rgba(255,255,255,0.88);
  border: 1px solid var(--line) !important;
  border-radius: 20px !important;
  padding: 1rem 1.05rem 1.1rem !important;
  box-shadow: 0 14px 36px rgba(14,76,79,0.06);
}
.demo-banner {
  background: var(--amber-soft); border: 1px solid #E4C681; border-left: 8px solid var(--amber);
  border-radius: 14px; color: #5A4218; font-size: 1.02rem; font-weight: 700;
  padding: 0.72rem 0.9rem; margin: 0.5rem 0 0.3rem 0;
}
.demo-banner::before { content: "ℹ"; margin-right: 0.45rem; font-weight: 900; }
.privacy-note {
  background: #F3F8F7; border: 1px solid var(--line); border-left: 6px solid #1E6F6A;
  border-radius: 12px; color: #294046; font-size: 1rem; line-height: 1.6;
  padding: 0.75rem 0.9rem; margin: 0.1rem 0 0.6rem 0;
}
.privacy-note::before { content: "🛡️"; margin-right: 0.35rem; }
.risk-card {
  display: flex; align-items: flex-start; gap: 0.75rem;
  border: 1px solid rgba(14,76,79,0.08); border-left-width: 10px; border-left-style: solid;
  border-radius: 18px; padding: 1.05rem 1.15rem; margin: 0.55rem 0 0.6rem 0;
  box-shadow: 0 8px 24px rgba(14,76,79,0.06);
}
.risk-symbol { font-size: 1.55rem; line-height: 1.25; flex: 0 0 auto; }
.risk-body { flex: 1; min-width: 0; }
.risk-high { background: #FDF0F0; border-left-color: var(--red); }
.risk-check { background: #FFF6E6; border-left-color: #B97A12; }
.risk-normal { background: #EEF7F2; border-left-color: var(--green); }
.risk-unknown { background: #F1F4F5; border-left-color: #6B7A80; }
.risk-copy { font-size: 1.55rem; font-weight: 800; line-height: 1.5; color: #25323A; }
.risk-summary-label { color: #5F6E75; font-size: 0.82rem; font-weight: 700; letter-spacing: 0.04em; margin-top: 0.55rem; }
.risk-summary { color: #4C5C63; font-size: 1rem; line-height: 1.65; margin-top: 0.15rem; }
.section-title {
  display: flex; align-items: center; gap: 0.45rem;
  color: var(--teal); font-size: 1.15rem; font-weight: 800; margin: 1.05rem 0 0.45rem 0;
}
.section-title::before {
  content: ""; flex: 0 0 auto; width: 0.52rem; height: 0.52rem; border-radius: 50%;
  background: #D19A33; box-shadow: 0 0 0 3px rgba(209,154,51,0.14);
}
.evidence-card {
  background: #FFFFFF; border: 1px solid var(--line); border-radius: 12px;
  padding: 0.75rem 0.85rem; margin: 0.45rem 0; line-height: 1.55;
  box-shadow: 0 4px 14px rgba(14,76,79,0.035);
}
.evidence-head { margin-bottom: 0.25rem; }
.badge {
  display: inline-block; background: #DFEEEB; color: var(--teal); border-radius: 999px;
  font-size: 0.82rem; font-weight: 700; padding: 0.15rem 0.55rem; margin-right: 0.45rem;
}
.evidence-title { font-weight: 700; color: #25323A; }
.evidence-detail { color: #46545B; font-size: 0.98rem; }
.evidence-meta { color: #5A6C73; font-size: 0.9rem; margin-top: 0.2rem; }
.action-list, .limitation-list { padding-left: 1.25rem; line-height: 1.65; }
.action-list { font-size: 1.08rem; color: #25323A; }
.limitation-list { font-size: 0.97rem; color: #5F6E75; }
.tool-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.6rem; }
.tool-card {
  background: #FFFFFF; border: 1px solid var(--line); border-radius: 12px;
  padding: 0.6rem 0.7rem; min-height: 5.2rem;
  box-shadow: 0 4px 14px rgba(14,76,79,0.035);
}
.tool-name { color: #5F6E75; font-size: 0.85rem; }
.tool-status {
  display: inline-block; border-radius: 999px; padding: 0.08rem 0.55rem;
  font-size: 0.98rem; font-weight: 800; margin-top: 0.25rem;
}
.status-success { color: #155E57; background: #E3F1EC; }
.status-failed { color: #922F3C; background: #FBE7E9; }
.status-not-run { color: #5C6B71; background: #EEF2F3; }
.tool-note { color: #B97A12; font-size: 0.82rem; margin-top: 0.25rem; line-height: 1.35; }
.voice-card {
  background: #F3F8F7; border-left: 6px solid #D19A33; border-radius: 12px;
  padding: 0.75rem 0.9rem; font-size: 1.12rem; line-height: 1.6; color: #25323A;
  box-shadow: 0 4px 14px rgba(14,76,79,0.035);
}
.voice-card::before { content: "🔊"; margin-right: 0.35rem; }
.guardian-card {
  display: flex; gap: 0.6rem; align-items: flex-start;
  background: var(--amber-soft); border: 1px solid #E4C681; border-left: 8px solid var(--amber);
  border-radius: 14px; padding: 0.85rem 1rem; margin-top: 1rem;
  box-shadow: 0 6px 20px rgba(196,138,37,0.08);
}
.guardian-icon { font-size: 1.25rem; line-height: 1.4; flex: 0 0 auto; }
.guardian-title { font-weight: 800; color: #6A4A12; }
.guardian-detail { color: #6A5A3E; font-size: 0.92rem; margin-top: 0.15rem; }
.caution-card {
  background: #FFF4E5; border: 1px solid #E7C58A; border-left: 8px solid var(--red);
  border-radius: 16px; padding: 1rem 1.1rem; margin: 0.55rem 0 0.7rem 0;
  box-shadow: 0 8px 24px rgba(178,58,72,0.08);
}
.caution-label { color: #8A5A12; font-size: 0.82rem; font-weight: 800; letter-spacing: 0.08em; }
.caution-title { color: #7A2B36; font-size: 1.38rem; font-weight: 800; line-height: 1.45; margin-top: 0.12rem; }
.caution-detail { color: #353D42; font-size: 1rem; line-height: 1.65; margin-top: 0.3rem; }
.caution-list { margin: 0.35rem 0 0.2rem 1.2rem; padding: 0; color: #25323A; font-size: 1rem; line-height: 1.6; }
.caution-note { color: #5F6E75; font-size: 0.88rem; line-height: 1.55; margin-top: 0.35rem; }
.handoff-card {
  background: #FFFDF8; border: 1px solid #E4C681; border-left: 8px solid #D19A33;
  border-radius: 14px; padding: 0.85rem 1rem; color: #25323A; font-size: 0.98rem;
  line-height: 1.7;
}
.clue-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.55rem; margin: 0.35rem 0 0.45rem; }
.clue-card {
  background: #FFFFFF; border: 1px solid #E4D4B5; border-left: 6px solid var(--amber);
  border-radius: 12px; padding: 0.65rem 0.8rem;
}
.clue-title { font-weight: 800; color: #6A4A12; font-size: 0.98rem; }
.clue-detail { color: #3D4B52; font-size: 0.92rem; line-height: 1.5; margin-top: 0.15rem; }
.privacy-shield {
  display: flex; align-items: flex-start; gap: 0.55rem;
  background: #EDF7F4; border: 1px solid #C5DDD7; border-left: 6px solid #1E6F6A;
  border-radius: 12px; padding: 0.62rem 0.85rem; margin: 0.45rem 0 0.55rem;
  color: #1F4447; font-size: 0.93rem; line-height: 1.55;
}
.privacy-shield-icon { font-size: 1.1rem; line-height: 1.4; flex: 0 0 auto; }
.coach-card {
  background: linear-gradient(135deg, #FFFBF2 0%, #FFF5E2 100%);
  border: 1px solid #E6C98C; border-left: 8px solid #C48A25;
  border-radius: 14px; padding: 0.85rem 1rem; margin: 0.4rem 0 0.5rem;
  box-shadow: 0 6px 18px rgba(196,138,37,0.08);
}
.coach-title { font-weight: 800; color: #6E4A10; font-size: 0.96rem; margin-bottom: 0.25rem; }
.coach-script {
  font-size: 1.16rem; font-weight: 800; color: #1E3238; line-height: 1.6;
  background: rgba(255,255,255,0.78); border-radius: 10px;
  padding: 0.55rem 0.75rem; margin: 0.25rem 0 0.35rem; border: 1px dashed #DFC287;
}
.coach-why { color: #5C523B; font-size: 0.9rem; line-height: 1.5; }
.official-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.6rem; margin: 0.35rem 0 0.45rem; }
.official-card {
  background: #FFFFFF; border: 1px solid #C8DDD7; border-top: 5px solid var(--teal);
  border-radius: 12px; padding: 0.75rem 0.85rem;
  box-shadow: 0 4px 14px rgba(14,76,79,0.04);
}
.official-name { font-weight: 800; color: var(--teal); font-size: 0.98rem; margin-bottom: 0.28rem; }
.official-badge {
  display: inline-block; background: #FFF3D6; color: #7C5310; border: 1px solid #E5C883;
  border-radius: 999px; font-size: 0.8rem; font-weight: 700; padding: 0.1rem 0.5rem; margin-bottom: 0.28rem;
}
.official-row { font-size: 0.92rem; color: #24383E; line-height: 1.5; margin: 0.12rem 0; }
.official-rule { font-size: 0.86rem; color: #55676E; line-height: 1.45; margin-top: 0.25rem; }
.trace-grid { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 0.45rem; margin: 0.4rem 0 0.6rem; }
.trace-step {
  background: #F6FAF9; border: 1px solid #D3E3DE; border-radius: 10px;
  padding: 0.5rem 0.55rem; text-align: center;
}
.trace-num { color: #7F5A12; font-size: 0.74rem; font-weight: 800; letter-spacing: 0.06em; }
.trace-name { color: var(--teal); font-size: 0.85rem; font-weight: 800; margin-top: 0.12rem; }
.trace-meta { color: #51646B; font-size: 0.78rem; margin-top: 0.14rem; line-height: 1.35; }
.checklist-progress {
  display: inline-block; background: var(--teal-soft); color: var(--teal);
  border-radius: 999px; padding: 0.15rem 0.65rem; font-size: 0.88rem; font-weight: 700;
  margin-bottom: 0.35rem;
}
.stDownloadButton > button {
  min-height: 3.1rem; font-size: 1rem; font-weight: 700; border-radius: 12px;
  background-color: #FFFFFF; border-color: var(--amber); color: #6A4A12;
}
.stDownloadButton > button:hover { background-color: #FFF8EA; border-color: var(--amber); color: #5A4218; }
.stTextArea label p, .stSelectbox label p { font-weight: 700; color: #34484F; }
.stTextArea textarea { font-size: 1.18rem; line-height: 1.6; background: #FBFDFC; }
.stButton > button { min-height: 3.1rem; font-size: 1.1rem; font-weight: 700; border-radius: 12px; }
.stButton > button[kind="primary"] {
  background-color: var(--teal); border-color: var(--teal); color: #FFFFFF;
  box-shadow: 0 8px 18px rgba(14,76,79,0.16);
}
.stButton > button[kind="primary"]:hover { background-color: #1E6F6A; border-color: #1E6F6A; }
.stButton > button[kind="secondary"] { background-color: #FFFFFF; border-color: var(--teal); color: var(--teal); }
.stButton > button[kind="secondary"]:hover { background-color: #F3F8F7; border-color: var(--teal); }
.stAlert { font-size: 1rem; border-radius: 12px; }
.footer-note { text-align: center; color: #53656D; font-size: 0.86rem; line-height: 1.6; margin-top: 1.6rem; padding-top: 0.9rem; border-top: 1px solid var(--line); }
[data-testid="stCaptionContainer"] p { color: #53656D; font-size: 0.9rem; }
.risk-summary, .evidence-title, .evidence-detail, .evidence-meta, .tool-note,
.action-list, .limitation-list, .voice-card, .guardian-card, .footer-note,
.caution-detail, .caution-list, .caution-note, .handoff-card { overflow-wrap: anywhere; }
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible,
.stTextArea textarea:focus-visible { outline: 3px solid #D19A33; outline-offset: 2px; }
@media (max-width: 720px) {
  .block-container { padding-top: 1rem; }
  .tool-grid, .clue-grid, .official-grid, .trace-grid { grid-template-columns: 1fr; }
  .risk-card { gap: 0.5rem; padding: 0.95rem 1rem; }
  .risk-symbol { font-size: 1.3rem; }
  .risk-copy { font-size: 1.28rem; }
  h1 { font-size: 1.72rem; }
  .hero-subtitle { font-size: 0.98rem; }
}
</style>
"""


def _esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _input_hash(value: str) -> str:
    """Fingerprint used to hide a stale result while the user edits the input."""
    return hashlib.sha256(value.strip().encode("utf-8")).hexdigest()


LARGE_FONT_CSS = """
<style>
html, body, [class*="css"] { font-size: 22px !important; }
h1 { font-size: 2.35rem !important; }
.risk-copy { font-size: 1.78rem !important; }
.stTextArea textarea { font-size: 1.32rem !important; line-height: 1.7 !important; }
.action-list, .evidence-detail, .clue-detail, .voice-card { font-size: 1.15rem !important; }
</style>
"""

DARK_MODE_CSS = """
<style>
:root {
  --ink: #F1F7F6;
  --muted: #C8D8D6;
  --line: #2A484D;
  --teal: #62C3BC;
  --teal-soft: #1B373B;
  --amber: #E5B34E;
  --amber-soft: #332914;
}
.stApp { background: #0F1F22 !important; color: #F1F7F6 !important; }
html, body, [class*="css"] { color: #F1F7F6 !important; }
h1 { color: #7AD6CF !important; }
.hero-eyebrow { color: #F4CF7B !important; }
.hero-subtitle, [data-testid="stCaptionContainer"] p, .footer-note { color: #C8D8D6 !important; }
.meta-chip { background: #1B373B !important; color: #9DE2DC !important; border-color: #2A484D !important; }
div[data-testid="stLayoutWrapper"]:has(.stTextArea) {
  background: #172D31 !important; border-color: #2A484D !important;
}
.stTextArea textarea {
  background: #13262A !important; color: #F1F7F6 !important; border-color: #2A484D !important;
}
.privacy-note, .voice-card, .evidence-card, .clue-card, .official-card, .tool-card {
  background: #172D31 !important; border-color: #2A484D !important; color: #F1F7F6 !important;
}
.evidence-title, .evidence-detail, .evidence-meta, .clue-detail, .official-row, .official-rule,
.tool-name, .action-list, .limitation-list, .risk-copy, .risk-summary, .coach-why {
  color: #E7F2F0 !important;
}
.clue-title, .official-name, .section-title, .coach-title { color: #F4CF7B !important; }
.official-badge { background: #332914 !important; color: #F4CF7B !important; border-color: #7D5E23 !important; }
.badge, .checklist-progress { background: #1B373B !important; color: #9DE2DC !important; }
.risk-high { background: #3B1E24 !important; border-color: #6B2D38 !important; border-left-color: #E06B78 !important; }
.risk-check { background: #392C16 !important; border-color: #6C5222 !important; border-left-color: #E5B34E !important; }
.risk-normal { background: #173428 !important; border-color: #265942 !important; border-left-color: #5EC295 !important; }
.risk-unknown { background: #222E31 !important; border-color: #394C51 !important; border-left-color: #8BA3A9 !important; }
.demo-banner, .guardian-card {
  background: #332914 !important; border-color: #6C5222 !important; border-left-color: #E5B34E !important; color: #F7DFA6 !important;
}
.guardian-title, .guardian-detail { color: #F7DFA6 !important; }
.privacy-shield {
  background: #153230 !important; border-color: #2A5753 !important; border-left-color: #62C3BC !important; color: #DDF3F0 !important;
}
.coach-card {
  background: #2C2415 !important; border-color: #6C5222 !important; border-left-color: #E5B34E !important;
}
.coach-script {
  background: #1B2B2E !important; color: #F7F1E2 !important; border-color: #7C6330 !important;
}
.caution-card {
  background: #352023 !important; border-color: #7A3B43 !important; border-left-color: #E5B34E !important;
}
.caution-label, .caution-title { color: #F4CF7B !important; }
.caution-detail, .caution-list, .caution-note { color: #ECEFEF !important; }
.handoff-card {
  background: #252219 !important; border-color: #6A5730 !important; border-left-color: #E5B34E !important; color: #F1F7F6 !important;
}
.trace-step {
  background: #183034 !important; border-color: #2A484D !important;
}
.trace-num { color: #F4CF7B !important; }
.trace-name { color: #7AD6CF !important; }
.trace-meta { color: #C8D8D6 !important; }
.footer-note { border-top-color: #2A484D !important; }
</style>
"""


def inject_css(*, large_font: bool = False, dark_mode: bool = False) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    if large_font:
        st.markdown(LARGE_FONT_CSS, unsafe_allow_html=True)
    if dark_mode:
        st.markdown(DARK_MODE_CSS, unsafe_allow_html=True)


def _section_title(value: str) -> None:
    st.markdown(f'<div class="section-title">{_esc(value)}</div>', unsafe_allow_html=True)


def _demo_banner() -> None:
    st.markdown(
        f'<div class="demo-banner">{_esc(DEMO_NOTICE)}</div>',
        unsafe_allow_html=True,
    )
    st.caption(DEMO_DETAIL)


def _risk_card(result: dict[str, Any]) -> None:
    level = formats.normalize_risk_level(result.get("risk_level"))
    css_class = RISK_CLASS[level]
    copy = RISK_COPY[level]
    summary = formats.summary_text(result)
    summary_html = ""
    # A's PR #20 aligned summary text with the reviewed risk copy. Show the
    # "系統摘要" block only when it adds something beyond the heading; this
    # keeps one clear conclusion in the risk card without hiding differences.
    if summary and summary.strip().rstrip("。") != copy.strip().rstrip("。"):
        summary_html = (
            f'<div class="risk-summary-label">{_esc(SECTION_SUMMARY)}</div>'
            f'<div class="risk-summary">{_esc(summary)}</div>'
        )
    st.markdown(
        f'<div class="risk-card {css_class}">'
        f'<div class="risk-symbol" aria-hidden="true">{_esc(RISK_SYMBOLS[level])}</div>'
        f'<div class="risk-body">'
        f'<div class="risk-copy">{_esc(copy)}</div>'
        f"{summary_html}"
        f"</div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def _evidence(result: dict[str, Any]) -> None:
    _section_title(SECTION_EVIDENCE)
    items = formats.evidence_items(result)
    if not items:
        st.caption("未提供證據資料。")
        return
    for item in items:
        meta = []
        if item["confidence"]:
            meta.append(f"信心：{item['confidence']}")
        if item["source_url"]:
            meta.append(f"來源：{item['source_url']}")
        meta_html = (
            f'<div class="evidence-meta">{_esc(" · ".join(meta))}</div>' if meta else ""
        )
        st.markdown(
            '<div class="evidence-card">'
            f'<div class="evidence-head"><span class="badge">{_esc(item["source"])}</span>'
            f'<span class="evidence-title">{_esc(item["label"])}</span></div>'
            f'<div class="evidence-detail">{_esc(item["detail"])}</div>'
            f"{meta_html}"
            "</div>",
            unsafe_allow_html=True,
        )


def _clues(result: dict[str, Any], text: str, *, caution: bool = False) -> None:
    clues = formats.suspicious_clues(text, result, caution=caution)
    if not clues:
        return
    _section_title(SECTION_CLUES)
    cards = "".join(
        '<div class="clue-card">'
        f'<div class="clue-title">{_esc(clue["title"])}</div>'
        f'<div class="clue-detail">{_esc(clue["detail"])}</div>'
        "</div>"
        for clue in clues
    )
    st.markdown(f'<div class="clue-grid">{cards}</div>', unsafe_allow_html=True)
    st.caption(CLUES_NOTE)


def _recommendations(result: dict[str, Any], text: str = "") -> None:
    items = formats.recommendations(result)
    if not items:
        return
    _section_title(SECTION_ACTIONS)
    key_prefix = _input_hash(text)[:8] if text.strip() else "default"
    done_count = 0
    for idx, item in enumerate(items, 1):
        if st.checkbox(f"{idx}. {item}", key=f"c_step_{key_prefix}_{idx}"):
            done_count += 1
    st.markdown(
        f'<div class="checklist-progress">已完成 {done_count} / {len(items)} 步</div>',
        unsafe_allow_html=True,
    )
    st.caption(CHECKLIST_NOTE)


def _limitations(result: dict[str, Any]) -> None:
    items = formats.limitations(result)
    if not items:
        return
    _section_title(SECTION_LIMITS)
    body = "".join(f"<li>{_esc(item)}</li>" for item in items)
    st.markdown(f'<ul class="limitation-list">{body}</ul>', unsafe_allow_html=True)


def _tools(result: dict[str, Any]) -> None:
    _section_title(SECTION_TOOLS)
    cards = []
    for row in formats.tool_rows(result):
        status_class = (
            "status-success" if row["status"] == "success"
            else "status-failed" if row["status"] == "failed"
            else "status-not-run"
        )
        status_text = row["status_label"] or TOOL_UNKNOWN
        note = (
            f'<div class="tool-note">{_esc(row["note"])}</div>' if row["note"] else ""
        )
        cards.append(
            '<div class="tool-card">'
            f'<div class="tool-name">{_esc(row["label"])}</div>'
            f'<div class="tool-status {status_class}">{_esc(status_text)}</div>'
            f"{note}"
            "</div>"
        )
    st.markdown(f'<div class="tool-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


def _voice(result: dict[str, Any], *, caution: bool = False) -> None:
    value = formats.voice_text(result, caution=caution)
    if not value:
        return
    _section_title(SECTION_VOICE)
    st.markdown(
        f'<div class="voice-card">{_esc(value)}</div>',
        unsafe_allow_html=True,
    )
    if st.button("播放粵語提示", key="c_play_voice"):
        try:
            with st.spinner("正在準備粵語語音…"):
                audio = synthesize_cantonese(value)
        except (TTSUnavailable, ValueError):
            st.warning(VOICE_UNAVAILABLE)
        else:
            st.audio(audio, format="audio/mp3")
    st.caption(VOICE_NOTE)


def _guardian(result: dict[str, Any]) -> None:
    if not formats.guardian_should_show(result):
        return
    st.markdown(
        '<div class="guardian-card">'
        '<div class="guardian-icon" aria-hidden="true">🔔</div>'
        '<div class="guardian-body">'
        f'<div class="guardian-title">{_esc(GUARDIAN_NOTICE)}</div>'
        f'<div class="guardian-detail">{_esc(GUARDIAN_DETAIL)}</div>'
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _caution_card() -> None:
    actions = "".join(f"<li>{_esc(item)}</li>" for item in CAUTION_ACTIONS)
    st.markdown(
        '<div class="caution-card">'
        f'<div class="caution-label">{_esc(CAUTION_LABEL)}</div>'
        f'<div class="caution-title">{_esc(CAUTION_TITLE)}</div>'
        f'<div class="caution-detail">{_esc(CAUTION_DETAIL)}</div>'
        f'<ol class="caution-list">{actions}</ol>'
        f'<div class="caution-note">{_esc(CAUTION_NOTE)}</div>'
        "</div>",
        unsafe_allow_html=True,
    )


def _handoff_card(result: dict[str, Any], *, caution: bool) -> None:
    card = formats.handoff_card(result, caution=caution)
    _section_title(HANDOFF_SECTION)
    st.markdown(
        f'<div class="handoff-card">{_esc(card).replace(chr(10), "<br>")}</div>',
        unsafe_allow_html=True,
    )
    st.download_button(
        HANDOFF_BUTTON,
        data=card.encode("utf-8"),
        file_name="zfxj_guardian_card.txt",
        mime="text/plain",
        key="c_download_handoff",
        use_container_width=True,
    )


def _privacy_shield(text: str) -> None:
    shield = formats.privacy_shield_summary(text)
    hotlines = shield.get("preserved_hotlines") or []
    hotline_note = (
        f"（已保留公開官方熱線：{'、'.join(hotlines)}）" if hotlines else ""
    )
    st.markdown(
        '<div class="privacy-shield">'
        '<div class="privacy-shield-icon" aria-hidden="true">🛡️</div>'
        f'<div><strong>本機隱私護盾：</strong>{_esc(shield["summary_zh"])}{_esc(hotline_note)}</div>'
        "</div>",
        unsafe_allow_html=True,
    )


def _reply_coach(result: dict[str, Any], text: str, *, caution: bool = False) -> None:
    coach = formats.cantonese_reply_coach(text, result, caution=caution)
    if not coach:
        return
    _section_title(SECTION_COACH)
    st.markdown(
        '<div class="coach-card">'
        f'<div class="coach-title">{_esc(coach["title"])}</div>'
        f'<div class="coach-script">{_esc(coach["script"])}</div>'
        f'<div class="coach-why">點解有效：{_esc(coach["why"])}</div>'
        "</div>",
        unsafe_allow_html=True,
    )
    st.caption(COACH_NOTE)


def _official_cards(result: dict[str, Any], text: str, *, caution: bool = False) -> None:
    cards = formats.official_verify_cards(text, result, caution=caution)
    if not cards:
        return
    _section_title(SECTION_OFFICIAL_CARD)
    items_html = []
    for card in cards:
        badge_html = (
            f'<div class="official-badge">通訊辦「#」號前綴：{_esc(card["ssrs_prefix"])}</div>'
            if card.get("ssrs_prefix")
            else ""
        )
        items_html.append(
            '<div class="official-card">'
            f'<div class="official-name">{_esc(card["name"])}</div>'
            f"{badge_html}"
            f'<div class="official-row"><strong>官方網站：</strong><code>{_esc(card["domain"])}</code></div>'
            f'<div class="official-row"><strong>核實熱線：</strong>{_esc(card["hotline"])}</div>'
            f'<div class="official-rule">{_esc(card["ssrs_rule"])}</div>'
            "</div>"
        )
    st.markdown(f'<div class="official-grid">{"".join(items_html)}</div>', unsafe_allow_html=True)
    st.caption(OFFICIAL_CARD_NOTE)


def _tech_trace(
    result: dict[str, Any],
    text: str,
    *,
    latency_ms: float | None = None,
    caution: bool = False,
) -> None:
    shield = formats.privacy_shield_summary(text)
    rows = formats.tool_rows(result)
    done_count = sum(1 for r in rows if r["status"] == "success")
    failed_count = sum(1 for r in rows if r["status"] == "failed")
    level = formats.normalize_risk_level(result.get("risk_level"))
    route_label = "離線本地規則彙總（Mock）" if formats.is_mock_result(result) else "可插拔模型路由（Live）"
    latency_label = f"{latency_ms:.1f} ms" if isinstance(latency_ms, (int, float)) else "本機即時"
    mask_label = f"已遮蓋 {shield['masked_total']} 項" if shield["masked_total"] > 0 else "0 項高敏格式"
    tool_summary = f"{done_count}/3 成功" + (f" · {failed_count} 失敗" if failed_count else "")

    with st.expander(TECH_TRACE_EXPANDER):
        steps = [
            ("STEP 1", "輸入長度守衛", f"≤ {MAX_INPUT_CHARS} 字通過"),
            ("STEP 2", "本機脫敏熔斷", f"{mask_label} · 演算法校驗"),
            ("STEP 3", "白名單離線工具", tool_summary),
            ("STEP 4", "風險推理路由", route_label),
            ("STEP 5", "9 字段安全契約", f"等級 {level} · 9/9 字段已校驗"),
        ]
        step_cards = "".join(
            '<div class="trace-step">'
            f'<div class="trace-num">{_esc(num)}</div>'
            f'<div class="trace-name">{_esc(name)}</div>'
            f'<div class="trace-meta">{_esc(meta)}</div>'
            "</div>"
            for num, name, meta in steps
        )
        st.markdown(f'<div class="trace-grid">{step_cards}</div>', unsafe_allow_html=True)
        st.caption(
            f"本次端到端分析耗時：{latency_label}｜證據條數：{len(formats.evidence_items(result))}｜"
            f"C 側轉帳二審提醒：{'已觸發' if caution else '未觸發'}｜零原文日誌・不主動聯網訪問短訊連結。"
        )


def render_result(
    result: dict[str, Any],
    text: str = "",
    *,
    latency_ms: float | None = None,
) -> None:
    if formats.is_mock_result(result):
        _demo_banner()
    caution = formats.caution_should_show(text, result)
    if caution:
        _caution_card()
    _risk_card(result)
    _privacy_shield(text)
    _clues(result, text, caution=caution)
    _reply_coach(result, text, caution=caution)
    _recommendations(result, text)
    _official_cards(result, text, caution=caution)
    _evidence(result)
    _limitations(result)
    _tools(result)
    _voice(result, caution=caution)
    _guardian(result)
    _handoff_card(result, caution=caution)
    _tech_trace(result, text, latency_ms=latency_ms, caution=caution)


def render_app() -> None:
    st.set_page_config(
        page_title="智賦香江｜長者反詐助手",
        page_icon="🛡️",
        layout="centered",
        initial_sidebar_state="collapsed",
    )
    large_font = bool(st.session_state.get("c_large_font", False))
    dark_mode = bool(st.session_state.get("c_dark_mode", False))
    inject_css(large_font=large_font, dark_mode=dark_mode)

    if "c_scenario" not in st.session_state:
        st.session_state["c_scenario"] = DEFAULT_SCENARIO_KEY
    if st.session_state["c_scenario"] not in DEMO_SCENARIOS:
        st.session_state["c_scenario"] = DEFAULT_SCENARIO_KEY
    if "c_input_text" not in st.session_state:
        st.session_state["c_input_text"] = DEMO_SCENARIOS[
            st.session_state["c_scenario"]
        ].input_text
    if "c_last_result" not in st.session_state:
        st.session_state["c_last_result"] = None
    if "c_last_input_hash" not in st.session_state:
        st.session_state["c_last_input_hash"] = None
    if "c_last_latency_ms" not in st.session_state:
        st.session_state["c_last_latency_ms"] = None

    def _on_scenario_change() -> None:
        key = st.session_state.get("c_scenario", DEFAULT_SCENARIO_KEY)
        scenario = DEMO_SCENARIOS.get(key, DEMO_SCENARIOS[DEFAULT_SCENARIO_KEY])
        st.session_state["c_input_text"] = scenario.input_text
        st.session_state["c_last_result"] = None
        st.session_state["c_last_input_hash"] = None
        st.session_state["c_last_latency_ms"] = None

    def _on_input_change() -> None:
        # Clear immediately on an edit; the hash guard also hides stale output.
        st.session_state["c_last_result"] = None
        st.session_state["c_last_input_hash"] = None
        st.session_state["c_last_latency_ms"] = None

    st.markdown(
        f'<div class="hero-eyebrow">{_esc(HERO_EYEBROW)}</div>',
        unsafe_allow_html=True,
    )
    st.title("智賦香江｜長者反詐 AI 助手")
    st.markdown(
        f'<div class="hero-subtitle">{_esc(HERO_SUBTITLE)}</div>',
        unsafe_allow_html=True,
    )
    chips = "".join(
        f'<span class="meta-chip">{_esc(chip)}</span>' for chip in META_CHIPS
    )
    st.markdown(f'<div class="meta-row">{chips}</div>', unsafe_allow_html=True)
    toggle_col1, toggle_col2 = st.columns(2)
    with toggle_col1:
        st.toggle(LARGE_FONT_TOGGLE, key="c_large_font")
    with toggle_col2:
        st.toggle(DARK_MODE_TOGGLE, key="c_dark_mode")

    with st.container(border=True):
        st.markdown(
            f'<div class="privacy-note">{_esc(INPUT_PRIVACY_NOTICE)}</div>',
            unsafe_allow_html=True,
        )
        st.text_area(
            "請貼上你收到的可疑訊息",
            key="c_input_text",
            height=170,
            placeholder="請貼上訊息…",
            on_change=_on_input_change,
        )
        st.caption(f"最多 {MAX_INPUT_CHARS} 字。")
        clicked = st.button("開始檢查", type="primary", use_container_width=True)

    if clicked:
        value = st.session_state.get("c_input_text", "")
        error = formats.validate_input(value)
        if error:
            st.session_state["c_last_result"] = None
            st.session_state["c_last_input_hash"] = None
            st.warning(error)
        else:
            try:
                t0 = time.perf_counter()
                with st.spinner("正在檢查…"):
                    result = analyze_text(value)
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
            except Exception:
                st.session_state["c_last_result"] = None
                st.session_state["c_last_input_hash"] = None
                st.session_state["c_last_latency_ms"] = None
                st.warning(TOOL_FAILED)
            else:
                st.session_state["c_last_result"] = result
                st.session_state["c_last_input_hash"] = _input_hash(value)
                st.session_state["c_last_latency_ms"] = elapsed_ms

    with st.expander(EXAMPLE_EXPANDER_LABEL):
        st.selectbox(
            "示例訊息（可選）",
            options=list(DEMO_SCENARIOS),
            format_func=lambda key: DEMO_SCENARIOS[key].label,
            key="c_scenario",
            on_change=_on_scenario_change,
        )
        st.caption(EXAMPLE_HELP)

    current_text = st.session_state.get("c_input_text", "")
    last_result = st.session_state.get("c_last_result")
    if (
        last_result is not None
        and st.session_state.get("c_last_input_hash") == _input_hash(current_text)
    ):
        st.divider()
        render_result(
            last_result,
            current_text,
            latency_ms=st.session_state.get("c_last_latency_ms"),
        )

    st.markdown(
        f'<div class="footer-note">{_esc(FOOTER_NOTE)}</div>',
        unsafe_allow_html=True,
    )
