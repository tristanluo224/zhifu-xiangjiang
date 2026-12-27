"""Streamlit rendering for the C module (elder-facing flow backed by A)."""
from __future__ import annotations

import hashlib
import html
from typing import Any

import streamlit as st

from voice.tts import TTSUnavailable, synthesize_cantonese

from . import formats
from .backend import analyze_text
from .mock_data import DEFAULT_SCENARIO_KEY, DEMO_SCENARIOS
from .texts import (
    DEMO_DETAIL,
    DEMO_NOTICE,
    GUARDIAN_DETAIL,
    GUARDIAN_NOTICE,
    INPUT_PRIVACY_NOTICE,
    MAX_INPUT_CHARS,
    RISK_COPY,
    SECTION_ACTIONS,
    SECTION_EVIDENCE,
    SECTION_LIMITS,
    SECTION_SUMMARY,
    SECTION_TOOLS,
    SECTION_VOICE,
    TOOL_FAILED,
    TOOL_UNKNOWN,
    VOICE_UNAVAILABLE,
)

RISK_CLASS = {
    "HIGH": "risk-high",
    "CHECK": "risk-check",
    "NO_OBVIOUS_RISK": "risk-normal",
    "UNKNOWN": "risk-unknown",
}

CSS = """
<style>
.stApp { background: #F7FAF9; }
[data-testid="stToolbar"], [data-testid="stHeader"], [data-testid="stBaseButton-header"], .stAppDeployButton, footer { display: none !important; }
.block-container { max-width: 940px; padding-top: 1.1rem; padding-bottom: 2.5rem; }
html, body, [class*="css"] {
  font-family: "Microsoft JhengHei", "Noto Sans TC", "PingFang HK", sans-serif;
  font-size: 18px;
}
h1 { color: #0E4C4F; font-size: 2.15rem; line-height: 1.35; letter-spacing: 0.01em; }
.demo-banner {
  background: #FBF1D9; border: 1px solid #E4C681; border-left: 8px solid #C48A25;
  border-radius: 14px; color: #5A4218; font-size: 1.1rem; font-weight: 700;
  padding: 0.8rem 1rem; margin: 0.5rem 0 0.3rem 0;
}
.privacy-note {
  background: #F3F8F7; border: 1px solid #D9E6E3; border-left: 6px solid #1E6F6A;
  border-radius: 12px; color: #294046; font-size: 1rem; line-height: 1.6;
  padding: 0.75rem 0.9rem; margin: 0.4rem 0 0.6rem 0;
}
.risk-card {
  border-radius: 18px; padding: 1.15rem 1.25rem; margin: 0.8rem 0 0.6rem 0;
  border-left-width: 10px; border-left-style: solid;
}
.risk-high { background: #FDF0F0; border-left-color: #B23A48; }
.risk-check { background: #FFF6E6; border-left-color: #B97A12; }
.risk-normal { background: #EEF7F2; border-left-color: #2E7D5B; }
.risk-unknown { background: #F1F4F5; border-left-color: #6B7A80; }
.risk-copy { font-size: 1.55rem; font-weight: 800; line-height: 1.55; color: #25323A; }
.section-title {
  color: #0E4C4F; font-size: 1.15rem; font-weight: 800;
  margin: 1.05rem 0 0.45rem 0;
}
.evidence-card {
  background: #FFFFFF; border: 1px solid #D9E6E3; border-radius: 12px;
  padding: 0.7rem 0.85rem; margin: 0.45rem 0; line-height: 1.55;
}
.evidence-head { margin-bottom: 0.2rem; }
.badge {
  display: inline-block; background: #DFEEEB; color: #0E4C4F; border-radius: 999px;
  font-size: 0.83rem; font-weight: 700; padding: 0.15rem 0.55rem; margin-right: 0.45rem;
}
.evidence-title { font-weight: 700; color: #25323A; }
.evidence-detail { color: #46545B; font-size: 0.98rem; }
.evidence-meta { color: #6B7A80; font-size: 0.86rem; margin-top: 0.2rem; }
.action-list, .limitation-list { padding-left: 1.25rem; line-height: 1.65; }
.action-list { font-size: 1.08rem; color: #25323A; }
.limitation-list { font-size: 0.97rem; color: #5F6E75; }
.tool-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 0.6rem; }
.tool-card {
  background: #FFFFFF; border: 1px solid #D9E6E3; border-radius: 12px;
  padding: 0.6rem 0.7rem; min-height: 5.2rem;
}
.tool-name { color: #5F6E75; font-size: 0.85rem; }
.tool-status { font-size: 1.08rem; font-weight: 800; margin-top: 0.2rem; }
.status-success { color: #1E6F6A; }
.status-failed { color: #B23A48; }
.status-not-run { color: #6B7A80; }
.tool-note { color: #B97A12; font-size: 0.82rem; margin-top: 0.2rem; line-height: 1.35; }
.voice-card {
  background: #F3F8F7; border-left: 6px solid #D19A33; border-radius: 12px;
  padding: 0.75rem 0.9rem; font-size: 1.12rem; line-height: 1.6; color: #25323A;
}
.guardian-card {
  background: #FFF6E6; border: 1px solid #E4C681; border-left: 8px solid #C48A25;
  border-radius: 14px; padding: 0.85rem 1rem; margin-top: 1rem;
}
.guardian-title { font-weight: 800; color: #6A4A12; }
.guardian-detail { color: #6A5A3E; font-size: 0.92rem; margin-top: 0.15rem; }
.stTextArea textarea { font-size: 1.18rem; line-height: 1.6; }
.stButton > button {
  min-height: 3.1rem; font-size: 1.1rem; font-weight: 700; border-radius: 12px;
}
.stButton > button[kind="primary"] {
  background-color: #0E4C4F; border-color: #0E4C4F; color: #FFFFFF;
}
.stButton > button[kind="primary"]:hover {
  background-color: #1E6F6A; border-color: #1E6F6A;
}
.stButton > button[kind="secondary"] {
  background-color: #FFFFFF; border-color: #0E4C4F; color: #0E4C4F;
}
.stButton > button[kind="secondary"]:hover {
  background-color: #F3F8F7; border-color: #0E4C4F;
}
.stAlert { font-size: 1rem; }
@media (max-width: 720px) {
  .tool-grid { grid-template-columns: 1fr; }
  .risk-copy { font-size: 1.32rem; }
  h1 { font-size: 1.75rem; }
}
</style>
"""


def _esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _input_hash(value: str) -> str:
    """Fingerprint used to hide a stale result while the user edits the input."""
    return hashlib.sha256(value.strip().encode("utf-8")).hexdigest()


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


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
    st.markdown(
        f'<div class="risk-card {css_class}">'
        f'<div class="risk-copy">{_esc(copy)}</div>'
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


def _recommendations(result: dict[str, Any]) -> None:
    items = formats.recommendations(result)
    if not items:
        return
    _section_title(SECTION_ACTIONS)
    body = "".join(f"<li>{_esc(item)}</li>" for item in items)
    st.markdown(f'<ol class="action-list">{body}</ol>', unsafe_allow_html=True)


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


def _voice(result: dict[str, Any]) -> None:
    value = formats.voice_text(result)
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


def _guardian(result: dict[str, Any]) -> None:
    if not formats.guardian_should_show(result):
        return
    st.markdown(
        '<div class="guardian-card">'
        f'<div class="guardian-title">{_esc(GUARDIAN_NOTICE)}</div>'
        f'<div class="guardian-detail">{_esc(GUARDIAN_DETAIL)}</div>'
        "</div>",
        unsafe_allow_html=True,
    )


def render_result(result: dict[str, Any]) -> None:
    if formats.is_mock_result(result):
        _demo_banner()
    _risk_card(result)
    summary = formats.summary_text(result)
    if summary:
        _section_title(SECTION_SUMMARY)
        st.write(summary)
    _evidence(result)
    _recommendations(result)
    _limitations(result)
    _tools(result)
    _voice(result)
    _guardian(result)


def render_app() -> None:
    st.set_page_config(
        page_title="智賦香江｜長者反詐助手",
        page_icon="🛡️",
        layout="centered",
        initial_sidebar_state="collapsed",
    )
    inject_css()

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

    def _on_scenario_change() -> None:
        key = st.session_state.get("c_scenario", DEFAULT_SCENARIO_KEY)
        scenario = DEMO_SCENARIOS.get(key, DEMO_SCENARIOS[DEFAULT_SCENARIO_KEY])
        st.session_state["c_input_text"] = scenario.input_text
        st.session_state["c_last_result"] = None
        st.session_state["c_last_input_hash"] = None

    st.title("智賦香江｜長者反詐 AI 助手")
    st.caption("幫你睇清楚可疑訊息，同你講下一步可以點做。")
    st.caption("本地優先 · 分析結果會標明是否為演示模式。")

    st.selectbox(
        "示例訊息（可選）",
        options=list(DEMO_SCENARIOS),
        format_func=lambda key: DEMO_SCENARIOS[key].label,
        key="c_scenario",
        on_change=_on_scenario_change,
    )
    st.caption("可選虛構示例快速試用；也可以直接貼上自己收到的訊息。")

    st.markdown(
        f'<div class="privacy-note">{_esc(INPUT_PRIVACY_NOTICE)}</div>',
        unsafe_allow_html=True,
    )
    st.text_area(
        "請貼上你收到的可疑訊息",
        key="c_input_text",
        height=170,
        placeholder="請貼上訊息…",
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
                with st.spinner("正在檢查…"):
                    result = analyze_text(value)
            except Exception:
                st.session_state["c_last_result"] = None
                st.session_state["c_last_input_hash"] = None
                st.warning(TOOL_FAILED)
            else:
                st.session_state["c_last_result"] = result
                st.session_state["c_last_input_hash"] = _input_hash(value)

    current_text = st.session_state.get("c_input_text", "")
    last_result = st.session_state.get("c_last_result")
    if (
        last_result is not None
        and st.session_state.get("c_last_input_hash") == _input_hash(current_text)
    ):
        st.divider()
        render_result(last_result)
    st.caption("C 模組 · 已接入分析引擎 · 不會向任何人發送守護人通知")
