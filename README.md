# 智赋香江｜长者反诈 AI 助手

CLYM · 香港 AI Agent Challenge · 公开赛道学生组

我们希望让香港长者收到可疑短信时，能看懂哪里可疑、依据是什么、下一步怎样核实。

**当前进度**　2027-01-01 Round Check #2 终稿就绪（已合并 PR #23 `feature/b-sprint-reconcile` 与 **Optional #1 公网部署**）：已纳入 21 页正式提案 **[OC-SS-1095_CLYM_Proposal.pptx](deliverables/OC-SS-1095_CLYM_Proposal.pptx)**（零排版改动完成数据精准同步与两处叠字修复）；香港官方案例库扩充至 **8 条**（含 `HK-SCAM-0005/0006` HTTP 200 核验溯源、证监会投资群组 `HK-SCAM-0007` 与 WhatsApp 骑劫／AI 仿声 `HK-SCAM-0008`）、官方域名表扩至 **12 条**、公开热线白名单扩至 **12 条**；高保真原型新增 **DOCX 隐藏外部钓鱼超链接检测**，主线回填「深色護眼模式」（响应 2 位长辈定性初测反馈），隐私引擎新增 WhatsApp 6 位转移码遮盖；9 大离线测试套件全数通过（主线 86/86、离线回归 21/21 零差异、Apple 原型 **24/24 零 Skip**）。**Optional #1 线上可交互演示（免登录）**：https://zhifu-xiangjiang-clym.streamlit.app ｜ **共享公开仓库（含完整高保真前端 `design/apple-prototype/`）**：https://github.com/henryyin14/zhifu-xiangjiang-demo。

[协作看板](https://github.com/users/tristanluo224/projects/1) · [全部任务](https://github.com/tristanluo224/zhifu-xiangjiang/issues) · [里程碑](https://github.com/tristanluo224/zhifu-xiangjiang/milestones) · [一页接口草案](SPEC.md) · [如何提交改动](CONTRIBUTING.md)

## 12 月 28 日排练材料

[提案](deliverables/proposal_draft_v0.3.pptx) · [预览](deliverables/proposal_draft_v0.3.pdf) · [架构图](deliverables/architecture_v0.3.png) · [录屏脚本](deliverables/DEMO_SCRIPT.md) · [字幕](deliverables/demo_zh-HK.srt) · [答辩速查](deliverables/DEFENSE.md)

## 2027-01-01 初賽交付與 Optional 補充材料索引（可直接驗收）

| 賽事材料類別（Participant Handbook p.18–19） | 倉庫檔案 | 驗收與交付狀態 |
|---|---|---|
| **必交 1：Project Proposal（PPTX）** | **[OC-SS-1095_CLYM_Proposal.pptx](deliverables/OC-SS-1095_CLYM_Proposal.pptx)**（21 頁正式版，1.64 MB；同步說明見 [PROPOSAL_V04_HANDOFF.md](deliverables/PROPOSAL_V04_HANDOFF.md)） | ✅ **已完成 Round Check #2 數據與疊字修正，可直接提交** |
| **必交 2：Demo Video** | 本地已成片（V5 1080p 2m08s），提交郵件模板見 [SUBMISSION_EMAIL.md](deliverables/SUBMISSION_EMAIL.md) | [觀看 V5 Demo 影片](https://drive.google.com/file/d/1RsaLsU6S7_XqGo29fHEZSogvzRDvPDs6/view?usp=sharing) |
| **Optional #1：Agent Workflow Link（線上可交互演示）** | 線上演示：https://zhifu-xiangjiang-clym.streamlit.app · 共享公開倉庫：https://github.com/henryyin14/zhifu-xiangjiang-demo （內含**正式版高保真前端** `design/apple-prototype/`，含更多功能、更多動效與深色模式） | ✅ 已上線並完成無登入公網核驗 |
| **Optional #3：Originality & Resource Disclosure（原創與資源聲明）** | **[OC-SS-1095_Originality_and_Resource_Disclosure.pdf](deliverables/OC-SS-1095_Originality_and_Resource_Disclosure.pdf)**（源稿：[RESOURCES.md](deliverables/RESOURCES.md)） | ✅ 已同步 8 案例／12 域名／12 熱線，可直接提交 |
| **Optional #4：Technical Supporting Materials（技術佐證材料）** | **[OC-SS-1095_Technical_Report.pdf](deliverables/OC-SS-1095_Technical_Report.pdf)** · [TEST_REPORT.md](deliverables/TEST_REPORT.md) · 一鍵離線門禁 [scripts/run_all_checks.py](scripts/run_all_checks.py) | ✅ 已通過 9/9 套件、21/21 回歸與 **24/24 原型黑盒**，可直接驗收提交 |
| **答辯與提交複核** | [DEFENSE.md](deliverables/DEFENSE.md) · [SUBMISSION_CHECKLIST.md](deliverables/SUBMISSION_CHECKLIST.md) · [SUBMISSION_EMAIL.md](deliverables/SUBMISSION_EMAIL.md) | ✅ 已對齊 2027-01-01 最新實測狀態 |

## 12 月 28 日联调状态

见[验收报告](deliverables/TEST_REPORT.md)。请只用虚构输入，勿提交真实资料。

按 V1.1 建议分工。点开自己的任务，在评论中确认认领，交付时附上复现方式。看板权限独立，打不开时可直接使用 Issues。

| 模块 | 建议负责人 | 首轮交付与验收 |
|---|---|---|
| A · 风险推理与隐私 | 成景行 | [#1 无密钥从命令行输出合法的 Mock 风险 JSON](https://github.com/tristanluo224/zhifu-xiangjiang/issues/1) |
| B · 案例与工具 | 尹子航 | [#2 三条案例、五条官方来源及三个工具示例](https://github.com/tristanluo224/zhifu-xiangjiang/issues/2) |
| C · 长者交互与语音 | 毛楚涵 | [#3 已接入 A，支持自定义文字](https://github.com/tristanluo224/zhifu-xiangjiang/issues/3) |
| D · 产品与交付 | 罗培铭 | [#4 组织接口确认，核对交付清单](https://github.com/tristanluo224/zhifu-xiangjiang/issues/4) |

[12/22 联调冻结](https://github.com/tristanluo224/zhifu-xiangjiang/issues/5) → [12/25 回归测试](https://github.com/tristanluo224/zhifu-xiangjiang/issues/6) → [12/28 PPT 和 Demo](https://github.com/tristanluo224/zhifu-xiangjiang/issues/7) → [1/2 内部提交目标](https://github.com/tristanluo224/zhifu-xiangjiang/issues/8)

## 第一次运行

已有本地仓库可直接进入项目根目录。首次下载需要 GitHub 私有仓库访问权限。

```sh
git clone https://github.com/tristanluo224/zhifu-xiangjiang.git
cd zhifu-xiangjiang
```

## 本地开发环境

本机已验证 Python 3.13、Git 和 Streamlit。Windows PowerShell 下在项目根目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1
```

在浏览器打开终端显示的本地地址，按 `Ctrl+C` 停止服务。录制前确认服务只绑定本机。

### 第一次演示

1. 保留默认邮政示例，按「開始檢查」。确认高风险、案例 HK-SCAM-0002、三项工具完成与模拟提醒。
2. 切换到正常通知，再点检查。卡片应消失。也可以选择需核实与无法判断两种场景。
3. 改写为虚构内容，确认旧结果消失，重新点检查。

[高风险截图](ui/screenshots/mock_high.png) · [正常通知截图](ui/screenshots/mock_normal.png) · [转帐 caution 安全网截图](ui/screenshots/mock_caution.png) · [验收与联调](tests/e2e/README.md)

C round 2 + 初赛冲刺升级：主线 Streamlit 新增「可疑點放大鏡（不回显敏感个资）」「一步一步做可勾选行动清单」「特大字體开关」「中文脱敏计数回执」以及「家人守護卡」下载；A 模块已从根源修复粤语「换号＋急用钱＋转账＋唔好打」高危识别，C 侧 caution 保留为纵深二审安全网。详见 [ui/README](ui/README.md) 与一键验收脚本 [scripts/run_all_checks.py](scripts/run_all_checks.py)。

文字演示无需联网或密钥。根依赖不含 `edge-tts`。若另装 [语音依赖](voice/requirements.txt)，点击播放会向外部服务发送固定粤语短提示。纯离线演示保留文字提示，不启用联网语音。

页面通过后端读取模型配置。离线演示请使用无 .env 的干净副本，设置 MODEL_PROVIDER=mock。不要提交密钥。

macOS / Linux 可用以下命令启动。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

## 开发前先看

- [首轮接口确认与交付验收（D）](docs/15_FIRST_ROUND_CONFIRMATION.md) · [项目现状](docs/00_PROJECT_STATUS.md) · [产品定位](docs/01_PROJECT_BRIEF.md) · [需求](docs/02_PRD_DRAFT.md) · [技术规格](docs/03_TECH_SPEC_DRAFT.md)
- [模块边界](docs/04_TEAM.md) · [任务计划](docs/05_TASKS.md) · [决策记录](docs/08_DECISIONS_AND_OPEN_ITEMS.md) · [协作规则](AGENTS.md)
- [隐私与安全](docs/09_PRIVACY_AND_SAFETY.md) · [测试计划](docs/10_TEST_PLAN.md) · [演示与计划书](docs/11_DEMO_AND_PPT_PLAN.md)
- [赛事要求](docs/06_CONTEST.md) · [来源登记](docs/13_SOURCE_REGISTER.md) · [项目日志](docs/14_PROJECT_LOG.md) · [历史资料](docs/12_PROJECT_HISTORY.md)
- [端到端验收（D）](tests/e2e/README.md) · [最终提交清单（D）](deliverables/SUBMISSION_CHECKLIST.md)
- [文案与提案审校](docs/17_COPY_REVIEW.md) · [预检实测报告](deliverables/TEST_REPORT.md) · [资源与贡献](deliverables/RESOURCES.md) · [提交邮件草稿](deliverables/SUBMISSION_EMAIL.md)
- [系统架构与信任边界（D）](docs/16_ARCHITECTURE.md) · [Demo 脚本初稿（D）](deliverables/DEMO_SCRIPT.md)
- [提案 PPT 初稿 v0.1（DRAFT）](deliverables/proposal_draft_v0.1.pptx) · [PDF 预览](deliverables/proposal_draft_v0.1.pdf)

请勿提交密钥、原始短信、报名邮件或证件材料。P0 只做离线取证，不访问消息链接，不真实通知亲属。
