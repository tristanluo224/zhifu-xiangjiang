"""
智赋香江｜A 模块单元测试（对应 docs/10_TEST_PLAN.md）

运行方式（任选其一，无需额外安装第三方测试框架）：
  python3 -m unittest discover -s tests -p "test_*.py" -v
  pytest -q tests/test_agent.py
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from agent.orchestrator import analyze_message
from agent.provider import ModelConfig, ProviderResponse
from privacy import (
    is_valid_hkid_checksum,
    is_valid_luhn,
    redact_sensitive_text,
)

try:
    from schemas import (
        AnalysisResult,
        RiskLevel,
        ToolResult,
        build_mock_sample,
    )
except ImportError:
    from Schemas import (
        AnalysisResult,
        RiskLevel,
        ToolResult,
        build_mock_sample,
    )

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TestPrivacyRedaction(unittest.TestCase):
    """脱敏单测：HKID/证件/银行卡/OTP/FPS/电话/邮箱、算法防误伤、公开热线白名单及熔断。"""

    def test_redacts_core_and_extended_fields_without_breaking_url(self) -> None:
        raw = (
            "虚构测试：HKID A123456(3) 和 K654321（0），回乡证 H12345678，护照 EA1234567，"
            "卡号 4111-1111-1111-1111，验证码：482910，FPS ID 16892345，"
            "电话 +852 9123 4567、6123-4567、+86 138-1234-5678，邮箱 fake@example.invalid，"
            "网址 https://hkpost-demo.invalid/pay"
        )
        res = redact_sensitive_text(raw)
        self.assertTrue(res.ok)
        self.assertEqual(
            res.matched_types,
            ["hkid", "travel_doc", "bank_card", "otp", "fps_id", "phone", "email"],
        )
        for leaked in (
            "A123456(3)",
            "K654321（0）",
            "H12345678",
            "EA1234567",
            "4111-1111-1111-1111",
            "482910",
            "16892345",
            "9123 4567",
            "6123-4567",
            "138-1234-5678",
            "fake@example.invalid",
        ):
            self.assertNotIn(leaked, res.redacted_text)
        # 确认上下文关键词与 URL 被保留
        self.assertIn("验证码：[OTP]", res.redacted_text)
        self.assertIn("FPS ID [FPS_ID]", res.redacted_text)
        self.assertIn("https://hkpost-demo.invalid/pay", res.redacted_text)

    def test_checksum_guards_reduce_false_positives(self) -> None:
        # 1. 无括号 HKID 校验位正确 -> 脱敏；错误（如物流单号 SF1234567）-> 保留
        self.assertTrue(is_valid_hkid_checksum("A1234563"))
        self.assertFalse(is_valid_hkid_checksum("SF1234567"))

        # 2. Luhn 合法卡号 -> 脱敏；非 Luhn 的 16 位订单号 -> 保留
        self.assertTrue(is_valid_luhn("4111111111111111"))
        self.assertFalse(is_valid_luhn("2026122200012345"))

        raw = "虚构包裹运单 SF1234567，订单号 2026122200012345，无括号证件 A1234563"
        res = redact_sensitive_text(raw)
        self.assertTrue(res.ok)
        self.assertIn("SF1234567", res.redacted_text)
        self.assertIn("2026122200012345", res.redacted_text)
        self.assertNotIn("A1234563", res.redacted_text)
        self.assertEqual(res.matched_types, ["hkid"])

    def test_public_hotline_whitelist_preserves_official_numbers(self) -> None:
        raw = (
            "可致电香港邮政 2921 2222、入境处 +852 2824-6111 或防骗易 18222 核实，"
            "切勿回拨陌生号码 +852 9123 4567。"
        )
        res = redact_sensitive_text(raw)
        self.assertTrue(res.ok)
        self.assertIn("2921 2222", res.redacted_text)
        self.assertIn("+852 2824-6111", res.redacted_text)
        self.assertIn("18222", res.redacted_text)
        self.assertNotIn("9123 4567", res.redacted_text)
        self.assertEqual(res.matched_types, ["phone"])

    def test_whatsapp_transfer_code_redaction_and_new_hotlines(self) -> None:
        raw = (
            "【虛構】請把 WhatsApp 轉移碼 654-321 發給我；"
            "官方查詢請撥證監會 2231 1222 或稅務局 187 8088。"
        )
        res = redact_sensitive_text(raw)
        self.assertTrue(res.ok)
        self.assertNotIn("654-321", res.redacted_text)
        self.assertIn("轉移碼 [OTP]", res.redacted_text)
        self.assertIn("2231 1222", res.redacted_text)
        self.assertIn("187 8088", res.redacted_text)
        self.assertEqual(res.matched_types, ["otp"])

    def test_invalid_input_fails_closed(self) -> None:
        res = redact_sensitive_text(None)  # type: ignore[arg-type]
        self.assertFalse(res.ok)
        self.assertEqual(res.redacted_text, "")
        self.assertEqual(res.error_code, "INVALID_INPUT_TYPE")


class TestSchemasValidation(unittest.TestCase):
    """Schema 契约单测：9 字段一致性、禁止绝对安全措辞、守护人触发边界。"""

    def test_mock_sample_has_exact_9_fields(self) -> None:
        data = build_mock_sample().to_dict()
        self.assertEqual(
            set(data.keys()),
            {
                "risk_level",
                "summary",
                "evidence",
                "recommendations",
                "voice_text",
                "guardian_alert",
                "limitations",
                "tool_status",
                "is_mock",
            },
        )

    def test_rejects_extra_fields(self) -> None:
        data = build_mock_sample().to_dict()
        data["extra_field"] = "not_allowed"
        with self.assertRaises(ValueError):
            AnalysisResult.from_dict(data)

    def test_rejects_forbidden_absolute_safety_phrase(self) -> None:
        data = build_mock_sample().to_dict()
        data["risk_level"] = RiskLevel.NO_OBVIOUS_RISK.value
        data["guardian_alert"] = False
        data["summary"] = "这条消息百分百安全，请放心点击。"
        with self.assertRaises(ValueError):
            AnalysisResult.from_dict(data)

    def test_rejects_guardian_alert_for_non_high_risk(self) -> None:
        data = build_mock_sample().to_dict()
        data["risk_level"] = RiskLevel.CHECK.value
        data["guardian_alert"] = True
        with self.assertRaises(ValueError):
            AnalysisResult.from_dict(data)


class TestMockAndOrchestrator(unittest.TestCase):
    """编排与降级单测：Mock 三档 + UNKNOWN、工具失败/超时、API 不可用降级。"""

    def test_mock_covers_all_four_risk_levels(self) -> None:
        high = analyze_message("【虚构】包裹未缴费请点击链接并输入验证码", config=ModelConfig(provider="mock"))
        check = analyze_message("【虚构】请尽快查看 https://unknown-demo.invalid 核实", config=ModelConfig(provider="mock"))
        normal = analyze_message("【虚构】妈妈，今晚七点半回家一起吃饭。", config=ModelConfig(provider="mock"))
        unknown = analyze_message("嗯", config=ModelConfig(provider="mock"))

        self.assertEqual(high.risk_level, RiskLevel.HIGH.value)
        self.assertTrue(high.guardian_alert)
        self.assertTrue(high.is_mock)

        self.assertEqual(check.risk_level, RiskLevel.CHECK.value)
        self.assertFalse(check.guardian_alert)

        self.assertEqual(normal.risk_level, RiskLevel.NO_OBVIOUS_RISK.value)
        self.assertFalse(normal.guardian_alert)

        self.assertEqual(unknown.risk_level, RiskLevel.UNKNOWN.value)
        self.assertFalse(unknown.guardian_alert)

    def test_mock_insufficient_info_returns_unknown_instead_of_no_obvious_risk(self) -> None:
        insufficient_samples = (
            "你好，在吗？",
            "刚才那个事你帮我看看",
            "【虚构】信息不足，只有半句，看不清发件人",
            "+852 9123 4567",
            "请看这个...",
        )
        for sample in insufficient_samples:
            res = analyze_message(sample, config=ModelConfig(provider="mock"))
            self.assertEqual(
                res.risk_level,
                RiskLevel.UNKNOWN.value,
                msg=f"信息不足样例应返回 UNKNOWN，但实际返回 {res.risk_level}: {sample}",
            )
            self.assertFalse(res.guardian_alert)
            self.assertTrue(res.is_mock)

    def test_real_mode_records_tool_failure_and_does_not_block_on_timeout(self) -> None:
        def ok_url_check(_text: str) -> ToolResult:
            return ToolResult(
                ok=True,
                tool="url_check",
                data={"domains": ["hkpost-demo.invalid"]},
                sources=[],
                error=None,
            )

        def failing_scam_db(_text: str, k: int = 3) -> ToolResult:
            raise RuntimeError("disk corrupted")

        def slow_lookup(_domain: str) -> ToolResult:
            time.sleep(0.5)
            return ToolResult(ok=True, tool="lookup_official", data={"matches": []}, sources=[], error=None)

        fake_cfg = ModelConfig(
            provider="openai_compatible",
            api_key="dummy-key",
            base_url="https://api.example.invalid/v1",
            model_name="demo-model",
        )
        t0 = time.monotonic()
        with patch("agent.orchestrator.ModelProviderAdapter.chat_json") as mock_chat:
            mock_chat.return_value = ProviderResponse(ok=False, error_code="MODEL_TIMEOUT")
            res = analyze_message(
                "【虚构】请访问 https://hkpost-demo.invalid/pay",
                config=fake_cfg,
                tools={
                    "url_check": ok_url_check,
                    "search_scam_db": failing_scam_db,
                    "lookup_official": slow_lookup,
                    "evil_shell_tool": lambda *_a: "should_never_run",
                },
                tool_timeout_seconds=0.05,
            )
        elapsed = time.monotonic() - t0

        self.assertLess(elapsed, 0.25, msg=f"超时工具不应阻塞调用方，实际耗时 {elapsed:.3f}s")
        self.assertEqual(res.risk_level, RiskLevel.UNKNOWN.value)
        self.assertFalse(res.is_mock)
        self.assertEqual(res.tool_status.url_check, "success")
        self.assertEqual(res.tool_status.search_scam_db, "failed")
        self.assertEqual(res.tool_status.lookup_official, "failed")

    def test_cli_outputs_valid_json_without_api_key(self) -> None:
        proc = subprocess.run(
            [sys.executable, "-m", "agent.cli", "--sample"],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        payload = json.loads(proc.stdout)
        validated = AnalysisResult.from_dict(payload)
        self.assertTrue(validated.is_mock)
        self.assertEqual(validated.risk_level, RiskLevel.HIGH.value)
        # 确认原始敏感字段未泄露在 JSON 输出中
        self.assertNotIn("A123456(7)", proc.stdout)
        self.assertNotIn("9123 4567", proc.stdout)
        # 若 B 模块已存在，确认无密钥模式下实际执行了真实离线工具
        if (PROJECT_ROOT / "tools" / "url_check.py").is_file():
            self.assertEqual(validated.tool_status.url_check, "success")
            self.assertEqual(validated.tool_status.search_scam_db, "success")
            self.assertEqual(validated.tool_status.lookup_official, "success")

    def test_mock_mode_runs_real_b_tools_on_all_regression_cases(self) -> None:
        cases_path = PROJECT_ROOT / "tests" / "test_cases.json"
        if not cases_path.is_file() or not (PROJECT_ROOT / "tools" / "url_check.py").is_file():
            self.skipTest("模块 B 工具或回归测试集尚未就绪")

        payload = json.loads(cases_path.read_text(encoding="utf-8"))
        for case in payload["cases"]:
            res = analyze_message(case["input_text"], config=ModelConfig(provider="mock"))
            self.assertTrue(res.is_mock)
            self.assertEqual(res.tool_status.url_check, "success", msg=case["test_id"])
            self.assertEqual(res.tool_status.search_scam_db, "success", msg=case["test_id"])
            self.assertEqual(
                res.risk_level,
                case["expected_risk_level"],
                msg=f"{case['test_id']} 预期 {case['expected_risk_level']}，实际 {res.risk_level}",
            )


    def test_mock_mode_handles_empty_or_failing_tools_without_false_negative(self) -> None:
        high_sample = (
            "【香港郵政】你的包裹因地址錯誤未能派送，"
            "請於24小時內點擊 hkpost-delivery.example 更新資料，否則退回。"
        )
        normal_sample = "【示例長者中心】各位會員，明天上午十時有健康講座，請帶會員證出席。"

        # 1. 空工具集下，高风险样例仍能被本地规则识别为 HIGH
        res_empty = analyze_message(high_sample, config=ModelConfig(provider="mock"), tools={})
        self.assertEqual(res_empty.risk_level, RiskLevel.HIGH.value)
        self.assertTrue(res_empty.guardian_alert)
        self.assertEqual(res_empty.tool_status.url_check, "not_run")
        self.assertEqual(res_empty.tool_status.search_scam_db, "not_run")
        self.assertEqual(res_empty.tool_status.lookup_official, "not_run")

        # 2. 所有工具抛 OSError 时，高风险样例仍识别为 HIGH，且普通消息也不会给出 NO_OBVIOUS_RISK
        def boom(*_args, **_kwargs):
            raise OSError("simulated io error")

        failing_tools = {
            "url_check": boom,
            "search_scam_db": boom,
            "lookup_official": boom,
        }
        res_high_fail = analyze_message(high_sample, config=ModelConfig(provider="mock"), tools=failing_tools)
        self.assertEqual(res_high_fail.risk_level, RiskLevel.HIGH.value)
        self.assertTrue(res_high_fail.guardian_alert)
        self.assertEqual(res_high_fail.tool_status.url_check, "failed")
        self.assertEqual(res_high_fail.tool_status.search_scam_db, "failed")
        self.assertEqual(res_high_fail.tool_status.lookup_official, "not_run")

        res_norm_fail = analyze_message(normal_sample, config=ModelConfig(provider="mock"), tools=failing_tools)
        self.assertEqual(res_norm_fail.risk_level, RiskLevel.CHECK.value)
        self.assertFalse(res_norm_fail.guardian_alert)
        self.assertEqual(res_norm_fail.tool_status.url_check, "failed")
        self.assertEqual(res_norm_fail.tool_status.search_scam_db, "failed")

    def test_input_length_limit_matches_ui_2000_chars(self) -> None:
        from agent.orchestrator import MAX_INPUT_CHARS

        self.assertEqual(MAX_INPUT_CHARS, 2000)

        # 2000 字剛好允許分析
        ok_text = ("這是一則正常長者中心活動通知，明天上午十時舉行健康講座。" + "請帶水杯。" * 400)[:2000]
        self.assertEqual(len(ok_text), 2000)
        res_ok = analyze_message(ok_text, config=ModelConfig(provider="mock"))
        self.assertNotEqual(res_ok.risk_level, RiskLevel.UNKNOWN.value)

        # 2001 字必須攔截並返回 UNKNOWN（工具不執行）
        too_long = "測" * 2001
        res_long = analyze_message(too_long, config=ModelConfig(provider="mock"))
        self.assertEqual(res_long.risk_level, RiskLevel.UNKNOWN.value)
        self.assertFalse(res_long.guardian_alert)
        self.assertIn("訊息太長，請分段檢查", res_long.summary)
        self.assertTrue(any("2000" in lim for lim in res_long.limitations))
        self.assertEqual(res_long.tool_status.url_check, "not_run")
        self.assertEqual(res_long.tool_status.search_scam_db, "not_run")
        self.assertEqual(res_long.tool_status.lookup_official, "not_run")

    def test_traditional_chinese_copy_aligned_with_docs_17(self) -> None:
        from ui.texts import RISK_COPY

        samples = {
            "HIGH": "【香港郵政】你的包裹因地址錯誤未能派送，請於24小時內點擊 hkpost-delivery.example 更新資料，否則退回。",
            "CHECK": "【通知】你嘅帳戶有異常，請盡快回覆處理。",
            "NO_OBVIOUS_RISK": "【示例長者中心】各位會員，明天上午十時有健康講座，請帶會員證出席。",
            "UNKNOWN": "【通知】詳情請聯絡我們。",
        }
        for expected_level, text in samples.items():
            res = analyze_message(text, config=ModelConfig(provider="mock"))
            self.assertEqual(res.risk_level, expected_level)
            self.assertEqual(res.summary, RISK_COPY[expected_level])

    def test_p0_cantonese_urgent_transfer_impersonation_caught_at_root(self) -> None:
        scam_samples = (
            "【虛構】媽，我換咗電話，急住用錢，請立即轉帳畀我，唔好打嚟。",
            "【虛構】我換咗電話，好急，快啲轉帳，唔好打電話。",
        )
        for sample in scam_samples:
            res = analyze_message(sample, config=ModelConfig(provider="mock"))
            self.assertEqual(res.risk_level, RiskLevel.HIGH.value, msg=sample)
            self.assertTrue(res.guardian_alert)
            # 即使工具全部不可用，A 規則層仍能攔截
            res_no_tools = analyze_message(sample, config=ModelConfig(provider="mock"), tools={})
            self.assertEqual(res_no_tools.risk_level, RiskLevel.HIGH.value, msg=sample)

        # 正常/防騙提醒語境不得誤報
        safe_samples = (
            "我聽日轉帳畀你，唔急，到時再傾。",
            "長者中心提醒：換領會員證，切勿轉帳給陌生人。",
        )
        for safe in safe_samples:
            res = analyze_message(safe, config=ModelConfig(provider="mock"))
            self.assertEqual(res.risk_level, RiskLevel.NO_OBVIOUS_RISK.value, msg=safe)
            self.assertFalse(res.guardian_alert)

    def test_white_domain_cover_bypass_prioritizes_suspicious_domain(self) -> None:
        # 騙徒先放官網連結掩護，再藏釣魚域名 -> lookup_official 必須優先核查可疑域名而非停在官網
        msg = (
            "【虛構】參考官網 https://www.hongkongpost.hk ，"
            "請立即按 https://hkpost-fee-demo.invalid/pay 補繳郵費。"
        )
        res = analyze_message(msg, config=ModelConfig(provider="mock"))
        self.assertEqual(res.risk_level, RiskLevel.HIGH.value)
        off_items = [e for e in res.evidence if e.source_type == "official_source"]
        self.assertTrue(off_items)
        self.assertIn("hkpost-fee-demo.invalid", off_items[0].label)

    def test_redaction_counts_and_traditional_chinese_receipt(self) -> None:
        msg = "【虛構】HKID A123456(3)，陌生電話 +852 9123 4567，驗證碼：482910，防騙易 18222。"
        red = redact_sensitive_text(msg)
        self.assertTrue(red.ok)
        self.assertEqual(red.redaction_counts, {"hkid": 1, "otp": 1, "phone": 1})
        res = analyze_message(msg, config=ModelConfig(provider="mock"))
        joined_limits = " ".join(res.limitations)
        self.assertIn("1 個身份證號碼", joined_limits)
        self.assertIn("1 個一次性驗證碼", joined_limits)
        self.assertIn("1 個電話號碼", joined_limits)
        self.assertNotIn("otp, phone", joined_limits)


if __name__ == "__main__":
    unittest.main()
