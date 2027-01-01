"""C module tests: input validation, A→C integration and Streamlit flow.

Run from the repository root:
    python -B tests/test_ui.py -v
The suite uses A's mock mode, fictitious sample text and no real personal data.
"""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from ui import formats  # noqa: E402
from ui.backend import analyze_text  # noqa: E402
from ui.mock_data import DEMO_SCENARIOS  # noqa: E402
from ui.texts import (  # noqa: E402
    CAUTION_LABEL,
    CAUTION_NOTE,
    CAUTION_TITLE,
    CAUTION_VOICE,
    DEMO_NOTICE,
    EMPTY_INPUT_MESSAGE,
    HANDOFF_BUTTON,
    HANDOFF_SECTION,
    HANDOFF_TITLE,
    HOTLINE,
    MAX_INPUT_CHARS,
    TOO_LONG_MESSAGE,
    TOOL_NOT_RUN,
    TOOL_DONE,
    TOOL_FAILED,
    VOICE_NOTE,
    VOICE_UNAVAILABLE,
)
from voice.tts import TTSUnavailable, synthesize_cantonese  # noqa: E402

APP = ROOT / "app.py"
HIGH_TEXT = DEMO_SCENARIOS["high"].input_text
CUSTOM_TEXT = "這是一段不是示範樣本的訊息，請幫我看看。"
# Known A-mock false negative: "change phone + urgent money + transfer + don't
# call". C shows a narrow transfer-caution supplement without changing A's
# judgement or the nine-field result.
CAUTION_TEXT = "【虛構】媽，我換咗電話，急住用錢，請立即轉帳畀我，唔好打嚟。"


def all_markdown(at: AppTest) -> str:
    return "\n".join(item.value for item in at.markdown)


def mock_env() -> dict[str, str]:
    return {
        "MODEL_PROVIDER": "mock",
        "MODEL_API_KEY": "",
        "MODEL_BASE_URL": "",
        "MODEL_NAME": "",
    }


class HelperTests(unittest.TestCase):
    def test_validate_input(self):
        self.assertEqual(formats.validate_input(""), EMPTY_INPUT_MESSAGE)
        self.assertEqual(formats.validate_input("   \n"), EMPTY_INPUT_MESSAGE)
        self.assertIsNone(formats.validate_input("短訊"))
        self.assertEqual(
            formats.validate_input("x" * (MAX_INPUT_CHARS + 1)), TOO_LONG_MESSAGE
        )
        self.assertIsNone(formats.validate_input("x" * MAX_INPUT_CHARS))

    def test_mock_fixtures_cover_all_levels_and_honest_states(self):
        # Shape/level fixtures for D's empty-tool checks, not current defaults.
        self.assertEqual(
            {s.result["risk_level"] for s in DEMO_SCENARIOS.values()},
            {"HIGH", "CHECK", "NO_OBVIOUS_RISK", "UNKNOWN"},
        )
        for scenario in DEMO_SCENARIOS.values():
            result = scenario.result
            self.assertTrue(result["is_mock"])
            self.assertEqual(
                set(result["tool_status"].values()), {"not_run"}
            )
            self.assertTrue(result["limitations"])
            self.assertTrue(result["evidence"])
            self.assertTrue(all(e["source_type"] == "mock" for e in result["evidence"]))
            self.assertEqual(
                result["guardian_alert"], result["risk_level"] == "HIGH"
            )

    def test_backend_adapter_returns_a_nine_field_result(self):
        with patch.dict(os.environ, mock_env()):
            result = analyze_text(HIGH_TEXT)
        self.assertEqual(set(result), set(DEMO_SCENARIOS["high"].result))
        self.assertTrue(formats.is_mock_result(result))
        self.assertEqual(result["risk_level"], "HIGH")
        self.assertEqual(result["tool_status"], {
            "url_check": "success",
            "search_scam_db": "success",
            "lookup_official": "success",
        })
        source_types = {item["source_type"] for item in result["evidence"]}
        self.assertTrue({"scam_db", "url_check", "official_source"} <= source_types)
        self.assertTrue(any("HK-SCAM-0002" in item["label"] for item in result["evidence"]))
        self.assertEqual({row["key"] for row in formats.tool_rows(result)}, {
            "url_check", "search_scam_db", "lookup_official",
        })

    def test_guardian_only_for_high_with_flag(self):
        self.assertTrue(formats.guardian_should_show({"risk_level": "HIGH", "guardian_alert": True}))
        self.assertFalse(formats.guardian_should_show({"risk_level": "HIGH", "guardian_alert": False}))
        self.assertFalse(formats.guardian_should_show({"risk_level": "UNKNOWN", "guardian_alert": True}))

    def test_caution_safety_net_is_narrow(self):
        low = {"risk_level": "NO_OBVIOUS_RISK", "guardian_alert": False}
        self.assertTrue(formats.caution_should_show(CAUTION_TEXT, low))
        # False positives that the audit caught must stay quiet.
        self.assertFalse(
            formats.caution_should_show("我聽日轉帳畀你，唔急，到時再傾。", low)
        )
        self.assertFalse(
            formats.caution_should_show("長者中心提醒：換領會員證，切勿轉帳給陌生人。", low)
        )
        # Only the low-risk branch; A's HIGH already warns on its own.
        self.assertFalse(
            formats.caution_should_show(
                CAUTION_TEXT, {"risk_level": "HIGH", "guardian_alert": True}
            )
        )
        self.assertFalse(formats.caution_should_show("", low))
        self.assertFalse(formats.caution_should_show(None, low))
        # Spoken prompt must agree with the caution card instead of repeating
        # A's low-risk line; without a caution A's own prompt is untouched.
        low_voice = {
            "risk_level": "NO_OBVIOUS_RISK",
            "voice_text": "暫時睇唔到明顯風險，記得核對邊個發畀你。",
        }
        self.assertEqual(formats.voice_text(low_voice, caution=True), CAUTION_VOICE)
        self.assertEqual(
            formats.voice_text(low_voice, caution=False),
            "暫時睇唔到明顯風險，記得核對邊個發畀你。",
        )
        # Exact phrase from D's PR #21 review reproduction is now caught at A
        # module root as HIGH; C-side caution remains active as defense-in-depth
        # whenever an upstream provider returns NO_OBVIOUS_RISK.
        review_text = "【虛構】我換咗電話，好急，快啲轉帳，唔好打電話。"
        with patch.dict(os.environ, mock_env()):
            review_result = analyze_text(review_text)
        self.assertEqual(review_result["risk_level"], "HIGH")
        self.assertTrue(formats.caution_should_show(review_text, low))
        self.assertEqual(
            formats.voice_text(low_voice, caution=True), CAUTION_VOICE
        )

    def test_suspicious_clues_are_elder_readable_and_never_echo_pii(self):
        pii_scam = (
            "【香港郵政】請於24小時內點擊 hkpost-delivery.example 更新資料，"
            "驗證碼 482910，電話 +852 9123 4567。"
        )
        with patch.dict(os.environ, mock_env()):
            high = analyze_text(pii_scam)
            normal = analyze_text(DEMO_SCENARIOS["normal"].input_text)
        clues = formats.suspicious_clues(pii_scam, high)
        self.assertTrue(2 <= len(clues) <= 4)
        joined = " ".join(c["title"] + c["detail"] for c in clues)
        self.assertNotIn("482910", joined)
        self.assertNotIn("9123 4567", joined)
        self.assertEqual(formats.suspicious_clues(DEMO_SCENARIOS["normal"].input_text, normal), [])

    def test_hk_ssrs_official_card_coach_and_privacy_shield(self):
        pii_hkpost = (
            "【香港郵政】你的包裹未能派送，請按 hkpost-delivery.example 繳費，"
            "身份證 A123456(3)，驗證碼 482910，查詢熱線 18222。"
        )
        with patch.dict(os.environ, mock_env()):
            high = analyze_text(pii_hkpost)
            hketoll = analyze_text(DEMO_SCENARIOS["hketoll"].input_text)
            family = analyze_text(DEMO_SCENARIOS["family_transfer"].input_text)
            normal = analyze_text(DEMO_SCENARIOS["normal"].input_text)

        # 1. HK OFCA '#' SSRS check catches missing '#' prefix on HKPost / HKeToll
        ssrs_post = formats.hk_ssrs_missing_notice(pii_hkpost, high)
        self.assertIsNotNone(ssrs_post)
        self.assertIn("#HKPost", ssrs_post["detail"])
        self.assertNotIn("A123456", ssrs_post["detail"])

        ssrs_etoll = formats.hk_ssrs_missing_notice(DEMO_SCENARIOS["hketoll"].input_text, hketoll)
        self.assertIsNotNone(ssrs_etoll)
        self.assertIn("#HKeToll", ssrs_etoll["detail"])

        # 2. Official verify cards match institution + ADCC 18222 offline
        cards = formats.official_verify_cards(pii_hkpost, high)
        self.assertEqual(len(cards), 2)
        self.assertEqual(cards[0]["domain"], "hongkongpost.hk")
        self.assertEqual(cards[0]["hotline"], "2921 2222")
        self.assertIn("18222", cards[1]["hotline"])
        self.assertEqual(formats.official_verify_cards(DEMO_SCENARIOS["normal"].input_text, normal), [])

        # 3. Cantonese reply coach adapts to tactic without echoing raw input
        coach_family = formats.cantonese_reply_coach(DEMO_SCENARIOS["family_transfer"].input_text, family)
        self.assertIsNotNone(coach_family)
        self.assertIn("舊電話", coach_family["script"])
        self.assertNotIn("唔好打嚟", coach_family["script"])

        coach_post = formats.cantonese_reply_coach(pii_hkpost, high)
        self.assertIsNotNone(coach_post)
        self.assertIn("連結", coach_post["script"])
        self.assertNotIn("482910", coach_post["script"])
        self.assertIsNone(formats.cantonese_reply_coach(DEMO_SCENARIOS["normal"].input_text, normal))

        # 4. Privacy shield receipt counts masked fields & preserves official hotlines, zero PII echo
        shield = formats.privacy_shield_summary(pii_hkpost)
        self.assertTrue(shield["ok"])
        self.assertEqual(shield["masked_total"], 2)
        self.assertIn("1 個身份證號碼", shield["summary_zh"])
        self.assertIn("1 個一次性驗證碼", shield["summary_zh"])
        self.assertIn("18222", shield["preserved_hotlines"])
        self.assertNotIn("A123456", shield["summary_zh"])
        self.assertNotIn("482910", shield["summary_zh"])

        # 5. Investment scam (SFC) & WhatsApp hijack cards/coaches (zero PII echo)
        inv_msg = "【虛構】老師帶單內幕貼士，保證回報，要求交解凍費先可提現，驗證碼 482910。"
        wa_msg = "【虛構】請掃二維碼登入網頁版並交出 WhatsApp 轉移碼 654-321，AI 仿聲急借錢。"
        with patch.dict(os.environ, mock_env()):
            inv_res = analyze_text(inv_msg)
            wa_res = analyze_text(wa_msg)
        inv_cards = formats.official_verify_cards(inv_msg, inv_res)
        self.assertEqual(inv_cards[0]["domain"], "sfc.hk/tc/alert-list")
        self.assertEqual(inv_cards[0]["hotline"], "2231 1222")
        inv_coach = formats.cantonese_reply_coach(inv_msg, inv_res)
        self.assertIsNotNone(inv_coach)
        self.assertIn("證監會", inv_coach["script"])
        self.assertNotIn("482910", inv_coach["script"])
        wa_coach = formats.cantonese_reply_coach(wa_msg, wa_res)
        self.assertIsNotNone(wa_coach)
        self.assertIn("二維碼", wa_coach["script"])
        self.assertNotIn("654-321", wa_coach["script"])

    def test_handoff_card_is_safe_and_family_readable(self):
        with patch.dict(os.environ, mock_env()):
            high = analyze_text(HIGH_TEXT)
            low = analyze_text(CAUTION_TEXT)
        high_card = formats.handoff_card(high)
        self.assertIn(HANDOFF_TITLE, high_card)
        self.assertIn("高度可疑", high_card)
        self.assertIn(HOTLINE, high_card)
        self.assertEqual(high_card.count("18222"), 1)
        self.assertIn("演示模式", high_card)
        self.assertIn("不含你貼上的原文", high_card)
        self.assertNotIn(HIGH_TEXT, high_card)
        self.assertNotIn("hkpost", high_card)
        self.assertNotIn("http", high_card)
        self.assertNotIn("HK-SCAM", high_card)
        self.assertLess(len(high_card), 1200)

        caution_card = formats.handoff_card(low, caution=True)
        self.assertIn(CAUTION_TITLE, caution_card)
        self.assertIn("系統原本判斷", caution_card)
        self.assertIn(HOTLINE, caution_card)
        self.assertNotIn(CAUTION_TEXT, caution_card)

        live_card = formats.handoff_card({**high, "is_mock": False})
        self.assertNotIn("演示模式", live_card)
        self.assertIn(HANDOFF_TITLE, live_card)

    def test_tool_rows_show_not_run_and_no_match_message(self):
        rows = formats.tool_rows(DEMO_SCENARIOS["high"].result)
        self.assertEqual({row["status_label"] for row in rows}, {TOOL_NOT_RUN})
        self.assertFalse(any(row["status_label"] == TOOL_DONE for row in rows))
        risky = {
            "risk_level": "CHECK",
            "guardian_alert": False,
            "tool_status": {
                "url_check": "success",
                "search_scam_db": "success",
                "lookup_official": "failed",
            },
            "evidence": [],
        }
        rows = formats.tool_rows(risky)
        by_key = {row["key"]: row for row in rows}
        self.assertEqual(by_key["url_check"]["status_label"], TOOL_DONE)
        self.assertEqual(by_key["url_check"]["note"], "本地清單未匹配")
        self.assertEqual(by_key["search_scam_db"]["note"], "本地資料未有相符記錄")
        self.assertEqual(by_key["lookup_official"]["status_label"], TOOL_FAILED)

    def test_tts_input_guards_do_not_need_network(self):
        with self.assertRaises(ValueError):
            synthesize_cantonese("")
        with self.assertRaises(ValueError):
            synthesize_cantonese("x" * 301)


class AppTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, mock_env())
        self.env.start()
        self.addCleanup(self.env.stop)

    def _app(self) -> AppTest:
        return AppTest.from_file(str(APP)).run(timeout=30)

    def test_initial_page_and_empty_input(self):
        at = self._app()
        self.assertFalse(at.exception)
        self.assertIn("智賦香江", at.title[0].value)
        self.assertIn("請先刪走姓名", all_markdown(at))
        self.assertEqual(at.text_area[0].value, HIGH_TEXT)
        self.assertNotIn("證據與來源", all_markdown(at))
        at.text_area[0].set_value("").run()
        with patch("ui.render.analyze_text") as backend:
            at.button[0].click().run()
        backend.assert_not_called()
        self.assertTrue(any(EMPTY_INPUT_MESSAGE in item.value for item in at.warning))
        self.assertNotIn("高度可疑", all_markdown(at))

    def test_too_long_input(self):
        at = self._app()
        at.text_area[0].set_value("x" * (MAX_INPUT_CHARS + 1)).run()
        with patch("ui.render.analyze_text") as backend:
            at.button[0].click().run()
        backend.assert_not_called()
        self.assertTrue(any(TOO_LONG_MESSAGE in item.value for item in at.warning))

    def test_high_risk_flow_uses_backend_result(self):
        expected = analyze_text(HIGH_TEXT)
        at = self._app()
        at.button[0].click().run()
        rendered = all_markdown(at)
        self.assertIn(formats.risk_copy(expected["risk_level"]), rendered)
        self.assertIn(expected["summary"], rendered)
        # A's aligned summary must not be shown twice when it matches the
        # reviewed risk heading. If it differs, both remain visible.
        aligned_summary = expected["summary"].strip().rstrip("。")
        aligned_copy = formats.risk_copy(expected["risk_level"]).strip().rstrip("。")
        if aligned_summary == aligned_copy:
            self.assertEqual(rendered.count(expected["summary"]), 1)
        self.assertIn(DEMO_NOTICE, rendered)
        if formats.is_mock_result(expected):
            self.assertIn("演示模式", rendered)
        for row in formats.tool_rows(expected):
            self.assertIn(row["status_label"], rendered)
        self.assertEqual(
            {row["status"] for row in formats.tool_rows(expected)}, {"success"}
        )
        self.assertIn(TOOL_DONE, rendered)
        if formats.guardian_should_show(expected):
            self.assertIn("模擬守護人提示", rendered)
        self.assertIn("本機隱私護盾", rendered)
        self.assertIn("唔知點覆？粵語防騙反問口訣", rendered)
        self.assertIn("本港官方核實名片", rendered)
        self.assertIn("#HKPost", rendered)
        self.assertIn("hongkongpost.hk", rendered)
        self.assertIn("9 字段安全契約", rendered)
        self.assertNotIn("只支援固定示例", rendered)
        self.assertNotIn("絕對安全", rendered)

    def test_caution_safety_net_renders_above_a_original_judgement(self):
        # Simulate an upstream model returning NO_OBVIOUS_RISK on a transfer
        # impersonation text to verify C's defense-in-depth caution layer.
        low_stub = {
            **DEMO_SCENARIOS["normal"].result,
            "is_mock": True,
        }
        at = self._app()
        at.text_area[0].set_value(CAUTION_TEXT).run()
        with patch("ui.render.analyze_text", return_value=low_stub):
            at.button[0].click().run()
        rendered = all_markdown(at)
        self.assertIn(CAUTION_LABEL, rendered)
        self.assertIn(CAUTION_TITLE, rendered)
        self.assertIn(CAUTION_NOTE, rendered)
        # A's original result remains visible and unchanged; no new risk level
        # and no fabricated guardian alert.
        self.assertIn(formats.risk_copy("NO_OBVIOUS_RISK"), rendered)
        self.assertNotIn("模擬守護人提示", rendered)
        self.assertNotIn(CAUTION_TEXT, rendered)
        # The spoken/displayed Cantonese prompt follows the caution, not A's
        # low-risk voice_text; the original A judgement stays visible above.
        self.assertIn(CAUTION_VOICE, rendered)
        self.assertNotIn("暫時睇唔到明顯風險", rendered)
        # The playback button must synthesize the same caution phrase, not A's
        # low-risk line (TTS is mocked; no network call in tests).
        with patch("ui.render.synthesize_cantonese", return_value=b"mp3") as synth:
            at.button(key="c_play_voice").click().run()
        synth.assert_called_once_with(CAUTION_VOICE)
        caution_index = next(
            i for i, item in enumerate(at.markdown) if 'class="caution-card"' in item.value
        )
        risk_index = next(
            i for i, item in enumerate(at.markdown) if 'class="risk-card' in item.value
        )
        self.assertLess(caution_index, risk_index)

    def test_handoff_card_is_rendered_and_downloadable(self):
        at = self._app()
        at.button[0].click().run()
        rendered = all_markdown(at)
        self.assertIn(HANDOFF_SECTION, rendered)
        self.assertIn(HANDOFF_TITLE, rendered)
        self.assertIn(HOTLINE, rendered)
        self.assertIn("演示模式", rendered)
        cards = [
            item.value for item in at.markdown if 'class="handoff-card"' in item.value
        ]
        self.assertEqual(len(cards), 1)
        self.assertNotIn(HIGH_TEXT, cards[0])
        self.assertNotIn("hkpost", cards[0])
        self.assertNotIn("http", cards[0])
        self.assertEqual(
            [button.label for button in at.download_button], [HANDOFF_BUTTON]
        )
        self.assertEqual(at.download_button[0].key, "c_download_handoff")

    def test_examples_use_backend_and_clear_stale_results(self):
        at = self._app()
        for key in ("high", "check", "normal", "unknown"):
            with self.subTest(example=key):
                at.selectbox[0].set_value(key).run()
                self.assertNotIn("證據與來源", all_markdown(at))
                expected = analyze_text(DEMO_SCENARIOS[key].input_text)
                at.button[0].click().run()
                rendered = all_markdown(at)
                self.assertIn(formats.risk_copy(expected["risk_level"]), rendered)
                for row in formats.tool_rows(expected):
                    self.assertIn(row["status_label"], rendered)
                    if row["note"]:
                        self.assertIn(row["note"], rendered)
                self.assertEqual(
                    "模擬守護人提示" in rendered,
                    formats.guardian_should_show(expected),
                )

    def test_custom_input_is_analysed_and_hides_old_result(self):
        expected = analyze_text(CUSTOM_TEXT)
        at = self._app()
        at.text_area[0].set_value(CUSTOM_TEXT).run()
        self.assertNotIn("證據與來源", all_markdown(at))
        at.button[0].click().run()
        rendered = all_markdown(at)
        self.assertIn("證據與來源", rendered)
        self.assertIn(formats.risk_copy(expected["risk_level"]), rendered)
        self.assertNotIn("只支援固定示例", rendered)
        at.text_area[0].set_value("另一段文字").run()
        self.assertNotIn("證據與來源", all_markdown(at))

    def test_live_result_hides_demo_banner_and_shows_real_tool_states(self):
        live = {
            "risk_level": "CHECK",
            "summary": "需要核实。",
            "evidence": [
                {
                    "source_type": "url_check",
                    "label": "测试：网址特征",
                    "detail": "测试用结果，未访问网址。",
                    "source_url": None,
                    "confidence": "medium",
                }
            ],
            "recommendations": ["先核实发件人"],
            "voice_text": "呢條訊息需要核實。",
            "guardian_alert": False,
            "limitations": ["测试用结果"],
            "tool_status": {
                "url_check": "success",
                "search_scam_db": "not_run",
                "lookup_official": "failed",
            },
            "is_mock": False,
        }
        with patch("ui.render.analyze_text", return_value=live):
            at = self._app()
            at.button[0].click().run()
        rendered = all_markdown(at)
        self.assertIn("需要核實", rendered)
        self.assertNotIn("演示模式", rendered)
        self.assertIn(TOOL_DONE, rendered)
        self.assertIn(TOOL_FAILED, rendered)
        self.assertIn(TOOL_NOT_RUN, rendered)
        self.assertNotIn("模擬守護人提示", rendered)

    def test_backend_failure_is_safe_and_does_not_echo_input(self):
        at = self._app()
        at.text_area[0].set_value("這段文字不應出現在錯誤提示").run()
        with patch("ui.render.analyze_text", side_effect=RuntimeError("raw-secret-input")):
            at.button[0].click().run()
        self.assertTrue(any(TOOL_FAILED in item.value for item in at.warning))
        rendered = all_markdown(at)
        self.assertNotIn("raw-secret-input", rendered)
        self.assertNotIn("這段文字不應出現在錯誤提示", rendered)
        self.assertNotIn("證據與來源", rendered)

    def test_accessibility_toggles_large_font_and_dark_mode(self):
        at = self._app()
        at.toggle(key="c_large_font").set_value(True).run()
        at.toggle(key="c_dark_mode").set_value(True).run()
        self.assertFalse(at.exception)
        rendered = all_markdown(at)
        self.assertIn("22px", rendered)
        self.assertIn("#0F1F22", rendered)
        at.button[0].click().run()
        self.assertFalse(at.exception)
        self.assertIn("高度可疑", all_markdown(at))

    def test_voice_failure_preserves_text_and_result(self):
        expected = analyze_text(HIGH_TEXT)
        at = self._app()
        at.button[0].click().run()
        with patch("ui.render.synthesize_cantonese", side_effect=TTSUnavailable("offline")):
            at.button(key="c_play_voice").click().run()
        self.assertTrue(any(VOICE_UNAVAILABLE in item.value for item in at.warning))
        self.assertTrue(any(VOICE_NOTE in item.value for item in at.caption))
        self.assertIn(expected["voice_text"], all_markdown(at))
        self.assertIn("證據與來源", all_markdown(at))


if __name__ == "__main__":
    unittest.main(verbosity=2)
