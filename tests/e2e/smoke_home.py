"""Run against a reviewed checkout of the Streamlit environment page only."""
import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

root = Path(__file__).resolve().parents[2]
if (root / ".env").exists() or (root / ".streamlit/secrets.toml").exists():
    raise SystemExit("Use a clean checkout without local secrets.")
os.environ.update(MODEL_PROVIDER="mock", MODEL_API_KEY="", MODEL_BASE_URL="", MODEL_NAME="")
os.chdir(root)
app = AppTest.from_file(str(root / "app.py")).run(timeout=10)
if app.exception or not app.title or "智赋香江" not in app.title[0].value:
    raise SystemExit("Unexpected app title or startup error.")
if not any("反诈分析功能正在规划中" in item.value for item in app.info):
    raise SystemExit("Environment page changed. Review C's new entry point before testing.")
print("PASS: Streamlit environment page only. No message analysis tested.")
