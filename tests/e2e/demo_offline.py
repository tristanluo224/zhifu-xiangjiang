"""Rehearse the pinned, synthetic UI example against the PR #18 backend."""
import io
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

REV = "040d843cf314f1c4755b64dcc7dd7140edc3bc7b"
ROOT = Path(__file__).resolve().parents[2]


def main():
    snapshot = subprocess.check_output(
        ["git", "archive", "--format=zip", REV, "agent", "privacy.py", "schemas.py",
         "ui", "tools", "data"], cwd=ROOT, timeout=15)
    with TemporaryDirectory() as tmp, ZipFile(io.BytesIO(snapshot)) as archive:
        archive.extractall(tmp)
        sys.path.insert(0, tmp)
        try:
            from agent.orchestrator import analyze_message
            from agent.provider import ModelConfig
            from ui.mock_data import DEMO_SCENARIOS

            with patch("socket.socket.connect", side_effect=RuntimeError) as network, \
                    patch("agent.orchestrator.ModelProviderAdapter.chat_json",
                          side_effect=RuntimeError) as model:
                row = analyze_message(DEMO_SCENARIOS["high"].input_text,
                                      config=ModelConfig(provider="mock")).to_dict()
            if network.called or model.called or not row["is_mock"]:
                return 1
            print("獨立後端測試    Mock    " + REV[:7])
            for key, label in [("url_check", "網址檢查"), ("search_scam_db", "案例檢索"),
                               ("lookup_official", "官方清單")]:
                print(label, row["tool_status"][key])
            cases = sorted({ref for item in row["evidence"]
                            for ref in re.findall(r"HK-SCAM-\d+", item["label"])})
            print("案例編號", " ".join(cases) or "未找到")
            print("風險等級", row["risk_level"])
            return int(row["risk_level"] != "HIGH" or "HK-SCAM-0002" not in cases
                       or any(v != "success" for v in row["tool_status"].values()))
        finally:
            sys.path.remove(tmp)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit("未能載入離線示例。請檢查本機提交、工具及依賴。")
