# C 模組：長者互動與語音（已接入 A）

**範圍：** `app.py`、`ui/`、`voice/`、`tests/test_ui.py`。本輪把 Streamlit 頁面接到 A 的 `agent.analyze_message(text)`，不再用固定結果；`ui/mock_data.py` 只用於預填虛構示例和保存形狀／等級夾具。沒有 Key 時由 A 的 Mock provider 跑通九字段結果；A 的 PR #18 合併後，mock 路徑亦會執行 B 的離線工具。

## 啟動

在倉庫根目錄執行（建議使用虛擬環境）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

- 預設填入郵政示例；示例選單收在表單下方的「想試用虛構示例？」，也可直接貼上自己的文字後按「開始檢查」。
- `ui/backend.py` 只在按鈕後才 `from agent import analyze_message`；A 出錯時顯示「今次未能完成檢查」，不打印異常內容或原文。
- 每次按檢查都把目前輸入送到 A。修改輸入後舊結果會隱藏，避免把上一條訊息的結論留給新內容。
- `MODEL_PROVIDER=mock`（預設）時 A 返回 `is_mock=true`，結果上方顯示「演示模式，以下為模擬結果」；若日後配置真實 provider 且返回 `is_mock=false`，該橫幅不會出現。mock 路徑現在會跑 B 的離線工具，頁面會如實顯示 `success`／`failed`／`not_run` 和工具證據。
- 工具以 A 返回的 `tool_status` 顯示：`success` 顯示「已完成」，`failed` 顯示「今次未能完成檢查」，`not_run` 顯示「未執行」。成功但沒有對應證據時顯示「本地資料未有相符記錄 / 本地清單未匹配」，不當成安全。
- 只有 `risk_level=HIGH` 且 `guardian_alert=true` 才顯示模擬守護人卡片；不會發送通知。
- 空輸入顯示「請先貼上訊息」，超過 **2000 字**顯示「訊息太長，請分段檢查」。A 的 `analyze_message` 目前沒有相同上限；這是 A/C 待對齊的差異。頁面不含 OCR、真實連結存取或自動攔截。

## 後端接入現況

- `ui/backend.py::analyze_text()` 調用 A 的 `agent.analyze_message(text)` 並取其 `to_dict()`；C 不自行新增風險等級或九字段以外的介面欄位。
- A 的 PR #18 已合併到主線：在 mock／無 Key 下，`analyze_message` 會調用 B 的三個離線工具。高風險示例的 `tool_status` 為三個 `success`，並帶有 `scam_db`、`url_check`、`official_source` 證據和來源鏈接；C 頁面按 A 實際回傳顯示，沒有硬編「已完成」。
- A 返回的 `summary`、`recommendations`、`limitations` 等文字仍有簡體；D 的 `docs/17_COPY_REVIEW.md` 繁體文案對齊仍待 A/D 處理。B 的案例證據和部分建議已是繁體，C 的大字標題使用 D 的審校版繁體文案。
- `DEMO_SCENARIOS[...].result` 是空工具集／舊回歸用的形狀與等級夾具，不是目前預設後端的實際輸出；介面不會直接渲染這些固定結果。預設後端的結果由 `analyze_message` 生成，包含真實工具證據。
- 結果版面把 A 的 `summary` 收進大字風險卡，避免同一結論重複出現；以下才展開證據、建議、限制、工具狀態、語音和守護人提示。語音區會顯示「只會讀出上方短提示；播放需要聯網及外部語音服務」。

## 語音

- 結果會顯示 A 返回的 `voice_text`，並提供「播放粵語提示」按鈕。
- 語音由 `voice/tts.py` 使用可選的 `edge-tts` 合成，只讀取短提示，不讀原始訊息；失敗時顯示「暫時未能播放，請看文字提示」。
- 根目錄 `requirements.txt` 由 D 管理，尚未加入 `edge-tts`；如需語音：
  ```powershell
  .\.venv\Scripts\python.exe -m pip install -r voice/requirements.txt
  ```
- 本機已用 `edge-tts` 7.4.2 合成目前 A 的高風險 `voice_text`（約 3.7 秒，45,792 bytes）；[voice/sample_high.mp3](../voice/sample_high.mp3) 對應這句短提示，供離線示範備份；頁面按鈕仍會即時合成。
- 合成設有 30 秒逾時；尚未進行實機錄音與 Demo 剪輯。

## 截圖

- [ui/screenshots/mock_high.png](screenshots/mock_high.png)：接入 A、PR #18 後的高風險示例（三項離線工具均已完成，包含本地案例、網址檢查、官方來源證據、演示模式、粵語短提示和模擬守護人卡片）。
- [ui/screenshots/mock_normal.png](screenshots/mock_normal.png)：接入 A、PR #18 後的正常訊息示例（工具成功但未命中時顯示提示，不當成安全）。

截圖由離線 Mock 環境擷取，輸入均為虛構；後端文字仍由 A 提供。

## 自測

```powershell
.\.venv\Scripts\python.exe -X utf8 -B tests/test_ui.py -v
.\.venv\Scripts\python.exe -X utf8 -B tests/e2e/smoke_home.py -v
```

本輪實測：C 模組 **14 項**、D 首頁檢查 **5 項**、D 預檢 **6 項**、A 單元 **14 項**、B 單元 **18 項**全部通過（Python 3.13、Streamlit 1.68、無 Key、未使用真實個資）。`tests/e2e/smoke_home.py` 已由固定示例檢查改為經 A 的 backend 檢查；D 的四示例行為仍覆蓋，並新增任意輸入、結果清除、空／超長、語音失敗回退及高風險真實離線工具證據／成功狀態檢查。
另在 D 的驗收分支（PR #15）用 `check_agent_ui.py` 復測，7 項通過；`run_regression.py` 仍有 B 樣本 `expected_evidence_types` 5 項差異，屬 B/D 的測試預期對齊，C 頁面會如實顯示未命中提示。
