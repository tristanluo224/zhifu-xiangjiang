"""Offline D acceptance. Never print message text or tool payloads."""
from contextlib import ExitStack
from importlib import import_module
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.orchestrator import analyze_message
from agent.provider import ModelConfig
from ui.mock_data import DEMO_SCENARIOS


def main():
    cases = json.loads((ROOT / "tests/test_cases.json").read_text("utf-8"))["cases"]
    if not cases or len({c["test_id"] for c in cases}) != len(cases):
        raise ValueError("Empty suite or duplicate IDs")
    for name, demo in DEMO_SCENARIOS.items():
        cases.append(dict(test_id="UI-" + name, input_text=demo.input_text,
                          expected_risk_level=demo.result["risk_level"]))

    targets = {"url_check": "tools.url_check", "search_scam_db": "tools.scam_db",
               "lookup_official": "tools.official_lookup"}
    failed = 0
    print("ID expected actual URL/DB/official missing-evidence missing-case")
    for case in cases:
        with ExitStack() as stack:
            connect = stack.enter_context(patch("socket.socket.connect", side_effect=AssertionError))
            model = stack.enter_context(patch("agent.orchestrator.ModelProviderAdapter.chat_json",
                                              side_effect=AssertionError))
            spies = {}
            for name, module in targets.items():
                mod = import_module(module)
                spies[name] = stack.enter_context(patch.object(mod, name, wraps=getattr(mod, name)))
            row = analyze_message(case["input_text"], config=ModelConfig(provider="mock")).to_dict()
        if connect.called or model.called or not row["is_mock"]:
            raise RuntimeError(case["test_id"] + " offline isolation failed")
        evidence = row["evidence"]
        missing = set(case.get("expected_evidence_types", [])) - {
            e["source_type"] for e in evidence
        }
        ref = case.get("source_case_id")
        absent = ref and not any(ref in e["label"] for e in evidence)
        states = [row["tool_status"][k] for k in targets]
        for name, spy in spies.items():
            if spy.called != (row["tool_status"][name] != "not_run"):
                raise RuntimeError(case["test_id"] + " status mismatch " + name)
        expected = case["expected_risk_level"]
        print(case["test_id"], expected, row["risk_level"], "/".join(states),
              ",".join(sorted(missing)) or "-", ref if absent else "-")
        if missing or absent or expected != row["risk_level"] or "failed" in states:
            failed += 1
    print(f"{failed}/{len(cases)} rows with differences")
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
