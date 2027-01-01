"""One-click offline verification gate & latency benchmark for 智賦香江 · CLYM.

Runs all unit, integration, preflight, 19-case regression, and Apple prototype
tests strictly offline (no API keys, no network calls), and prints reproducible
offline latency statistics for the 19 regression cases.

Usage (from repository root):
    python -X utf8 -B scripts/run_all_checks.py
"""
from __future__ import annotations

import importlib.util
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

HAS_STREAMLIT = importlib.util.find_spec("streamlit") is not None


def _run_step(label: str, cmd: list[str], cwd: Path = ROOT) -> bool:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace")
    elapsed = time.perf_counter() - t0
    ok = proc.returncode == 0
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {label} ({elapsed:.2f}s)")
    if not ok:
        print(proc.stdout)
        print(proc.stderr)
    return ok


def _run_latency_benchmark() -> tuple[int, float, float]:
    from agent.orchestrator import analyze_message
    from agent.provider import ModelConfig
    from ui.mock_data import DEMO_SCENARIOS

    cases = json.loads((ROOT / "tests/test_cases.json").read_text(encoding="utf-8"))["cases"]
    inputs = [c["input_text"] for c in cases] + [d.input_text for d in DEMO_SCENARIOS.values()]
    cfg = ModelConfig(provider="mock")

    # Warm-up 1 call to avoid cold file-cache skew
    analyze_message(inputs[0], config=cfg)
    samples_ms: list[float] = []
    for text in inputs:
        t0 = time.perf_counter()
        res = analyze_message(text, config=cfg)
        res.validate()
        samples_ms.append((time.perf_counter() - t0) * 1000.0)

    mean_ms = statistics.mean(samples_ms)
    sorted_ms = sorted(samples_ms)
    p95_idx = min(len(sorted_ms) - 1, int(round(0.95 * (len(sorted_ms) - 1))))
    p95_ms = sorted_ms[p95_idx]
    return len(inputs), mean_ms, p95_ms


def main() -> int:
    py = sys.executable
    steps: list[tuple[str, list[str], Path]] = [
        ("A 模組單元測試（隱私脫敏 / Schema / 編排 / P0 規則）", [py, "-B", "-m", "unittest", "tests/test_agent.py"], ROOT),
        ("B 模組單元測試（URL / 案例庫 / 官方來源 / 繁體口徑）", [py, "-B", "-m", "unittest", "tests/test_tools.py"], ROOT),
        ("D 檔案預檢與契約測試（test_preflight）", [py, "-X", "utf8", "-B", "tests/e2e/test_preflight.py"], ROOT),
        ("A/B/C 跨模組聯調與故障隔離（check_agent_ui）", [py, "-X", "utf8", "-B", "tests/e2e/check_agent_ui.py"], ROOT),
        ("21 條虛構樣本離線回歸（run_regression）", [py, "-X", "utf8", "-B", "tests/e2e/run_regression.py"], ROOT),
        (
            "Apple 交互原型本地全棧黑盒測試（test_local_stack）",
            [py, "-X", "utf8", "-B", "tests/test_local_stack.py"],
            ROOT / "design" / "apple-prototype",
        ),
    ]

    if HAS_STREAMLIT:
        steps.extend(
            [
                ("C 模組主線 Streamlit 單元與介面測試（test_ui）", [py, "-X", "utf8", "-B", "tests/test_ui.py"], ROOT),
                ("D 主線首頁 E2E 冒煙測試（smoke_home）", [py, "-X", "utf8", "-B", "tests/e2e/smoke_home.py"], ROOT),
                ("D 離線錄屏排練檢查（demo_offline）", [py, "-X", "utf8", "-B", "tests/e2e/demo_offline.py"], ROOT),
            ]
        )
    else:
        print("[INFO] 當前 Python 環境未安裝 streamlit，跳過 3 項 Streamlit AppTest（安裝 requirements.txt 後可自動執行）。")

    all_ok = True
    for label, cmd, cwd in steps:
        if not _run_step(label, cmd, cwd):
            all_ok = False

    n_cases, mean_ms, p95_ms = _run_latency_benchmark()
    print(f"[BENCH] 離線全流水線實測（{n_cases} 條樣本）：平均 {mean_ms:.2f} ms｜P95 {p95_ms:.2f} ms")
    if "--json" in sys.argv[1:]:
        report = {
            "all_passed": all_ok,
            "suites_run": len(steps),
            "streamlit_available": HAS_STREAMLIT,
            "regression_cases": n_cases,
            "offline_latency_mean_ms": round(mean_ms, 2),
            "offline_latency_p95_ms": round(p95_ms, 2),
            "note": "Offline synthetic-sample engineering verification only; does not extrapolate real-world anti-scam accuracy.",
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
    print("RESULT:", "ALL_PASSED" if all_ok else "FAILED")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
