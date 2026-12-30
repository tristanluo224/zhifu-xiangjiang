# C 模組：長者互動與語音（已接入 A）

**負責人：毛楚涵（C，GitHub：MaoChuhanJerry）**

**範圍：** `app.py`、`ui/`、`voice/`、`tests/test_ui.py`。本輪把 Streamlit 頁面接到 A 的 `agent.analyze_message(text)`，不再用固定結果；`ui/mock_data.py` 只用於預填虛構示例和保存形狀／等級夾具。沒有 Key 時由 A 的 Mock provider 跑通九字段結果；A 的 PR #18 合併後，mock 路徑亦會執行 B 的離線工具。A 的 PR #20 已把 A 的繁體文案與 2000 字上限對齊；C 的 PR #19 已合併到主線。

## 交接狀態（2026-12-29，round 2，e91bf5b）

- C 的 PR #19 已合併；本分支收口交接內容，並在本輪（round 2）加入：**轉帳 caution 安全網**與**家人守護卡（可下載）**，重拍截圖、更新測試與本 README。
- C 已完成：A 的 2000 字上限對齊、A 的繁體文案、C 截圖、C 語音樣本、C 交接文件；round 2 的 caution 安全網、家人守護卡與 18 項 C 測試；caution 語音與畫面一致（2026-12-30，C 仍 18/18）；C 一頁 PPT 素材（`deliverables/C_模块一页素材_毛楚涵.pptx/.pdf`，2026-12-30 更新至 PR #21 `4823cf3` 並補 caution 語音）；全倉庫姓名已統一更正為「毛楚涵」；Apple 式靜態原型已作為設計檔案上傳（`design/apple-prototype/`，PR #22，非主線；13 預覽、21 測試、Round 7 預設開啟動效＋「動效」開關、頁切換、Cksunandh + AIVIIID 動效、原創「香江明珠」Logo；Taste Skill 2.6 × Impeccable 自檢見設計目錄 `docs/Taste×Impeccable自检记录.txt`）。
- **P0 根因仍在 A**：A 的 mock 仍把「換號＋急用錢＋轉帳＋唔好打」判為 `NO_OBVIOUS_RISK`、`guardian_alert=false`。C 的 caution 只是介面二審，會保留並顯示 A 原判；它不新增風險等級、不觸發模擬守護人，也不能取代 A 的規則修正。
- 尚待他人：**A** 修 P0 風險規則；**B** 修 `tools/url_check.py` 與 `tools/official_lookup.py` 摘要簡體；**B/D** 對齊 5 條 `expected_evidence_types`；**D** 更新正式測試報告、提案、狀態文件與驗收；正式 Demo 錄影及字幕對時由 C/D 完成。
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
- 若 A 判 `NO_OBVIOUS_RISK`，但輸入命中窄的「轉帳＋換號／催促」pattern（例如「換咗電話、急住用錢、立即轉帳、唔好打嚟」），結果最上方會先顯示「轉帳前請先核實」的介面補充提醒；A 的原始判斷仍顯示在下方，不會被改寫，也不會觸發模擬守護人。誤報測試覆蓋「唔急」「換領會員證」等例子。
- 結果最下方是「家人守護卡（可下載）」：只含風險提示（caution 時用核實提醒）、下一步與熱線，不含原文、個人資料、來源連結或證據細節；標明演示模式；由使用者下載或轉交，工具不會自動發送。
- 空白輸入顯示「請先貼上訊息」，超過 2000 字顯示「訊息太長，請分段檢查」。C 與 A 都已設 2000 字上限；C 先去除首尾空白再驗，A 按原文長度驗，靠近上限且含首尾空白時提示可能不同。頁面不含 OCR、真實連結存取或自動攔截。

## 後端接入現況

- `ui/backend.py::analyze_text()` 調用 A 的 `agent.analyze_message(text)` 並取其 `to_dict()`；C 不自行新增風險等級或九字段以外的後端欄位。round 2 的 caution 與家人守護卡都是由 A 的結果與介面規則衍生，不改 A 的 JSON、不新增風險等級、不寫回後端。
- A 的 PR #18 已合併到主線：在 mock／無 Key 下，`analyze_message` 會調用 B 的三個離線工具。高風險示例的 `tool_status` 為三個 `success`，並帶有 `scam_db`、`url_check`、`official_source` 證據和來源鏈接；C 頁面按 A 實際回傳顯示，沒有硬編「已完成」。
- A 的 PR #20 已把 `summary`、`recommendations`、`limitations`、`voice_text` 與系統提示詞對齊為繁體；高風險與正常示例的大字文案和 A 的 `summary` 現時相同。`_risk_card()` 只在 A 的 `summary` 與大字文案不同時才顯示「系統摘要」，避免同一結論出現兩次；相同時只顯示一次，不同時兩者都保留。B 的 `url_check` 摘要仍有簡體（如「共检测到 1 个网址/域名…」），需要 B 修正；C 不自行改 B 的輸出。
- `DEMO_SCENARIOS[...].result` 是空工具集／舊回歸用的形狀與等級夾具，不是目前預設後端的實際輸出；介面不會直接渲染這些固定結果。預設後端的結果由 `analyze_message` 生成，包含真實工具證據。
- 結果版面把 A 的 `summary` 收進大字風險卡；若與大字文案不同，才以「系統摘要」補充，避免同一結論重複出現；以下才展開證據、建議、限制、工具狀態、語音和守護人提示。語音區會顯示「只會讀出上方短提示；播放需要聯網及外部語音服務」。
- round 2：caution 提醒在風險卡之前；當 A 原判為 `NO_OBVIOUS_RISK` 時，A 的綠色卡仍會出現，caution 卡明示「系統原本判斷：暫未發現明顯風險」。家人守護卡在結果最下方；下載按鈕為 `c_download_handoff`，`zfxj_guardian_card.txt`；不含原文、個人資料、來源連結或證據細節。

## 語音

- 一般結果會顯示 A 返回的 `voice_text`，並提供「播放粵語提示」按鈕。
- **caution 時語音要跟畫面一致（2026-12-30 修正）**：當 `caution_should_show()` 成立，顯示與朗讀的短句改用 `CAUTION_VOICE`「先唔好過數，用原本嘅電話號碼搵返屋企人。」，不再讀出 A 低風險的「暫時睇唔到明顯風險…」，避免畫面提醒先核實、語音卻說未見風險。A 原判「暫未發現明顯風險」仍保留在風險卡與 caution 註解；不新增風險等級、不觸發守護人。無 caution 時仍用 A 的 `voice_text`。
- 語音由 `voice/tts.py` 使用可選的 `edge-tts` 合成，只讀取短提示，不讀原始訊息；失敗時顯示「暫時未能播放，請看文字提示」。
- 根目錄 `requirements.txt` 由 D 管理，尚未加入 `edge-tts`；如需語音：
  ```powershell
  .\.venv\Scripts\python.exe -m pip install -r voice/requirements.txt
  ```
- 本機已用 `edge-tts` 7.4.2 重生成目前 A 的高風險 `voice_text`：「呢個訊息好可疑，唔好撳連結，唔好過數。」（27,792 bytes）；[voice/sample_high.mp3](../voice/sample_high.mp3) 已對應這句短提示，供離線示範備份。頁面按鈕仍會即時合成。
- 合成設有 30 秒逾時；尚未進行實機錄音與 Demo 剪輯；正式錄影由 C 按 D 的腳本及字幕處理。

## 截圖（e91bf5b + C round 2）

- [ui/screenshots/mock_high.png](screenshots/mock_high.png)：目前高風險示例（三項離線工具均已完成，包含本地案例、網址檢查、官方來源證據、演示模式、粵語短提示、模擬守護人卡片，以及家人守護卡與下載按鈕；大字風險卡只顯示一次結論）。1120×3086。
- [ui/screenshots/mock_caution.png](screenshots/mock_caution.png)：轉帳 caution 安全網示例（「換號＋急用錢＋轉帳＋唔好打」）：上方先顯示「轉帳前請先核實」，下方保留 A 原判「暫未發現明顯風險」；**粵語短提示已改為「先唔好過數，用原本嘅電話號碼搵返屋企人。」（2026-12-30 重拍）**；家人守護卡採用核實提醒與熱線。1120×3060。
- [ui/screenshots/mock_normal.png](screenshots/mock_normal.png)：目前正常訊息示例（工具成功但未命中時顯示提示，不當成安全；大字風險卡只顯示一次結論；家人守護卡）。1120×2660。

截圖於 2026-12-29 在本機 Chrome、無 Key 的 Mock 環境擷取；`mock_caution.png` 於 2026-12-30 因 caution 語音修正重拍（其餘兩張不用改）。輸入均為虛構；後端文字由 A 提供，B 的網址摘要仍有簡體。截圖對應 `e91bf5b` 加本分支 C 收口與 round 2；`mock_high.png` 的 C 風險卡與家人守護卡只顯示一次摘要。

## 一頁 PPT 素材

- [C_模块一页素材_毛楚涵.pptx](../deliverables/C_模块一页素材_毛楚涵.pptx) 與 [PDF](../deliverables/C_模块一页素材_毛楚涵.pdf)：供 D 合併提案的 C 模組一頁素材（16:9；含 caution 與家人守護卡實截、18/18 測試、72 項指定測試、578 B 高風險守護卡、0 外部發送；2026-12-30 更新為 PR #21 `4823cf3`，並註明 caution 時語音用核實短句）。已用 office render 檢查版面。
- 內容以繁體對齊 v0.3 提案；姓名為毛楚涵。C 的個人職責 PDF 見 `deliverables/毛楚涵-C模块职责与完成情况-2026-12-29.pdf`。

## 自測

```powershell
.\.venv\Scripts\python.exe -X utf8 -B tests/test_ui.py -v
.\.venv\Scripts\python.exe -X utf8 -B tests/e2e/smoke_home.py -v
```

本輪復測：C 模組 **18/18**；D 首頁檢查 **5/5**、D 預檢 **8/8**、`check_agent_ui` **7/7**；B **18/18**；A 16 項中 1 項 CLI stdout 捕獲 error（帶 `-X utf8` 時；去掉 `-X utf8` 後 16/16，直接 CLI 正常）。指定測試合計 **72 項**：帶 `-X utf8` 為 71 pass + 1 error，去掉後 72/72。`tests/e2e/run_regression.py` 仍有 B 樣本 `expected_evidence_types` 5 項差異（T-CHECK-002 缺 `scam_db`；T-NORM-001、002、004、005 缺 `url_check`、`scam_db`），屬 B/D 的測試預期對齊，C 頁面會如實顯示未命中提示。C 未修改 B 的測試資料。

C 自測本輪新增：A 的 `summary` 與大字文案相同時，風險卡只顯示一次；不同時保留「系統摘要」；caution 只在 A 低風險 + 窄 pattern 時出現，保留 A 原判、不觸發守護人；**caution 時語音改用核實短句、不出現 A 低風險語音，無 caution 時保留 A `voice_text`（2026-12-30，測試加在既有 caution 用例，C 測試仍 18/18）**；家人守護卡不含原文／連結／證據、演示模式有標示、下載可按。實際瀏覽器下載檔名 `zfxj_guardian_card.txt`，內容 578 bytes，無原文。

## 2026-12-30 交付前功能復核（Demo 已錄）

- **PR #21**：head `4823cf3`，GitHub 狀態 `OPEN`、`MERGEABLE`、`mergeStateStatus=CLEAN`；未見 review／CI；等 D 驗收合併。
- **自動測試**（本機 .venv，2026-12-30）：C **18/18**；D `preflight` 8/8、`smoke_home` 5/5、`check_agent_ui` 7/7；B 18/18；A 帶 `-X utf8` 16 項有 1 項已知 CLI 捕獲環境 error，去掉 `-X utf8` 後 16/16；`pip check` OK；`demo_offline` 通過（HIGH → NO_OBVIOUS_RISK → HIGH）。合計 72 項（A 環境說明見下）；`run_regression` 仍 5/19 證據類型差異、19/19 等級一致（B/D 待對齊，非 C 回歸）。
- **C 瀏覽器實測**（Chrome + 實際 Streamlit）：換號催轉帳案例 → caution 卡在 A 風險卡之前、A 原判保留、「粵語短提示」顯示並以 `CAUTION_VOICE` 合成（不再出現 A 低風險語音）、不觸發守護人、原文不回顯；家人守護卡下載 `zfxj_guardian_card.txt` 841 B（caution），不含原文／URL，18222 一次；正常自訂訊息保留 A `voice_text`；空白輸入有錯誤提示且清舊結果；無 console/pageerror。在線 TTS 以 `CAUTION_VOICE` 實測成功（30,384 B MP3；首次網絡失敗，重試成功；界面失敗時仍回退文字）。
- **靜態第三版**（PR #22 / 發群包）：21 項（20 通過、1 Skip）；本機 Edge 重測首頁新 Logo、動效開關、虛擬示範上傳（68 字 → 高度可疑）、8 節指南/目錄 hover、動效關閉後仍可檢查、無外部請求和 console error；**D 驗收复测 #2 已修**：PDF 40 頁上限／20,000 字上限未讀內容會在結果卡上方顯示「文件未全部檢查」（未檢查頁／字 + 只代表已檢查部分；高風險保留；恰好 40 頁不誤報）；`document` 加 `pages_scanned`/`pages_skipped`/`page_truncated`/`failed_pages`/`partial`/`notices`；本機 Chrome 以 41 頁風險在第 40／41 頁、40 頁、超字數四種情況復測；發群包重建後含 `tests/fixtures/risk_page.pdf`。
- **C 材料**：`ui/screenshots/mock_caution.png` 已重拍（1120×3060，新語音）；`C_模块一页素材_毛楚涵.pptx/.pdf` 已更新至 `4823cf3`、補「caution 時用核實短句」與 2026-12-30 日期；`ui/README.md`、`deliverables/RESOURCES.md`、`docs/14_PROJECT_LOG.md` 同步。
- **待外部／需確認（不冒充完成）**：
  - Demo 由其他組員錄製／整理（用戶 2026-12-30 確認，C 不再跟進）；本工作區未找到影片，故不核對音畫／字幕／分享權限。
  - 倉庫內 `deliverables/DEMO_SCRIPT.md` 仍為 2026-12-29 主線 v0.3、`proposal_draft_v0.3.pptx` 仍為 12/28（ec52071）、`SUBMISSION_CHECKLIST.md` 仍寫「待錄製」、`TEST_REPORT.md` 仍寫 C 14/70 項 — 這些屬 D/共用材料，未由 C 擅自覆寫；需要 D/你確認更新版是否已提交。
  - `毛楚涵-C模块职责与完成情况-2026-12-29.pdf` 是 12/29 的歷史快照（仍寫 e6075dc、Demo 未錄）；未改源檔；如要作為最終交付，需用 12/30 狀態重生成或附補遺。
  - A 的 P0 根因仍未修；C 的 caution 只是二審。B 的簡體摘要、5 條證據預期、2000 字首尾空白口徑仍未由 A/B/D 收口；真機/讀屏/長者測試未做。

## 尚未完成／下一步（不含 Demo）

- **A（根因）**：補「換號＋急用錢＋轉帳＋唔好打」風險規則與測試；C 的 caution 只是安全網。A 另有 CLI 測試的 Windows `-X utf8` 捕獲環境問題。
- **B**：修 `tools/url_check.py` 與 `tools/official_lookup.py` 的簡體摘要；與 D 對齊 5 條證據預期並復跑 `run_regression.py` 至 0/19。
- **D**：更新 TEST_REPORT（目前仍寫 C 10/10、主線 ec52071）、00_PROJECT_STATUS、提案截圖與 C round 2 說明、提交清單、貢獻／姓名／學生證明核對；處理 2000 字首尾空白口徑。
- **C**：等 A 修 P0 後複測 caution 不再需要；若 D 更新提案，加入 `mock_caution.png` / 家人守護卡說明；Apple 式靜態版已上傳 `design/apple-prototype/`（PR #22，設計檔案，非主線；已補家人守護卡、Cksunandh 選中片、Taste/Impeccable 自檢），是否用於 Demo/提案或遷移仍待 D/團隊決定。
- **團隊**：D review PR #21；C PR #21 合併；決定是否加 CI；真實手機／讀屏／長者任務測試；模型 provider／算力與最終提交（Demo 另列）。
