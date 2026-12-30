# 项目日志

| 日期 | 记录 | 状态 |
|---|---|---|
| 2026-12-11 | 讨论四人 HKU 团队的 AI Agent 选题，早期方向为广义反诈／信息核验。 | 历史 |
| 2026-12-14 | 继续讨论反诈产品定位。 | 历史 |
| 2026-12-15 | 将范围收窄为只做长者反诈。 | 已确认 |
| 2026-12-15 | 用户提供 Gemini Vibe Coding 方案。 | 已归档 |
| 2026-12-15 | 确认四人姓名：成景行、银子行、毛楚涵、罗培铭。 | 已记录，正式字形待确认 |
| 2026-12-15 | 提出四人模块分工与冲刺计划。 | 建议版 |
| 2026-12-15 | 生成 PDF V1.0。 | 已生成 |
| 2026-12-15 | 查阅数码港官方赛事页面并整理竞赛要求。 | 已完成核查 |
| 2026-12-15 | 创建 Codex 项目交接包。 | 本文件包生成时记录 |
| 2026-12-15 | 交接资料迁入本地工作区，初始化 Git、Python 虚拟环境和 Streamlit 基础页面。 | 本地文件与配置；远程仓库及 MVP 功能尚未建立 |
| 2026-12-15 | 创建私有 GitHub 仓库 `tristanluo224/zhifu-xiangjiang`，关联本地项目。 | 仓库已创建；团队访问权限待配置 |
| 2026-12-15 | 仓库所有者发送 3 项协作者邀请。 | GitHub 页面显示邀请待接受 |
| 2026-12-15 | 用户提供团队 CLYM 报名确认内容，参赛编号 `OC-SS-1095`，赛道为公开赛道学生组。 | 对话中粘贴的确认内容；算力申请附件和状态待确认 |
| 2026-12-16 | 阅读用户提供的参赛简报、参赛手册和团队平台指南，记录算力优惠及作品提交要求。 | 三份用户提供的 PDF；算力申请状态和具体资源能力待确认 |
| 2026-12-18 | Codex 协助整理 V1.1 分工、接口草案和提交模板，配置 GitHub 看板及里程碑。 | [任务 #1–8](https://github.com/tristanluo224/zhifu-xiangjiang/issues) · [看板](https://github.com/users/tristanluo224/projects/1) · 接口待确认 |
| 2026-12-19 | D 准备首轮接口确认与验收表，核对当前协作者；A/B/C 首轮交付与接口确认、成员访问和报名信息私下核对仍待确认。 | [首轮确认记录](15_FIRST_ROUND_CONFIRMATION.md) |
| 2026-12-19 | D 补充 E2E 验收计划与最终提交清单初稿；15:57 复查仍无 A/B/C 交付或评论。 | [E2E 验收](../tests/e2e/README.md) · [提交清单](../deliverables/SUBMISSION_CHECKLIST.md) |
| 2026-12-19 | D 提前准备系统架构与信任边界说明、2–3 分钟 Demo 脚本初稿；仍待 A/B/C 首轮交付。 | [系统架构](16_ARCHITECTURE.md) · [Demo 脚本](../deliverables/DEMO_SCRIPT.md) |
| 2026-12-19 | D 提前准备提案 PPT 初稿 v0.1（DRAFT）；产品截图、测试数据、正式姓名与账号信息待补。 | [PPTX](../deliverables/proposal_draft_v0.1.pptx) · [PDF 预览](../deliverables/proposal_draft_v0.1.pdf) |

后续每次有实质进展，请追加一行，注明证据（PR、commit、邮件回执、测试报告或官方来源）。

## 2026-12-19 · D 基线复核

以 `221872c` 为基线，Codex 辅助完成[工程预检](../deliverables/TEST_REPORT.md)、[文案与提案审校](17_COPY_REVIEW.md)、[资源登记](../deliverables/RESOURCES.md)与[提交邮件草稿](../deliverables/SUBMISSION_EMAIL.md)。九项产品验收尚未执行，接口未冻结，未发送邮件。

## 2026-12-20 · C 模块首轮验收

`MaoChuhanJerry` 的 [PR #13](https://github.com/tristanluo224/zhifu-xiangjiang/pull/13) 已合并为 `2effa69`。D 通过 Codex 复核代码、浏览器和固定样例，更新[首页检查](../tests/e2e/smoke_home.py)与[验收记录](../deliverables/TEST_REPORT.md)。仓库权限已核实，看板权限未改。

## 2026-12-23　D 复核 A 模块

D 使用 Codex 编写[跨模块检查](../tests/e2e/check_agent_ui.py)，独立复现 `7e06091` 的两处编译错误。临时副本仅调整导入位置后发现超时等待和信息不足误判，详见[实测记录](../deliverables/TEST_REPORT.md)。验收未通过，未变更 A、B、C 文件。

## 2026-12-25　D 离线回归（Codex 辅助）

主线已合入 #16 和 #17，A 的三个旧问题复测通过。无密钥调用 B 的离线工具已在 [PR #18](https://github.com/tristanluo224/zhifu-xiangjiang/pull/18) 验证，工具故障时仍有漏报。C 仍使用固定样例，暂缓冻结。[复现与结果](../deliverables/TEST_REPORT.md)。

## 2026-12-25　D 提案与排练材料

发布排练版 v0.2，保留旧版。第 5 页分开呈现两条路径。已从本机候选版本复现三项离线查询。字幕按 150 秒预排，尚未录音、剪辑或提交。

## 2026-12-28　合并与排练版 v0.3

主线 ec52071 已合入 #18、#20、#19。自定义文字可直接触发本地脱敏和离线工具，风险结论由 Mock 规则生成。邮政示例的故障漏报已修复。5 条证据预期待复核，暂未冻结。D 更新 PowerPoint、架构图、演示及回归记录。正式录影未交付。

## 2026-12-29　C 模块 round 2、姓名确认与材料补齐

- C 模块 PR #21 在 `e6075dc` 追加：转帐 caution 安全网、家人守护卡、18 项 C 测试、三张截图与 README；P0 根因仍在 A。
- 毛楚涵本人于 2026-12-29 确认姓名写法；仓库文本、三版提案 PPTX/PDF 及新增材料中的旧误写姓名已全部更正为 `毛楚涵`，并补记姓名确认状态。
- C 的材料补齐：一页 PPT 素材（`deliverables/C_模块一页素材_毛楚涵.pptx` / `.pdf`）与个人职责 PDF；Demo 录制/剪辑仍未开始。
- C 的 Apple 式静态原型与设计/审查文档以 `design/apple-prototype/` 归档（PR #22，设计稿，非主线）；主线仍为 Streamlit。是否采用由 D/团队决定。
- 静态原型补充 Motion 12.23.26（MIT，内联）与 Cksunandh / Uiverse Galaxy Toggle Switch（MIT）改装动效：按压波纹、错峰进入、字号选中片滑动、字号按钮明显回弹（0.88→1.12→1，500ms）；`prefers-reduced-motion` 下只留短淡入；Edge 159 复测通过。
- 按 Taste Skill 2.6 × Impeccable 自检，静态原型补上家人守護卡预览/下载（只含风险提示/下一步/热线，不含原文/个资/链接/证据；用户自行下载、不自动发送）；静态测试 21 项（20 通过、1 Skip）；`look.mjs --kind dashboard --full` 五宽度无 findings；Taste 记录见设计目录 `docs/Taste×Impeccable自检记录.txt`。
- Round 6（静态原型，PR #22）：按用户提供的 592×1280 影片复刻可见的上传/读取动效（文件图示落入、提示脉冲、拖近「放開即可讀取文件」、档名/进度、100% 已讀取）；新增文件防騙扫描（PDF/DOCX/TXT/MD/CSV/JSON，≤5MB、约 20,000 字、1,800 字分段、最高风险段落、不返回/不存原文；PDF 用可选 pypdf，未安装时停用；DOCX 用标准库）；新增「防騙指南」8 節与桌面悬停/手机展开目录；「用虛構示範文件試一次」会真跑检查；减少动效增加「按此播放」明确 opt-in；修掉 reduced 提示误显示、guide id 重名、320 导航溢出、spacing warning。影片底部代码是 StatCard（framer-motion/lucide），与上传按钮无关，未抄用或加假统计。静态测试 21 项；C 18/18、D 5/8/7 不变；C 主線代码未改。
- 2026-12-30：修 PR #21 caution 語音不一致——換號催轉帳案例畫面顯示「轉帳前請先核實」，但粵語短提示仍是 A 低風險的「暫時睇唔到明顯風險…」。C 在 `ui/texts.py` 加 `CAUTION_VOICE`（「先唔好過數，用原本嘅電話號碼搵返屋企人。」），`formats.voice_text(result, caution=True)` 與 `render._voice(..., caution=caution)` 在 caution 時改用該短句；A 原判、caution 卡與不觸發守護人的行為不變；無 caution 時仍讀 A `voice_text`。測試加在既有 caution 用例（C 仍 18/18）；重拍 `ui/screenshots/mock_caution.png`；`ui/README.md`、`deliverables/RESOURCES.md`、PR #21 說明同步。此修正與第三版靜態版一致；PPT/Demo 腳本由用戶按第三版更新。
- 2026-12-30 交付前功能复检（用户通知 Demo 已录）：PR #21 head `4823cf3`、OPEN/MERGEABLE/CLEAN；C 18/18、D 5/8/7、B 18/18、A 去掉 `-X utf8` 后 16/16、`pip check` OK、`demo_offline` HIGH→NO_OBVIOUS_RISK→HIGH；C 浏览器复测 caution（新語音、A 原判、無守護人、守護卡 841 B 無原文/URL）、正常自訂（保留 A voice_text）、空白驗證；在線 TTS 以 `CAUTION_VOICE` 成功（30,384 B）；靜態版 21 項與 Edge 重測（示範上傳、指南目錄、動效開關）通過。更新 `C_模块一页素材_毛楚涵.pptx/.pdf` 至 `4823cf3`、補 caution 語音與 12/30 日期；重拍 `mock_caution.png`。**待外部/確認**：工作區未找到 12/30 錄好的 Demo 影片；`DEMO_SCRIPT.md`（12/29 v0.3）、`proposal_draft_v0.3`（12/28 ec52071）、`SUBMISSION_CHECKLIST`（待錄製）、`TEST_REPORT`（C 14/70）仍是舊版（D/共用材料，C 未覆寫）；`毛楚涵-C模块职责与完成情况-2026-12-29.pdf` 仍為 12/29 快照（e6075dc、Demo 未錄），需重生成或附補遺；A P0、B 簡體/5 條證據、真機/讀屏/長者測試仍未收口。
- 2026-12-30 D 验收复测两项：① C PR #21 caution 语音不一致已修（`4823cf3`；C 18/18；C 一页/截图/README/RESOURCES 同步；PR #21 说明已回）。② 静态版 PDF 只读前 40 页未提示：`document_scan` 加 `pages_scanned/pages_skipped/page_truncated/failed_pages/partial/notices`，结果卡上方「文件未全部檢查」警示（未检查页/字 + 只代表已检查部分），高風險保留、恰好 40 頁不誤報、超 20,000 字同樣警示；`tests/fixtures/risk_page.pdf`；测试仍 21 项；Chrome 复测 40/41 页风险在第 40/41 页与超字数；发群包重建；設計分支 PR #22 同步；C 代碼未受影響。Demo 由其他組員處理，C 不再跟進。
- Round 7（静态原型，PR #22）：按用户要求默认开启动效并在顶部加「動效」开关（`zfxj-motion`、`html.motion-off`）；系统 reduce 不再自动关（帮助/文档明示取舍）；页面切换加入旧页 ghost 淡出/位移 + 新页反向错峰；导览底线、示例勾（Galaxy AIVIIID）、Switch 轨道回弹、上传勾号描画、结果/守护/空态图标、icon hover 等同类动效；页首换原创「香江明珠」Logo（`brand/`；非 emoji/现成品牌；可商用说明）；C 主線代码未改，静态测试仍 21 项（20 通过、1 Skip）；C 18/18、D 5/8/7 不变。
