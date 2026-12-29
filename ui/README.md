# C 模組：長者互動與語音（已接入 A）

**範圍：** `app.py`、`ui/`、`voice/`、`tests/test_ui.py`。本輪把 Streamlit 頁面接到 A 的 `agent.analyze_message(text)`，不再用固定結果；`ui/mock_data.py` 只用於預填虛構示例和保存形狀／等級夾具。沒有 Key 時由 A 的 Mock provider 跑通九字段結果；A 的 PR #18 合併後，mock 路徑亦會執行 B 的離線工具。A 的 PR #20 已把 A 的繁體文案與 2000 字上限對齊；C 的 PR #19 已合併到主線。

## 交接狀態（2026-12-29，e91bf5b）

- C 的 PR #19 已合併；本分支在同一個主線基線收口交接內容：重拍截圖、重生成高風險語音樣本、更新本 README，並修正 A 文案對齊後風險卡出現的重複摘要。
- C 已完成：A 的 2000 字上限對齊、A 的繁體文案、C 截圖、C 語音樣本與 C 交接文件。
- 尚待他人：B 的 `tools/url_check.py` 摘要仍有簡體；B/D 需要對齊 5 條 `expected_evidence_types`（見下方回歸結果）；D 需要更新正式測試報告、提案與驗收；正式 Demo 錄影及字幕對時由 C/D 完成。
- 2000 字口徑：A 按原文長度驗，C 先 `strip()` 再驗；接近上限且含首尾空白時提示可能不同，D 已列入文案複核。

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
- `MODEL_PROVIDER=mock`（預設）時 A 返回 `is_mock=true`，結果上方顯示「演示模式，以下為模擬結果」；若日後配置真實 provider 且返回 `is_mock=false`，該橫幅不會出現。mock 路徑會跑 B 的離線工具，頁面會如實顯示 `success`／`failed`／`not_run` 和工具證據。
- 工具以 A 返回的 `tool_status` 顯示：`success` 顯示「已完成」，`failed` 顯示「今次未能完成檢查」，`not_run` 顯示「未執行」。成功但沒有對應證據時顯示「本地資料未有相符記錄 / 本地清單未匹配」，不當成安全。
- 只有 `risk_level=HIGH` 且 `guardian_alert=true` 才顯示模擬守護人卡片；不會發送通知。
- 空白輸入顯示「請先貼上訊息」，超過 2000 字顯示「訊息太長，請分段檢查」。C 與 A 都已設 2000 字上限；C 先去除首尾空白再驗，A 按原文長度驗，靠近上限且含首尾空白時提示可能不同。頁面不含 OCR、真實連結存取或自動攔截。

## 後端接入現況

- `ui/backend.py::analyze_text()` 調用 A 的 `agent.analyze_message(text)` 並取其 `to_dict()`；C 不自行新增風險等級或九字段以外的介面欄位。
- A 的 PR #18 已合併到主線：在 mock／無 Key 下，`analyze_message` 會調用 B 的三個離線工具。高風險示例的 `tool_status` 為三個 `success`，並帶有 `scam_db`、`url_check`、`official_source` 證據和來源鏈接；C 頁面按 A 實際回傳顯示，沒有硬編「已完成」。
- A 的 PR #20 已把 `summary`、`recommendations`、`limitations`、`voice_text` 與系統提示詞對齊為繁體；高風險與正常示例的大字文案和 A 的 `summary` 現時相同。`_risk_card()` 只在 A 的 `summary` 與大字文案不同時才顯示「系統摘要」，避免同一結論出現兩次；相同時只顯示一次，不同時兩者都保留。B 的 `url_check` 摘要仍有簡體（如「共检测到 1 个网址/域名…」），需要 B 修正；C 不自行改 B 的輸出。
- `DEMO_SCENARIOS[...].result` 是空工具集／舊回歸用的形狀與等級夾具，不是目前預設後端的實際輸出；介面不會直接渲染這些固定結果。預設後端的結果由 `analyze_message` 生成，包含真實工具證據。
- 結果版面把 A 的 `summary` 收進大字風險卡；若與大字文案不同，才以「系統摘要」補充，避免同一結論重複出現；以下才展開證據、建議、限制、工具狀態、語音和守護人提示。語音區會顯示「只會讀出上方短提示；播放需要聯網及外部語音服務」。

## 語音

- 結果會顯示 A 返回的 `voice_text`，並提供「播放粵語提示」按鈕。
- 語音由 `voice/tts.py` 使用可選的 `edge-tts` 合成，只讀取短提示，不讀原始訊息；失敗時顯示「暫時未能播放，請看文字提示」。
- 根目錄 `requirements.txt` 由 D 管理，尚未加入 `edge-tts`；如需語音：
  ```powershell
  .\.venv\Scripts\python.exe -m pip install -r voice/requirements.txt
  ```
- 本機已用 `edge-tts` 7.4.2 重生成目前 A 的高風險 `voice_text`：「呢個訊息好可疑，唔好撳連結，唔好過數。」（27,792 bytes）；[voice/sample_high.mp3](../voice/sample_high.mp3) 已對應這句短提示，供離線示範備份。頁面按鈕仍會即時合成。
- 合成設有 30 秒逾時；尚未進行實機錄音與 Demo 剪輯；正式錄影由 C 按 D 的腳本及字幕處理。

## 截圖（e91bf5b + C 摘要去重）

- [ui/screenshots/mock_high.png](screenshots/mock_high.png)：目前高風險示例（三項離線工具均已完成，包含本地案例、網址檢查、官方來源證據、演示模式、粵語短提示和模擬守護人卡片；大字風險卡只顯示一次結論）。
- [ui/screenshots/mock_normal.png](screenshots/mock_normal.png)：目前正常訊息示例（工具成功但未命中時顯示提示，不當成安全；大字風險卡只顯示一次結論）。

截圖於 2026-12-29 在本機 Chrome、無 Key 的 Mock 環境擷取，輸入均為虛構；後端文字由 A 提供，B 的網址摘要仍有簡體。截圖對應 `e91bf5b` 加本分支摘要去重。

## 自測

```powershell
.\.venv\Scripts\python.exe -X utf8 -B tests/test_ui.py -v
.\.venv\Scripts\python.exe -X utf8 -B tests/e2e/smoke_home.py -v
```

本輪復測：C 模組 **14 項**、D 首頁檢查 **5 項**、D 預檢 **8 項**、`check_agent_ui` **7 項**通過（Python 3.13、Streamlit 1.68、無 Key、未使用真實個資）；A 16、B 18 依 D 的 2026-12-29 報告。`tests/e2e/run_regression.py` 仍有 B 樣本 `expected_evidence_types` 5 項差異（T-CHECK-002 缺 `scam_db`；T-NORM-001、002、004、005 缺 `url_check`、`scam_db`），屬 B/D 的測試預期對齊，C 頁面會如實顯示未命中提示。C 未修改 B 的測試資料。

C 自測新增一項檢查：A 的 `summary` 與大字文案相同時，同一段結論在頁面只出現一次；不同時「系統摘要」必須保留。

## 尚未完成／下一步

- 正式 Demo 錄影與剪輯（D 的 2–3 分鐘腳本、31 條字幕需與錄音對時）。
- B 修正 `tools/url_check.py` 摘要簡體。
- B/D 對齊 5 條證據預期並復跑 `run_regression.py` 至 0/19；D 更新 TEST_REPORT／提案／提交清單。
- 2000 字首尾空白口徑由 D 確認。
