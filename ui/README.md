# C 模組：長者互動與語音（已接入 A）

**範圍：** `app.py`、`ui/`、`voice/`、`tests/test_ui.py`。本輪把 Streamlit 頁面接到 A 的 `agent.analyze_message(text)`，不再用固定結果；`ui/mock_data.py` 只用於預填虛構示例和保存測試期望。沒有 Key 時由 A 的 Mock provider 跑通九字段結果。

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
- `MODEL_PROVIDER=mock`（預設）時 A 返回 `is_mock=true`，結果上方顯示「演示模式，以下為模擬結果」；若日後配置真實 provider 且返回 `is_mock=false`，該橫幅不會出現。
- 工具以 A 返回的 `tool_status` 顯示：`success` 顯示「已完成」，`failed` 顯示「今次未能完成檢查」，`not_run` 顯示「未執行」。成功但沒有對應證據時顯示「本地資料未有相符記錄 / 本地清單未匹配」，不當成安全。
- 只有 `risk_level=HIGH` 且 `guardian_alert=true` 才顯示模擬守護人卡片；不會發送通知。
- 空輸入顯示「請先貼上訊息」，超過 **2000 字**顯示「訊息太長，請分段檢查」。A 的 `analyze_message` 目前沒有相同上限；這是 A/C 待對齊的差異。頁面不含 OCR、真實連結存取或自動攔截。

## 後端接入現況

- `ui/backend.py::analyze_text()` 調用 A 的 `agent.analyze_message(text)` 並取其 `to_dict()`；C 不自行新增風險等級或九字段以外的介面欄位。
- 主線的 mock 分支目前只做 A 的本地規則分析，`tool_status` 全部為 `not_run`；B 的離線工具可在 A 的非 mock／PR #18 路徑中調用。C 已按頁面顯示 A 實際回傳的 `tool_status` 和證據，PR #18 修正並合併後不需再改 UI。
- A 返回的 `summary` 與證據文字目前部分是簡體；D 的 `docs/17_COPY_REVIEW.md` 繁體文案對齊仍待 A/D 處理。C 的大字標題已使用 D 的審校版繁體文案。
- 固定樣本的期望結果仍保存在 `DEMO_SCENARIOS[...].result`，供 D 的跨模組檢查／回歸測試和本模組測試使用；介面不會直接渲染這些固定結果。
- 結果版面把 A 的 `summary` 收進大字風險卡，避免同一結論重複出現；以下才展開證據、建議、限制、工具狀態、語音和守護人提示。

## 語音

- 結果會顯示 A 返回的 `voice_text`，並提供「播放粵語提示」按鈕。
- 語音由 `voice/tts.py` 使用可選的 `edge-tts` 合成，只讀取短提示，不讀原始訊息；失敗時顯示「暫時未能播放，請看文字提示」。
- 根目錄 `requirements.txt` 由 D 管理，尚未加入 `edge-tts`；如需語音：
  ```powershell
  .\.venv\Scripts\python.exe -m pip install -r voice/requirements.txt
  ```
- 本機曾用 `edge-tts` 7.4.2 合成首輪高風險短提示（約 16 秒，27,792 bytes）；[voice/sample_high.mp3](../voice/sample_high.mp3) 是該次備份樣本，不是目前頁面結果的即時輸出。
- 合成設有 30 秒逾時；尚未進行實機錄音與 Demo 剪輯。

## 截圖

- [ui/screenshots/mock_high.png](screenshots/mock_high.png)：接入 A 後的高風險示例（含演示模式、證據、工具狀態、粵語短提示和模擬守護人卡片）。
- [ui/screenshots/mock_normal.png](screenshots/mock_normal.png)：接入 A 後的正常訊息示例。

截圖由離線 Mock 環境擷取，輸入均為虛構。

## 自測

```powershell
.\.venv\Scripts\python.exe -X utf8 -B tests/test_ui.py -v
.\.venv\Scripts\python.exe -X utf8 -B tests/e2e/smoke_home.py -v
```

本輪實測：C 模組 **14 項**、D 首頁檢查 **4 項**、D 預檢 **6 項**、A 單元 **12 項**、B 單元 **18 項**全部通過（Python 3.13、Streamlit 1.68、無 Key、未使用真實個資）。`tests/e2e/smoke_home.py` 已由固定示例檢查改為經 A 的 backend 檢查；D 的四示例行為仍覆蓋，並新增任意輸入、結果清除、空／超長和語音失敗回退。
