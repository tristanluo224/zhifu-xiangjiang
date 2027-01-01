# 最终提交清单（D）

**日期：2027-01-01（Round Check #2 終稿，已合入 `feature/b-sprint-reconcile`）**  
**状态**　已完成全鏈路安全強化、Optional #1 線上演示上線與 21 頁正式提案 [OC-SS-1095_CLYM_Proposal.pptx](OC-SS-1095_CLYM_Proposal.pptx) 數據對齊（9 大測試套件全過、21/21 零差異回歸、Apple 原型 **24/24 零 Skip**、Optional #3/#4 正式 PDF 就緒、V5 示範影片已成片）；填入 V5 影片公開連結即可寄出！

**来源：**[赛事记录](../docs/06_CONTEST.md) · [演示与计划书结构](../docs/11_DEMO_AND_PPT_PLAN.md) · [任务清单](../docs/05_TASKS.md) · [待确认事项](../docs/08_DECISIONS_AND_OPEN_ITEMS.md)

## 1. 官方提交信息

| 项目 | 现有记录 | 备注 |
|---|---|---|
| 团队 | `CLYM` | 已报名；公开赛道—学生组（见[赛事记录](../docs/06_CONTEST.md)） |
| 参赛编号 | `OC-SS-1095` | 邮件主题需使用；提交前以报名确认邮件为准 |
| 提交邮箱 | `aiagent_contest@cyberport.hk` | 见赛事记录 |
| 邮件主题 | [按英文赛事页准备的邮件草稿](SUBMISSION_EMAIL.md) | 未发送，提交前复核最新通知 |
| 官方截止 | 2027-01-03 23:59（时区未确认） | 内部目标 2027-01-02（见待确认事项） |
| 当前提交状态 | **尚未提交** | 本清单不代替提交动作 |

## 2. 必须提交的材料

| 材料 | 要求 | 当前状态 | 负责人 |
|---|---|---|---|
| 项目计划书 / 提案 | 手册要求 PPT；简报接受 PPT / PDF；建议不超过 10 页、10 MB；中文或英文 | 排练版 v0.3，10 页，含原型截图及离线对照（[PPTX](proposal_draft_v0.3.pptx) / [PDF](proposal_draft_v0.3.pdf)） | 罗培铭 |
| Demo | 视频或可访问的在线链接；简报未限定视频时长，内部按 2–3 分钟准备；必须区分 Mock 与真实能力 | 脚本与[字幕](demo_zh-HK.srt)已备，待录制 | 毛楚涵录制，罗培铭脚本 / 验收 |

### 计划书必须覆盖的四个板块

1. 项目信息：项目名称、简介、团队组成和核心分工。
2. 行业痛点与业务挑战：问题、场景、目标用户、流程和典型案例。
3. 技术解决方案：Agent 架构、核心工作流、工具调用、交互设计与创新点。
4. 预期成果与价值：预期影响、业务 / 社会价值、可量化成效和落地路径。

## 3. 内部提交包

| 材料 | 负责人 | 当前状态 | 说明 |
|---|---|---|---|
| `README.md` / 运行说明 | 罗培铭 | 已覆盖自定义文字与可选语音 | 随 MVP 完成后更新 |
| 代码仓库 | 罗培铭 | 已建私有仓库；已接通自定义文字与离线工具 | 可供评审查看；注意访问权限 |
| 测试报告 | 罗培铭 | [离线回归已执行](TEST_REPORT.md) | 故障及文字联调通过，5 条证据预期待确认 |
| 原创性与资源使用声明 | 罗培铭 | [已整理现有证据](RESOURCES.md) | 由各成员复核实际贡献和第三方使用情况 |
| 架构图 | 罗培铭 | [实测路径图](architecture_v0.3.png)已导出 | 见[系统架构](../docs/16_ARCHITECTURE.md)及提案第 5 页 |
| 来源登记 | 尹子航 | 已完成（2027-01-01 核查：8 条案例、12 条官方域名与 12 条公开热线均已登记，其中原 6 条/10 域名已完成 HTTP 200 核验） | 案例和官方来源须可追溯 |
| Demo 脚本 | 罗培铭 | v0.3 | 见 [2–3 分钟演示脚本](DEMO_SCRIPT.md)；已更新截图及字幕，待正式录制 |
| Demo 视频 | 毛楚涵录制 / 剪辑；罗培铭验收 | 未开始 | 使用虚构数据，明确 Mock 与模拟通知 |
| PPT | 罗培铭汇总 | 排练版 v0.3 | 提交前复核姓名及最新实测数据 |
| 备用 Mock 演示 | A、C | 已接通 A 和 B | 三次页面提交通过，外部语音未验证 |

## 4. 官方鼓勵的補充材料（Optional，Handbook p.19 逐項標註）

| Optional 編號 | 官方類別 | 本倉庫對應檔案 | 狀態 |
|---|---|---|---|
| **Optional #1** | Agent workflow link | 線上演示：https://zhifu-xiangjiang-clym.streamlit.app （主線 Streamlit，免登入）；共享公開倉庫：https://github.com/henryyin14/zhifu-xiangjiang-demo （內含**正式版高保真前端** `design/apple-prototype/`，包括更多功能如本機 PDF/DOCX/TXT 掃描與 8 節防騙指南、更多動效與開關、以及深色模式） | ✅ 已上線並完成無登入公網核驗 |
| **Optional #2** | Past Project Experience | 視隊友履歷選交（非必需） | ⚪ 選交 |
| **Optional #3** | **Originality & Resource Disclosure** | **[OC-SS-1095_Originality_and_Resource_Disclosure.pdf](OC-SS-1095_Originality_and_Resource_Disclosure.pdf)**（源稿：[RESOURCES.md](RESOURCES.md)） | ✅ **已標註定稿，可直接提交** |
| **Optional #4** | **Technical Supporting Materials** | **[OC-SS-1095_Technical_Report.pdf](OC-SS-1095_Technical_Report.pdf)** · [TEST_REPORT.md](TEST_REPORT.md) · [architecture_v0.4.png](architecture_v0.4.png) · 一鍵離線門禁 [scripts/run_all_checks.py](../scripts/run_all_checks.py) | ✅ **已標註定稿，9/9 套件通過，可直接驗收** |

## 5. 提交前检查

- [ ] 报名编号、团队名称、四人正式姓名、组别 / 赛道、学生证明已私下核对；仓库不存原件。
- [ ] 提案包含四个必需板块；页数和大小符合要求；中文或英文清楚；无夸大或未验证结论。
- [ ] Demo 链接可打开；视频或在线演示能重复；Mock、失败和模拟通知均有明确标识。
- [ ] 代码仓库和 README 可复现；没有密钥、原始短信、报名邮件、证件或截图。
- [ ] 案例、官方来源和测试结果可追溯；没有编造来源或测试结果。
- [ ] 算力申请、模型 API、价格和数据处理条款已确认或已记录为未定。
- [ ] 邮件收件人、主题、附件 / 链接已复核；提交后保存邮件和回执。
- [x] 12/22 功能冻结、12/28 PPT / Demo 初稿、1/2 内部提交目标已列入[里程碑](https://github.com/tristanluo224/zhifu-xiangjiang/milestones)。

## 6. 待确认 / 风险

- 提交邮件主题在官方中英文页面 / 确认邮件中的精确格式。
- 截止时间所用时区；入围通知时间与手册差异。
- 算力申请是否已提交、资格和资源条件。
- 模型供应商、API 费用和数据处理条款。
- 四人正式姓名写法与学生证明。
- 最终评审是否需要仓库访问权限；仓库保持私有时的交付方式。

以上事项见[待确认事项](../docs/08_DECISIONS_AND_OPEN_ITEMS.md)；官方信息以[赛事记录](../docs/06_CONTEST.md)和最新官方通知为准。
