"""D rehearsal: check the actual Streamlit submission path with synthetic inputs."""
import os
from pathlib import Path
import socket
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


class Demo(unittest.TestCase):
    def test_offline_page(self):
        self.assertFalse((ROOT / ".env").exists(), "Use a clean checkout without .env")
        with patch.dict(os.environ, MODEL_PROVIDER="mock", MODEL_NAME="",
                        MODEL_API_KEY="", MODEL_BASE_URL=""):
            import agent
            from streamlit.testing.v1 import AppTest

            # Windows asyncio uses a local socket pair for the event loop.
            connect = socket.socket.connect
            external = []

            def local_only(sock, address):
                if address[0] in ("127.0.0.1", "::1"):
                    return connect(sock, address)
                external.append(True)
                raise RuntimeError("External connection blocked")

            with patch.object(agent, "analyze_message", wraps=agent.analyze_message) as calls, \
                    patch("socket.socket.connect", local_only), \
                    patch("agent.orchestrator.ModelProviderAdapter.chat_json",
                          side_effect=RuntimeError) as model:
                page = AppTest.from_file(str(ROOT / "app.py")).run(timeout=10)
                cases = [
                    (None, "HIGH", "success"),
                    ("【虛構】中心聽日改到下午三點開會。", "NO_OBVIOUS_RISK", "not_run"),
                    ("【虛構】請立即按 https://hkpost-fee-demo.invalid/pay 補繳郵費，輸入信用卡及驗證碼。",
                     "HIGH", "success"),
                ]
                for i, (message, level, official) in enumerate(cases, 1):
                    if message:
                        page.text_area[0].input(message).run()
                        self.assertIsNone(page.session_state["c_last_result"])
                    next(b for b in page.button if b.label == "開始檢查").click().run()
                    self.assertFalse(page.exception)
                    self.assertEqual(calls.call_count, i)
                    row = page.session_state["c_last_result"]
                    self.assertTrue(row["is_mock"])
                    self.assertEqual(row["risk_level"], level)
                    self.assertEqual(row["tool_status"], dict(url_check="success",
                                     search_scam_db="success", lookup_official=official))
                    if i == 1:
                        self.assertTrue(any("HK-SCAM-0002" in item.value for item in page.markdown))
                    print(i, level, "official:", official)
                self.assertFalse(external or model.called)


if __name__ == "__main__":
    unittest.main()
