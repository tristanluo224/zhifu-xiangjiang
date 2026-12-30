# CLYM 项目贡献与资源记录

内部核对稿 · 2026-12-28（2026-12-29 补 C round 2 与姓名确认） · 仅覆盖仓库中能核实的材料。正式声明须由成员确认既有成果、实际贡献和使用授权。参赛前后分界待按赛事要求核定，不能按首次 Git 提交日期推断。

| 项目 | 可核实的用途与证据 | 定稿前核对 |
|---|---|---|
| 既有资料 | 交接资料、早期方案与赛事规则见 [历史](../docs/12_PROJECT_HISTORY.md)、[来源](../docs/13_SOURCE_REGISTER.md) | 逐项区分团队原有工作、官方文件和外部建议 |
| 开发基础 | [初次提交](https://github.com/tristanluo224/zhifu-xiangjiang/commit/c6d4de7) 含 Streamlit 入口和依赖 | Python 解释器与 Streamlit 版本见[预检](TEST_REPORT.md)，发布时复核使用许可 |
| 设计与交付 | [接口](../SPEC.md)、[架构](../docs/16_ARCHITECTURE.md)、[脚本](DEMO_SCRIPT.md)、[提案初稿](proposal_draft_v0.1.pptx)、[排练稿](proposal_draft_v0.3.pptx)及验收代码。Codex 辅助整理图表、脚本与字幕，图片为本地 Streamlit 界面实截 | 依据 PR 和实测确认贡献，不将建议分工直接写成已完成成果 |
| 辅助工具 | Git / GitHub 管理版本与任务。OpenAI Codex 协助仓库整理、接口和验收文档、预检脚本及测试。早期 Gemini 方案见[归档](../docs/07_GEMINI_PROPOSAL_ARCHIVE.md) | 每人补充自己实际使用的生成工具、用途、修改和复核范围 |
| 模型、语音与算力 | 主线 ec52071 以本地规则运行，未使用云模型。本次录影稿只展示粤语文字 | A、C 登记实际服务、型号、区域、处理条款和费用。算力申请与实际使用分开记录 |
| 案例和样本 | 本地库已有 4 条案例和 6 行来源记录，另有 15 条虚构测试样本。尚未逐条复核网页 | B 逐项登记机构、标题、出处、核查日期、摘要方式和授权范围 |
| 演示素材 | 脚本示例为虚构内容，提案第 4 页为示意图 | C 提交录屏版本、素材授权与隐私检查结果 |

## 提交前由各模块核对

每项记录注明模块、实际作者、已有或新增、提交或来源链接、第三方工具及使用范围、人工复核人和日期。无使用时由本人注明。不得附凭证、密钥或个人证件。

## 2026-12-20　C 首轮增量

[PR #13](https://github.com/tristanluo224/zhifu-xiangjiang/pull/13) 由 `MaoChuhanJerry`（毛楚涵，C）提交，含 Streamlit 固定情境、测试、截图和语音样本。`voice/requirements.txt` 单独列出可选的 `edge-tts==7.4.2`。D 本次使用 Codex 辅助验收和编写回归测试，未请求在线合成。发布前复核音频样本来源、使用条件及外部服务数据处理条款。

## 2026-12-29　C round 2 与姓名更正

- [PR #21](https://github.com/tristanluo224/zhifu-xiangjiang/pull/21)（当前 head `4823cf3`；早期 caution/守護卡由 `e6075dc` 引入）由毛楚涵（`MaoChuhanJerry`）提交：转帐 caution 安全网、家人守护卡、caution 语音与画面一致（2026-12-30）、18 项 C 测试、三张截图与 README。caution 为界面二審，A 的 P0 根因仍未修。
- 语音：`voice/sample_high.mp3` 由 C 使用 `edge-tts==7.4.2` 生成，内容为固定短提示「呢個訊息好可疑，唔好撳連結，唔好過數。」，不含原始短訊；live TTS 一般只读 A 的 `voice_text`，**caution 時改讀介面核實短句「先唔好過數，用原本嘅電話號碼搵返屋企人。」（2026-12-30 修正，避免語音與 caution 畫面矛盾；A 原判仍保留）**；需联网且为可选依赖，离线演示不启用。未使用付费模型或 API Key。
- 姓名：毛楚涵本人于 2026-12-29 确认写法；仓库文本、三版提案 PPTX/PDF 及新增材料中的旧误写姓名已全部更正为 `毛楚涵`。GitHub handle `MaoChuhanJerry` 保留。
- 材料：一页 PPT 素材 `deliverables/C_模块一页素材_毛楚涵.pptx/.pdf` 与个人职责 PDF 已完成；Apple 式静态原型与设计/审查文档归档于 `design/apple-prototype/`（PR #22，设计稿，非主线；含 Noto Sans HK 子集 OFL 1.1、Motion 12.23.26 MIT、Cksunandh / Uiverse Galaxy Toggle Switch MIT；已补家人守護卡预览/下载（不含原文/个资/链接/证据，不自动发送）；Taste Skill 2.6（Leonxlnx/taste-skill，MIT）仅用于审计、不进入运行时代码；许可见目录内 `docs/第三方许可.txt`；动效为上传/读取、按压波纹、错峰进入、字号选中片滑动与明显回弹（参考 Cksunandh 滑块节奏改装）；Round 6 新增文件防騙（PDF/DOCX/TXT 等本机分段扫描，可选 pypdf BSD-3-Clause，未安装时 PDF 停用）、防騙指南 8 節与悬停目录、虚拟示范文件真检查；影片底部 StatCard 代码与上传按钮无关，未抄用或加入假统计；Round 7 改為動效預設開啟＋頁内「動效」開關，新增頁面切換 ghost、導覽底線/示例勾（Galaxy AIVIIID）/Switch 回彈/上傳勾號/結果圖示/icon hover 等動效；頁首換原創「香江明珠」Logo（`brand/` 向量、PNG、lockup、README；原創可商用、非 emoji/現成品牌）；OS reduce 不再自動關（文檔明示，可手動關）；Galaxy Cksunandh + AIVIIID（MIT）；Round 8（2026-12-30，D 验收复测 #2）修正 PDF 40 页上限静默截断：`document` 加 `pages_scanned`/`pages_skipped`/`page_truncated`/`failed_pages`/`partial`/`notices`，结果卡上方「文件未全部檢查」警示（未检查页/字 + 只代表已读部分），高风险仍保留，恰好 40 页不误报，超 20,000 字同样警示；`tests/fixtures/risk_page.pdf` 原創虛構測試頁；静态测试 21 项（20 通过、1 Skip）；详见 `docs/动效说明.txt`、`docs/Taste×Impeccable自检记录.txt`、`docs/功能检查与测试报告.txt`）；Demo 由其他组员录制/整理（用户 2026-12-30 确认），C 不再跟进视频文件；本仓库当前副本仍为 12/29 主线 v0.3，需由 D/组员同步最终版后才作整包验收。
