"""D module: offline acceptance of A output, C consumers and failure handling."""
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Event
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


class SourceChecks(unittest.TestCase):
    def test_shared_modules_compile(self):
        for name in ("privacy.py", "schemas.py"):
            with self.subTest(module=name):
                compile((ROOT / name).read_bytes(), name, "exec")


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Avoid importing a broken checkout before the individual compile checks.
        for name in ("privacy.py", "schemas.py"):
            try:
                compile((ROOT / name).read_bytes(), name, "exec")
            except SyntaxError:
                raise unittest.SkipTest("Blocked by shared module syntax errors")

    def test_mock_cli(self):
        from schemas import AnalysisResult

        if (ROOT / ".env").exists():
            self.fail("Use a clean checkout without a local .env")
        env = dict(os.environ, MODEL_PROVIDER="mock", MODEL_NAME="",
                   MODEL_BASE_URL="", MODEL_API_KEY="")
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", "-B", "-m", "agent.cli", "--sample"],
            cwd=ROOT, env=env, timeout=15, capture_output=True,
        )
        self.assertEqual(proc.returncode, 0)
        result = AnalysisResult.from_dict(json.loads(proc.stdout))
        self.assertTrue(result.is_mock)
        self.assertEqual(result.risk_level, "HIGH")

    def test_cross_module_examples(self):
        from agent.orchestrator import analyze_message
        from agent.provider import ModelConfig
        from ui import formats
        from ui.mock_data import DEMO_SCENARIOS

        for name, expected in (("high", "HIGH"), ("normal", "NO_OBVIOUS_RISK"),
                               ("check", "CHECK"), ("unknown", "UNKNOWN")):
            with self.subTest(example=name):
                example = DEMO_SCENARIOS[name]
                row = analyze_message(example.input_text, config=ModelConfig(), tools={}).to_dict()
                self.assertEqual(set(row), set(example.result))
                self.assertTrue(formats.is_mock_result(row))
                self.assertEqual(formats.normalize_risk_level(row["risk_level"]), expected)
                self.assertEqual(formats.guardian_should_show(row), name == "high")
                self.assertEqual([r["status"] for r in formats.tool_rows(row)], ["not_run"] * 3)

    def test_high_example_when_tools_fail(self):
        from agent.orchestrator import analyze_message
        from agent.provider import ModelConfig
        from ui.mock_data import DEMO_SCENARIOS

        def unavailable(*args, **kwargs):
            raise OSError("simulated offline failure")

        tools = {k: unavailable for k in ("url_check", "search_scam_db", "lookup_official")}
        row = analyze_message(DEMO_SCENARIOS["high"].input_text, tools=tools,
                              config=ModelConfig(provider="mock")).to_dict()
        self.assertIn(row["risk_level"], {"HIGH", "CHECK", "UNKNOWN"})

    def test_timeout_returns_before_worker_finishes(self):
        from agent.orchestrator import _run_tool_safely

        release, finished = Event(), Event()

        def slow_tool():
            release.wait(1)
            finished.set()

        try:
            result, _ = _run_tool_safely("url_check", slow_tool, 0.05)
            self.assertEqual(result.error, "TOOL_TIMEOUT")
            self.assertFalse(finished.is_set(), "Caller waited for the timed-out worker")
        finally:
            release.set()

    def test_redaction_before_tool_and_adapter(self):
        from agent.orchestrator import analyze_message
        from agent.provider import ModelConfig, ProviderResponse

        observed = []

        def checker(text):
            observed.append(text)
            return dict(ok=True, tool="url_check", data={}, sources=[], error=None)

        config = ModelConfig(provider="openai_compatible", api_key="dummy",
                             base_url="https://example.invalid", model_name="dummy")
        with patch("agent.orchestrator.ModelProviderAdapter.chat_json") as chat:
            chat.return_value = ProviderResponse(ok=False, error_code="MODEL_TIMEOUT")
            result = analyze_message(
                "虚构样本 HKID A123456(3)，电话 +852 9123 4567，验证码：482910",
                config=config, tools={"url_check": checker},
            )
            self.assertEqual(chat.call_count, 1)
            self.assertEqual(len(observed), 1)
            observed.extend([json.dumps(chat.call_args.args, ensure_ascii=False), result.to_json()])
        for value in observed:
            self.assertFalse(any(token in value for token in ("A123456", "9123 4567", "482910")),
                             "Synthetic identifier was not masked")
        self.assertEqual(result.risk_level, "UNKNOWN")
        self.assertEqual(result.tool_status.url_check, "success")

    def test_offline_handoff_with_tool_doubles(self):
        from agent.orchestrator import analyze_message
        from agent.provider import ModelConfig, ProviderResponse
        from ui.formats import tool_rows

        calls = []

        def result(name, **data):
            return dict(ok=True, tool=name, data=data, sources=[], error=None)

        def url_check(text):
            calls.append("url_check")
            return result("url_check", domains=["parcel.example"])

        def search_scam_db(text, k):
            calls.append(("search_scam_db", k))
            return result("search_scam_db", matches=[])

        def lookup_official(domain):
            calls.append(("lookup_official", domain))
            raise OSError("simulated directory unavailable")

        def forbidden(*args, **kwargs):
            calls.append("unexpected")

        tools = dict(url_check=url_check, search_scam_db=search_scam_db,
                     lookup_official=lookup_official, extra=forbidden)
        cfg = ModelConfig(provider="openai_compatible", api_key="dummy",
                          base_url="https://example.invalid", model_name="dummy")
        with patch("agent.orchestrator.ModelProviderAdapter.chat_json",
                   return_value=ProviderResponse(ok=False, error_code="MODEL_TIMEOUT")):
            row = analyze_message("虚构派送通知", tools=tools, config=cfg).to_dict()
        self.assertEqual(calls, ["url_check", ("search_scam_db", 3),
                                 ("lookup_official", "parcel.example")])
        self.assertEqual(row["risk_level"], "UNKNOWN")
        self.assertFalse(row["guardian_alert"])
        self.assertEqual({item["key"]: item["status"] for item in tool_rows(row)},
                         {"url_check": "success", "search_scam_db": "success",
                          "lookup_official": "failed"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
