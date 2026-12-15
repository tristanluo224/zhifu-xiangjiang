# 智赋香江｜长者反诈 AI 助手

> Codex 项目交接包｜基准日期：2026-12-15｜版本：Handoff 1.0

## 这是什么

这是把此前 ChatGPT 对话、Gemini 方案讨论、四人分工、MVP 架构、竞赛信息和当前任务状态整理成的项目上下文包，供 Codex 在项目仓库中持续协作。

项目现有交接资料和一个用于验证环境的 Streamlit 基础页面。反诈分析、模型接入和其他 MVP 功能尚未实现或测试，不要把计划中的功能误认为已经完成。

## 本地开发环境

本机已验证 Python 3.13、Git 和 Streamlit。Windows PowerShell 下在项目根目录执行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

在浏览器打开终端显示的本地地址，按 `Ctrl+C` 停止服务。页面目前仅用于检查环境，不能分析消息。Streamlit 默认只监听本机。

`.env.example` 记录预留的模型配置，当前页面不会读取这些配置，也没有接入任何模型。将来需要本地密钥时，可复制为 `.env` 并填写。`.env` 和虚拟环境已加入 `.gitignore`，不要将密钥写入示例文件或提交到 Git。

本地 Git 仓库已关联私有 GitHub 仓库 `tristanluo224/zhifu-xiangjiang`，默认开发分支为 `main`。现有资料的状态记录在 `docs/00_PROJECT_STATUS.md`，需要团队确认的事项记录在 `docs/08_DECISIONS_AND_OPEN_ITEMS.md`。

## 5 分钟开始

1. 阅读项目状态、需求草案和技术草案，确认当前进度与未决事项。
2. 按上面的说明启动本地基础页面。
3. 团队确认仓库协作方式、职责及技术选择。
4. 按 `docs/05_TASKS.md` 的顺序逐项推进。

## 重要文件

- `AGENTS.md`：Codex 在本仓库中应遵守的项目规则。
- `CODEX_HANDOFF_PROMPT.md`：第一次交接给 Codex 的启动指令。
- `docs/00_PROJECT_STATUS.md`：当前已知进度和未完成事项。
- `docs/01_PROJECT_BRIEF.md`：项目定位与目标。
- `docs/02_PRD_DRAFT.md`：产品需求草案。
- `docs/03_TECH_SPEC_DRAFT.md`：技术规格草案。
- `docs/04_TEAM.md`：四人分工。
- `docs/05_TASKS.md`：工作清单与里程碑。
- `docs/06_CONTEST.md`：官方竞赛规则与待确认事项。
- `docs/07_GEMINI_PROPOSAL_ARCHIVE.md`：用户提供的 Gemini 原方案摘要及取舍。
- `docs/08_DECISIONS_AND_OPEN_ITEMS.md`：决策记录和未决问题。
- `docs/09_PRIVACY_AND_SAFETY.md`：隐私、安全与反诈产品边界。
- `docs/10_TEST_PLAN.md`：测试计划。
- `docs/11_DEMO_AND_PPT_PLAN.md`：演示与计划书结构。
- `docs/12_PROJECT_HISTORY.md`：项目方向演变。
- `docs/13_SOURCE_REGISTER.md`：来源登记。
- `attachments/四人分工与完整执行计划_V1.0.pdf`：此前生成的 7 页 PDF。

## 当前结论速览

- 项目方向已收窄为：**只做香港长者反诈**。
- 团队四人：成景行、银子行、冒出男、罗培铭。
- 分工是目前提出的建议版，尚需成员确认；姓名按用户原文保留，正式字形请成员确认。
- 用户本人没有 Gemini API；其他成员是否有可用模型 API 未知。
- 模型供应商尚未最终确定；此前提到的 Qwen/百炼只是候选建议，未完成实际验证。
- 当前偏向 Python + Streamlit + JSON 的轻量 MVP，不把 React/FastAPI/SSE 当作既定要求。
- 官方赛事页面显示报名截止日为 2027-01-03；团队内部目标仍建议 2027-01-02 前完成提交。
- 用户提供的报名确认内容显示，团队 CLYM 已报名公开赛道学生组，参赛编号为 `OC-SS-1095`。
- 尚无证据证明已完成算力申请、API 接入、MVP 功能开发、案例库、PPT 或 Demo。

## 日期和状态约定

- `[x]` 仅用于已由对话或实际文件确认完成的事项。
- `[ ]` 表示未完成或没有证据证明完成。
- `待确认` 不等于已经发生。
- 官方信息以 `docs/06_CONTEST.md` 和 `docs/13_SOURCE_REGISTER.md` 中的官方来源为准。
