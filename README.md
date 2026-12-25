# 智赋香江｜长者反诈 AI 助手

CLYM · 香港 AI Agent Challenge · 公开赛道学生组

我们希望让香港长者收到可疑短信时，能看懂哪里可疑、依据是什么、下一步怎样核实。

**当前进度**　长者端支持四条固定示例。可离线展示风险提示、证据、行动建议与模拟守护人卡片。请勿粘贴真实消息。当前没有接入 Agent、脱敏或真实查询。

[协作看板](https://github.com/users/tristanluo224/projects/1) · [全部任务](https://github.com/tristanluo224/zhifu-xiangjiang/issues) · [里程碑](https://github.com/tristanluo224/zhifu-xiangjiang/milestones) · [一页接口草案](SPEC.md) · [如何提交改动](CONTRIBUTING.md)

## 12 月 25 日排练材料

[提案](deliverables/proposal_draft_v0.2.pptx) · [预览](deliverables/proposal_draft_v0.2.pdf) · [架构图](deliverables/architecture_v0.2.png) · [录屏脚本](deliverables/DEMO_SCRIPT.md) · [字幕](deliverables/demo_zh-HK.srt) · [答辩速查](deliverables/DEFENSE.md)

## 12 月 25 日联调状态

主线已合入 #16 和 #17，A 的三个旧问题复测通过。无密钥调用 B 的离线工具已在 [PR #18](https://github.com/tristanluo224/zhifu-xiangjiang/pull/18) 验证，工具故障时仍有漏报。C 仍使用固定样例，暂缓冻结。见[验收报告](deliverables/TEST_REPORT.md)。

按 V1.1 建议分工。点开自己的任务，在评论中确认认领，交付时附上复现方式。看板权限独立，打不开时可直接使用 Issues。

| 模块 | 建议负责人 | 首轮交付与验收 |
|---|---|---|
| A · 风险推理与隐私 | 成景行 | [#1 无密钥从命令行输出合法的 Mock 风险 JSON](https://github.com/tristanluo224/zhifu-xiangjiang/issues/1) |
| B · 案例与工具 | 尹子航 | [#2 三条案例、五条官方来源及三个工具示例](https://github.com/tristanluo224/zhifu-xiangjiang/issues/2) |
| C · 长者交互与语音 | 冒出男 | [#3 固定示例已验收，待接入 A 的结果](https://github.com/tristanluo224/zhifu-xiangjiang/issues/3) |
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
.\.venv\Scripts\python.exe -m streamlit run app.py
```

在浏览器打开终端显示的本地地址，按 `Ctrl+C` 停止服务。Streamlit 默认只监听本机。

### 第一次演示

1. 保留默认邮政示例，点击「開始檢查」。查看行动提示、模拟证据、三项「未執行」和模拟守护人卡片。
2. 切换到正常通知，再点检查。卡片应消失。也可以选择需核实与无法判断两种场景。
3. 改写示例后重试。页面只提示尚未接入分析引擎，不会给新消息套用原结论。

[高风险截图](ui/screenshots/mock_high.png) · [正常通知截图](ui/screenshots/mock_normal.png) · [验收与联调](tests/e2e/README.md)

文字演示无需联网或密钥。根依赖不含 `edge-tts`。若另装 [语音依赖](voice/requirements.txt)，点击播放会向外部服务发送固定粤语短提示。纯离线演示保留文字提示，不启用联网语音。

`.env.example` 记录预留的模型配置，当前页面不会读取这些配置，也没有接入任何模型。将来需要本地密钥时，可复制为 `.env` 并填写。`.env` 和虚拟环境已加入 `.gitignore`，不要将密钥写入示例文件或提交到 Git。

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
