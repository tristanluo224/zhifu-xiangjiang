# CLYM 原創性與資源使用聲明（Originality & Resource Disclosure）

**項目名稱**：智賦香江｜香港長者反詐 AI 助手  
**團隊名稱**：CLYM（香港大學 4 名本科／研究生，公開賽道－學生組）  
**參賽編號**：`OC-SS-1095`  
**核對日期**：2027-01-01（香港時間）  
**對應賽事材料**：Participant Handbook p.19 *Supporting Materials (optional) #3 — Originality & Resource Disclosure*  
**正式排版 PDF 版本**：[OC-SS-1095_Originality_and_Resource_Disclosure.pdf](OC-SS-1095_Originality_and_Resource_Disclosure.pdf)

> **誠實聲明**：本文件僅記錄倉庫內可核實的材料、程式碼、資料來源與工具依賴；所有模型與語音調用邊界均如實區分「離線演示模式（Mock）」與「預留可插拔雲端介面」，絕不將本地規則或虛構測試樣本誇大為雲端大模型實測或真實防騙準確率。

---

## 1. 賽前既有成果 vs 本次比賽全新產出（Pre-existing vs Competition Outputs）

| 類別 | 範圍與說明 | 歸屬判定 |
|---|---|---|
| 核心架構與 9 字段安全契約 | [SPEC.md](../SPEC.md)、[schemas.py](../schemas.py)、[privacy.py](../privacy.py)（HKID 模 11 校驗、銀行卡 Luhn 校驗、WhatsApp 轉移碼遮蓋、12 條香港公開熱線豁免、Fail-Closed 二次殘留複查熔斷） | **本次比賽全新原創** |
| Agent 編排與離線取證工具 | [agent/orchestrator.py](../agent/orchestrator.py)、[agent/mock.py](../agent/mock.py)、[tools/url_check.py](../tools/url_check.py)、[tools/scam_db.py](../tools/scam_db.py)、[tools/official_lookup.py](../tools/official_lookup.py) | **本次比賽全新原創** |
| 香港長者介面與本土創意功能 | [app.py](../app.py)、[ui/render.py](../ui/render.py)、[ui/formats.py](../ui/formats.py)（香港通訊辦 `#` 號發送人核對、可疑點放大鏡、粵語防騙反問口訣卡、本港官方核實名片、特大字體、一步步打勾清單、家人守護卡、評審技術透視摺疊欄） | **本次比賽全新原創** |
| Apple 風格高保真交互原型與本地文件防騙掃描 | `design/apple-prototype/`（原創「香江明珠」向量標誌、本機 PDF/DOCX/TXT 分段掃描、PDF 40 頁上限誠實未全檢警示、8 節香港防騙識別指南） | **本次比賽全新原創** |
| 香港官方防騙資料集摘要與測試集 | [data/scam_db.json](../data/scam_db.json)（8 條香港官方警示案例摘要，含投資群組與 WhatsApp 騎劫／AI 仿聲）、[data/official_sources.csv](../data/official_sources.csv)（12 條已核實香港官方域名）、[tests/test_cases.json](../tests/test_cases.json)（15 條全虛構回歸樣本） | **本次比賽全新整理**（引用香港官方公開資料並以團隊自有文字改寫摘要，詳見 [13_SOURCE_REGISTER.md](../docs/13_SOURCE_REGISTER.md)） |
| 自動化測試與一鍵離線門禁 | [scripts/run_all_checks.py](../scripts/run_all_checks.py) 及 9 大離線測試套件（含 21 條離線回歸與 24 條高保真原型黑盒測試，0 Skip） | **本次比賽全新原創** |
| 示範宣傳影片（V5 Director's Cut） | 以程式化動畫腳本、實機介面展示及粵語語音合成獨立製作的 2 分 08 秒初賽示範影片（全部範例為虛構資料） | **本次比賽全新原創** |
| 既有第三方開源函式庫與字體 | Python 標準庫、Streamlit、pypdf、edge-tts（可選）、Motion、Noto Serif SC / Noto Sans HK（OFL 1.1）等 | **賽前既有開源依賴**（按原開源協議合規引用，詳見下表） |

---

## 2. 模型、資料、程式碼、API 與外部工具披露

| 資源類型 | 名稱／版本 | 實際用途與執行邊界 | 授權／合規說明 |
|---|---|---|---|
| **雲端大模型 API** | 未在初賽離線演示中啟用（預留 OpenAI-Compatible 介面 [agent/provider.py](../agent/provider.py)） | 初賽全部驗證與示範均於 `MODEL_PROVIDER=mock` 離線運行，**未使用付費模型或外部 API Key**；半決賽接入前將另行核對服務商條款與資料駐留政策 | 零明文外發、無硬編碼密鑰 |
| **運行時核心依賴** | Python 3.12+、[requirements.txt](../requirements.txt)（`streamlit==1.68.0`） | 主線長者介面與離線取證運行環境 | Apache-2.0（Streamlit） |
| **文件掃描可選依賴** | `pypdf==7.4.2`（用於 `design/apple-prototype` 本機 PDF 文字提取） | 純本機讀取 PDF 前 40 頁並誠實警示超限頁數，絕不上載雲端 | BSD-3-Clause |
| **粵語語音（可選）** | `edge-tts==7.4.2`（見 [voice/requirements.txt](../voice/requirements.txt)） | 僅用於預錄固定短句 `voice/sample_high.mp3`（「呢個訊息好可疑，唔好撳連結，唔好過數。」），**不含任何用戶原文**；純離線演示不啟用聯網合成 | LGPL-3.0；聯網服務不傳送原始短訊 |
| **前端動效與字體（高保真原型／示範影片）** | Motion 12.23.26、Cksunandh / AIVIIID（Uiverse Galaxy Toggle）、Noto Sans HK 子集、Noto Serif SC Variable | 動效與繁體排版；許可見 `design/apple-prototype/docs/第三方许可.txt` | MIT / SIL OFL 1.1 |
| **AI 輔助開發工具** | OpenAI Codex、Google Antigravity | 協助檔案整理、介面審計、自動化回歸腳本撰寫、程式碼重構與排版輔助；**所有業務邏輯、香港本土防騙規則、資料來源核對及測試驗證均由團隊成員審閱並實機跑通** | 嚴格遵循誠實披露原則，無直接複製受版權保護之閉源內容 |
| **示範影片製作工具** | HTML5 / Chromium / Playwright / FFmpeg / NumPy（程序化音頻合成） | 本地合成 1080p 60fps 宣傳示範影片，零侵權商用圖庫或未授權配樂 | 全開源／本地工具鏈 |
| **香港官方公開防騙來源** | 香港警務處 ADCC、守網者（Scameter）、香港郵政、通訊辦 OFCA（SSRS）、入境處、運輸署易通行、香港金管局、證監會（SFC）、稅務局（IRD）、香港政府一站通 | 8 條官方警示案例（`HK-SCAM-0001` 至 `HK-SCAM-0008`）與 12 條官方域名（`data/official_sources.csv`），均留存機構、標題、官方 URL 與核查日期（2026-12-24 / 2027-01-01） | 公共資訊摘要改寫，非原文轉載；明確標註不代表官方即時認證 |

---

## 3. 團隊分工與實際貢獻（CLYM · 4 名成員）

> 最終提交前由四位成員再次簽署確認正式分工細節；下列記錄對應倉庫實際 PR 與提交紀錄：

| 成員 | 模組 | 核心職責與可核實產出 |
|---|---|---|
| **成景行** | A · 隱私脫敏與風險編排 | 設計並實作 `schemas.py`（9 字段契約）、`privacy.py`（HKID 模 11 / 銀行卡 Luhn / 香港公開熱線豁免 / Fail-Closed 熔斷）、`agent/orchestrator.py`（白名單工具與 5 秒非阻塞超時）及 `agent/mock.py` |
| **尹子航**（`henryyin14`） | B · 香港案例與離線工具 | 交付首版 4 條 ADCC 可溯源官方案例、6 條香港官方域名、3 個純離線工具（`tools/url_check.py`、`tools/scam_db.py`、`tools/official_lookup.py`）與 15 條全虛構回歸樣本（[PR #17](https://github.com/tristanluo224/zhifu-xiangjiang/pull/17)）；2027-01-01 完成新增官方警示專頁 URL HTTP 200 核驗、繁簡粵語歸一化修復與正常邊界防誤報回歸 |
| **毛楚涵**（`MaoChuhanJerry`） | C · 長者交互、語音、高保真原型與初賽精修 | 實作主線 Streamlit 長者介面（[PR #13](https://github.com/tristanluo224/zhifu-xiangjiang/pull/13)、[PR #21](https://github.com/tristanluo224/zhifu-xiangjiang/pull/21)）、轉帳二審安全網、家人守護卡、粵語短提示、`design/apple-prototype` 高保真交互原型與本地文件 40 頁掃描（PR #22）；於 `f25ee0c` 推進初賽沖刺升級，包含 `HK-SCAM-0005/0006` 與 4 條官方域名初版錄入、工具繁體文案切換、香港本土 `#` 號發送人核對／粵語反問口訣／官方核實名片／評審技術透視與初賽 V5 示範影片製作 |
| **羅培銘（隊長）** | D · 產品規格、提案與端到端驗收 | 制定 [SPEC.md](../SPEC.md)、[09_PRIVACY_AND_SAFETY.md](../docs/09_PRIVACY_AND_SAFETY.md)、[17_COPY_REVIEW.md](../docs/17_COPY_REVIEW.md)、21 頁正式提案簡報（[OC-SS-1095_CLYM_Proposal.pptx](OC-SS-1095_CLYM_Proposal.pptx)）、端到端預檢與回歸框架（`tests/e2e/`）及交付統籌 |

---

## 4. 隱私、倫理與安全合規承諾

1. **零真實長者個資**：倉庫、測試集、截圖、示範影片及報告中所有訊息、證件號、銀行卡號、電話號碼及電郵**100% 為人工構造的虛構測試資料**（如 `A123456(3)`、`4111-1111-1111-1111`、`hkpost-delivery.example`）。
2. **零明文日誌與最小權限**：分析與報錯路徑絕不記錄或回顯用戶原文；僅允許白名單內 3 個離線工具運行，禁止 Shell 執行、任意網絡抓取或打開可疑連結。
3. **不誤導、不誇大**：系統與文案嚴禁出現「絕對安全」「百分百安全」等表述（由 `schemas.py` 強制校驗）；明確區分「演示模式」與「真實查詢」；守護人提示卡清楚標示為介面模擬，絕無自動外發訊息權限。
4. **小規模長輩初測與試點邊界**：成員毛楚涵已邀請家中 **2 位長輩**實際體驗（純定性觀察，未採集或保存任何真實個人資料），長輩回饋非常實用、字體與深色模式設計人性化，且多數情況判斷精準；團隊已據此將「深色護眼模式」回填至主線 Streamlit。**嚴格誠實聲明**：21/21 離線回歸與 `n = 2` 定性初測均不推算為真實世界統計防騙準確率，社區規模化量化試點已列入半決賽執行計畫（見 [10_TEST_PLAN.md](../docs/10_TEST_PLAN.md)）。
