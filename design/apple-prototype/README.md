# Apple 式静态原型（设计稿，非主线）

**设计／实现：毛楚涵（C 模块，GitHub：MaoChuhanJerry）**  
**日期：2026-12-29** ｜ **分支：`feature/c-apple-prototype`** ｜ **PR：[#22](https://github.com/tristanluo224/zhifu-xiangjiang/pull/22)** ｜ **状态：设计档案，未并入 Streamlit 主线**

## 这是什么

这是「智赋香江」长者端的一套**独立静态设计原型**：单文件 `app/index.html`（内嵌 CSS / JS / ZFXJ Sans 字体 / Motion 12.23.26）+ 本地 `app/serve.py`，用同一套离线 `agent/`、`ui/`、`tools/`、`data/` 快照运行；本轮新增 `app/document_scan.py` 做文件防騙扫描（PDF 用可选 `pypdf`，DOCX 用标准库），以及「防騙指南」、桌面懸停/手機展開目錄。它的目标是探索更接近 Apple Support 的克制、清晰、大字长者界面，并验证 caution 安全网、模拟守护人、本地语音、克制动效、**家人守護卡**、文件上傳/防騙與指南；也按 **Taste Skill 2.6 × Impeccable** 做过自检与修正。

**它不替代主线**：比赛主线仍是仓库根目录的 Streamlit `app.py` + `ui/`（C 模块 PR #21）。本设计稿单独在 PR #22 归档，不修改根目录任何文件。本目录不改 root 的 `app.py`、`ui/`、`voice/`、`tests/`、`requirements.txt` 或提案，也不影响主线的验收路径。

## 为什么放在 repo

- 保留 C 模块除主線 Streamlit 之外的前端设计成果，便于团队、评审与后续迭代查看，而不是只存在本机或微信压缩包。
- 13 张预览图 + 设计/测试/审计文档可支持提案中的长者体验与安全设计说明。
- 仍需 D / 团队决定是否用于 Demo、提案截图或后续迁移；本 PR 只做归档，不擅自替换主线。

## 运行

Windows、已安装 Python（3.11+）即可；不需要联网或 API Key：

```powershell
# 在本目录（design/apple-prototype）执行
python -X utf8 -B app\serve.py
```

或双击 `启动智赋香江.cmd`。浏览器会自动打开启动日志里的 `127.0.0.1` 地址。**不要直接打开 `app/index.html`**（它会请求本地 `/check`）。

- 只绑定 `127.0.0.1`；不上传原文；不带真实 API Key。
- 当前是 Mock 后端；结果页会显示「演示模式 · 以下為模擬結果」。
- 已实现：四示例、自填、三档字号、深色、加载/取消/失败恢复、风险/证据/工具状态、转帐 caution、模拟守护人、说明限制。
- 家人守護卡：结果页「查看檢查詳情」下方展示完整预览与「下載家人守護卡（.txt）」；只含风险提示/下一步/热线 18222，不含原文、个人资料、来源链接、证据/工具/限制；演示模式有标示；用户自行下载/转交，**不自动发送**；caution 用核实步骤并保留 A 原判；正常结果不写「安全」。
- 文件防騙（Round 6）：首頁可拖放/選擇 PDF、DOCX、TXT、MD、CSV、JSON（≤5MB、約 20,000 字）；本機抽取、1,800 字分段、取最高風險段落；不返回原文/證據/連結，不存檔、不寫 log；PDF 用可選 `pypdf`（未安裝時 PDF 停用，TXT/DOCX 不受影響；`app/requirements-document.txt`）；截圖 OCR 未提供；PDF 掃描圖片/密碼保護可能讀不到。虛構示範文件 68 字 → 高度可疑（真檢查，非假動畫）。
- PDF 上限提示（Round 8，D 驗收復測 #2）：PDF 最多檢查前 40 頁、20,000 字；超頁／超字／頁面抽取失敗各自標記（`pages_scanned`、`pages_skipped`、`page_truncated`、`failed_pages`、`partial`、`notices`）；結果卡上方顯示琥珀色「文件未全部檢查」，列明未檢查頁／字並註明「以下結果只代表已檢查部分；未檢查部分未知」；文件標頭加「已讀 X/Y 頁」；已讀部分高風險仍保留警告；恰好 40 頁不誤報；超 20,000 字同樣警示。`tests/fixtures/risk_page.pdf` 為原創虛構單頁；40／41 頁、風險在第 40／41 頁、超字數已在現有 PDF 測試覆蓋（靜態測試仍 21 項）。
- 防騙指南（Round 6）：頂部「防騙指南」8 節內容；桌面右側「目錄」懸停/聚焦展開、手機按目錄展開；點擊跳轉、IntersectionObserver 標示目前章節；Esc/外部點擊收起；目錄只導覽、不開連結。
- 品牌標誌（Round 7）：頁首紅色「香」印已換成原創「香江明珠」——深松綠圓角底、暖金珍珠 + 光環、香江海浪；不是 emoji、不是現成品牌/圖庫 logo、不用盾牌/鎖頭/機器人；inline SVG，無外部圖片。資產：`brand/logo-mark.svg`、`brand/logo-mark.png`（512 透明）、`brand/logo-mark-preview.png`、`brand/lockup-preview.png`、`brand/README.txt`（原創、可商用、無第三方商標；非註冊意見）；字標仍為 ZFXJ Sans。
- 動效（Round 7，**預設開啟**）：頂部新增「動效」Switch，可關／開並記住（`zfxj-motion`、`html.motion-off`）；系統 `prefers-reduced-motion` 不再自動關（按用戶要求以頁內開關為準；幫助與文檔說明）。頁面切換：舊頁快照 `.page-ghost` 260ms 淡出/上下位移 + 新頁反向錯峰（返回 `is-back`）；同類動效：導覽底線滑動、示例勾 Galaxy/AIVIIID 旋轉彈入 + 示例 icon 微動、深色/動效 Switch 軌道回彈、上傳完成勾號描畫、結果/守護/空態圖示彈入、返回/語音/目錄/下載圖示 hover 微動；原有按壓波紋、字號選中片滑動（Cksunandh / Galaxy Toggle Switch）與字號回彈（0.88→1.12→1、峰值約 1.14）、上傳示範（圖示落入/提示脈衝/拖近/進度/已讀取）保留；全部由「動效」一鍵開關控制。Motion 12.23.26（MIT，內聯）；Galaxy AIVIIID checkbox（MIT）用於勾號；詳見 `docs/動效說明.txt`。影片底部 StatCard 代碼與上傳按鈕無關，未抄用、未加假統計卡。
- 语音只读 A 的 `voice_text`，使用浏览器本地粤语声；没有粤语声时回退文字。

## 自测

```powershell
python -X utf8 -B tests\test_local_stack.py
```

本地黑盒测试 **21 项：20 通过、1 项 Skip**（B 的 `url_check` 摘要仍为简体，已知缺口；PDF 测试使用可选 pypdf，未安装时 Skip）。覆盖：本地绑定、CSP/安全头、Host/Origin/Content-Type、2000/2001 字、四等级、`is_mock`/`voice_text`、caution、XSS/PII 不回显、演示披露、隐私、字号记忆、Motion 内联/默认开启/動效开关/页切换/勾号/AIVIIID 契约、家人守護卡安全/下载契约、文件上传/指南/目录/动作提示/「文件未全部檢查」契约、`/scan-document`（TXT caution/无原文、长文件、DOCX、PDF 40/41 页、风险在第 40/41 页、超 20,000 字、坏输入）、启动入口等。浏览器另做过 390/320/760/1280、深色、特大字、语音回退、无外部请求、家人守護卡预览/下载、上傳示範/PDF/拖放、防騙指南/目錄 hover、動效默认开启/关闭/重开、页切换 ghost、OS reduce、示例勾、开关回弹、结果图标检查，并记录动效帧序列/键盘/降级，详见 `docs/功能检查与测试报告.txt`、`docs/动效说明.txt` 与 `docs/Taste×Impeccable自检记录.txt`。

## 已知边界（不夸大）

- **P0 根因仍在 A**：「换号＋急用＋转帐＋唔好打」被 A 的 mock 判 `NO_OBVIOUS_RISK`；本原型的 caution 是介面二審，不新增/改写 A 风险等级，也不触发守护人。
- B 的 `url_check` / `official_lookup` 摘要仍有简体（截图可见）；B/D 的 5 条证据预期仍待对齐。
- 家人守護卡只含风险提示/下一步/热线，不含原文、个人资料、来源链接、证据/工具/限制；由使用者下载/转交，**不自动发送**，也没有真实家庭通知；`zfxj_guardian_card.txt` 的预览与下载字节一致；正常结果不会写「安全」；caution 保留 A 原判。
- 未做截图 OCR、语音输入、真实模型或真实防骗准确率验证；所有示例为虚构。PDF 扫描图片、密码保护或特殊字型可能读不到文字；DOCX 只读正文；截圖 OCR 未提供；PDF 需要可选 `pypdf`（未安装时 PDF 停用，TXT/DOCX 不受影响）。
- 動效取捨（Round 7）：依用戶要求「默認就是要開啟動效」，系統 `prefers-reduced-motion` **不再自動關閉**動效；頁面提供可見「動效」開關，需要減少動態請手動關閉（幫助與文檔說明）。關閉後無波紋、回彈、頁面切換、上傳提示；功能照常。
- 頁面切換是自製 260ms 舊頁快照（`page-ghost`）＋新頁錯峰，不是原生 View Transition API；logo 為原創，未做商標註冊檢索。
- 本原型**未接入** root 的提案、Demo 脚本与 C 主线测试；是否采用由 D / 团队决定。
- Motion 12.23.26 只内联在 `app/index.html`，不联网；若浏览器/脚本阻断 Motion，内容仍默认可见、功能不依赖动效。
- Taste Skill 2.6 只用于审计（`look.mjs` 五宽度抽样 "No findings in these samples"），不是完整 gate 认证；Impeccable 文件 0 findings，URL 的 `bounce-easing` advisory 是用户明确要求弹动后的知情保留（Round 7 复跑仍 0 warning）。

## 目录

- `app/`：静态前端（`index.html`）、本地服务（`serve.py`）、文件扫描（`document_scan.py`，可选 `requirements-document.txt`）、离线后端快照、字体与数据
- `brand/`：原創「香江明珠」Logo 資產（`logo-mark.svg`、`logo-mark.png`、`logo-mark-preview.png`、`lockup-preview.png`、`README.txt`）
- `previews/`：13 张 1280/390/320 预览图（首页、特大字、深色、风险、正常、守护人、手机、320、防騙指南等；全部含新 Logo 与「動效」开关）
- `docs/`：改版说明、设计规范对照、去 AI 味 18 点对照、组件来源与测试、使用说明、第三方许可、功能检查与测试报告、前端突围巧思、动效说明、Taste×Impeccable 自检记录、C 模块 round 2 待办
- `tests/test_local_stack.py`：本地全栈黑盒测试；`tests/fixtures/risk_page.pdf` 為原創虛構測試頁（PDF 40 頁上限／未讀提示回歸）
- `启动智赋香江.cmd` / `运行测试.cmd`：启动与测试入口

## 与主线的关系

| | 主线（C 模块） | 本目录 |
|---|---|---|
| 入口 | 根目录 `app.py`（Streamlit） | `app/serve.py`（本地静态） |
| 代码 | `ui/`、`voice/`、`tests/test_ui.py` | `app/`、`tests/test_local_stack.py` |
| 验收 | D 的 5/8/7 项 + C 18 项 | 本地 21 项（20 通过/1 Skip） |
| 家人守護卡 | 有（可下載、不自動發送） | 有（預覽 + 下載，不自動發送） |
| 文件防騙/指南 | 無（本輪未改 Streamlit） | 有（PDF/DOCX/TXT 等本機掃描；8 節指南 + 懸停目錄） |
| 動效 | 無（本輪未改 Streamlit） | 預設開啟 + 頂部開關；頁切換 ghost；上傳/讀取 + Cksunandh 選中片 + AIVIIID 勾號 + Motion 波紋/錯峰/回彈 |
| 品牌 | 原 Streamlit 字標 | 原創「香江明珠」Logo（`brand/`；可商用） |
| 状态 | PR #21 待 D review / merge | 设计档案，待决定是否采用 |

字体：Noto Sans HK（SIL OFL 1.1）子集，重命名 ZFXJ Sans，内嵌于 `index.html`；动效：Motion 12.23.26（MIT，内联）+ Cksunandh / Uiverse Galaxy Toggle Switch（MIT，改装）；许可与版权见 `docs/第三方许可.txt`；Taste Skill 2.6（MIT）仅用于审计。

