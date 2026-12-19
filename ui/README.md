# C 模組：長者互動與語音（離線 Mock 首輪）

**首輪範圍：** `app.py`、`ui/`、`voice/`、`tests/test_ui.py`。目前只展示固定虛構示例，尚未接入 A 的真實分析、B 的工具結果或 OCR；不需要 API Key。

## 啟動

在倉庫根目錄執行（建議使用虛擬環境）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

- 預設顯示「高風險：假冒香港郵政」固定示例；頁面頂部一直標示**演示模式，以下為模擬結果**。
- 用「示範情境（只供測試）」可切換高風險、需核實、暫未發現明顯風險、無法判斷四種狀態。
- 只有用戶按「開始檢查」且輸入仍是目前示例原文時，才會顯示結果；自行改寫或貼上其他內容會提示尚未接入分析，避免把固定示例說成對用戶訊息的檢測。
- 空輸入顯示「請先貼上訊息」，超過 **2000 字**顯示「訊息太長，請分段檢查」。此上限暫定；A 模組接入時必須用同一上限，否則由 A/C 對齊後同步修改 `ui/texts.py`。
- 本頁不含 OCR、真實連結存取、真實守護人通知或自動攔截。

## 固定示範資料

`ui/mock_data.py` 提供四個示範情境，全部 `is_mock=true`、`tool_status` 全部 `not_run`、`evidence.source_type=mock`；`guardian_alert` 只在 HIGH 為 true。示範結果使用九個介面欄位：

`risk_level`、`summary`、`evidence`、`recommendations`、`voice_text`、`guardian_alert`、`limitations`、`tool_status`、`is_mock`。

風險提示與語音文字採用 `docs/17_COPY_REVIEW.md` 的審校版；工具未調用時顯示「未執行」，不顯示成功。若後續 A 的真實結果標記 `is_mock=false`，應移除頁面頂部演示提示，這一部分需在接入 PR 中共同修改。

## 語音（後續接續）

- 頁面目前顯示 `voice_text` 文字提示，並提供「播放粵語提示」按鈕。
- 語音由 `voice/tts.py` 使用 `edge-tts` 合成（只讀取短提示，不讀原始訊息）；失敗時顯示「暫時未能播放，請看文字提示」。
- 本機已用 `edge-tts` 7.4.2 對高風險短提示完成一次合成（約 16 秒、27,792 bytes）；[voice/sample_high.mp3](../voice/sample_high.mp3) 為該次合成樣本，可供離線示範或備份，內容只含審校版脫敏短提示。
- 根目錄 `requirements.txt` 由 D 管理，尚未加入 `edge-tts`。安裝 `voice/requirements.txt` 後語音方可正常播放；請在接入評審時由 D 決定是否合併此依賴。
- 合成設有 30 秒逾時；尚未進行實機錄音與 Demo 剪輯；演示腳本見 `deliverables/DEMO_SCRIPT.md`。

```powershell
.\.venv\Scripts\python.exe -m pip install -r voice/requirements.txt
```

## 截圖

- [ui/screenshots/mock_high.png](screenshots/mock_high.png)：高風險固定示例（含證據、工具未執行、粵語短提示和模擬守護人卡片）。
- [ui/screenshots/mock_normal.png](screenshots/mock_normal.png)：暫未發現明顯風險固定示例，不顯示守護人卡片。

截圖由離線 Mock 頁面擷取，所有資料均為虛構。

## 自測

```powershell
.\.venv\Scripts\python.exe -B tests/test_ui.py -v
```

測試不需要 Key、模型或網絡：驗證空輸入 / 超長輸入、四個風險狀態、守護人只在高風險出現、Mock 工具狀態不會顯示成功，以及自訂輸入不會被當成分析結果。測試使用 Streamlit `AppTest` 與純函數檢查。本輪實測 10 項全部通過；`tests/e2e/test_preflight.py` 6 項亦通過。`tests/e2e/smoke_home.py` 仍針對舊環境頁，需由 D 更新後才能重跑。

## 交接給 A / D

- A 的 `analyze_message(text)` 接入時，保持九個欄位；C 只消費結果，不自行新增風險等級或欄位。`UNKNOWN` 同樣顯示「暫時無法判斷」。
- `tool_status` 可以是 `success` / `failed` / `not_run`。成功但沒有對應證據時，介面顯示「本地資料未有相符記錄」或「本地清單未匹配」，不能當成安全。
- 本模組的檔案邊界為 `app.py`、`ui/`、`voice/`、`tests/test_ui.py`；D 的 `tests/e2e/smoke_home.py` 仍在檢查舊環境頁，C 更換入口後需由 D 更新。
- 截圖與 Demo 必須只用虛構資料；目前未提交任何真實個資、報名郵件或證件。
