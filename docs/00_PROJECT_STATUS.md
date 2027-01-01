# 项目当前状态

**更新日期**　2027-01-01（香港时间）

**当前进度**　已完成 Round Check #2 终稿同步、PR #23 合并（模块 B HTTP 200 核验与繁简粤语修复）与 **Optional #1 公网部署**：21 页正式提案 **[OC-SS-1095_CLYM_Proposal.pptx](../deliverables/OC-SS-1095_CLYM_Proposal.pptx)** 已入库并完成数据精准对齐（零排版改动修复两处叠字/孤字）；扩充香港官方案例库至 **8 条**（新增证监会虚假投资群组 `HK-SCAM-0007`、WhatsApp 骑劫／AI 仿声 `HK-SCAM-0008`）、官方域名表至 **12 条**、公开热线白名单至 **12 条**；隐私引擎支持 WhatsApp 6 位转移码遮盖；主线回填「深色護眼模式」；Apple 高保真原型新增 **DOCX 隐藏外部钓鱼超链接检测**；`scripts/run_all_checks.py` 9 大测试套件 100% 通过（主线 86/86、离线回归 21/21 零差异、Apple 原型 **24/24 零 Skip**）。已上线 **Optional #1 免登录在线演示**（https://zhifu-xiangjiang-clym.streamlit.app ）并同步共享公开仓库（https://github.com/henryyin14/zhifu-xiangjiang-demo ）。见[验收报告](../deliverables/TEST_REPORT.md)及[技术佐证报告](../deliverables/OC-SS-1095_Technical_Report.pdf)。

## 本地迁移与基础配置（2026-12-15）

- [x] 交接包中的 21 个文件已迁入工作区，迁入后与压缩包内容逐项核对。
- [x] 初始化本地 Git 仓库并建立首次提交，配置 Python 虚拟环境与 Streamlit 基础页面。
- [x] 添加依赖清单、模型配置示例和忽略本地密钥的 Git 配置。
- [x] 已创建私有 GitHub 仓库 `tristanluo224/zhifu-xiangjiang`，并关联本地仓库。
- [x] 已向 3 个 GitHub 账号发送仓库协作者邀请。
- [x] 12/20 已核实三名协作者均有仓库写权限。看板权限独立，本次未变更。
- [x] 已按 V1.1 整理[模块任务](05_TASKS.md)和[接口草案](../SPEC.md)，尚待团队确认。
- [x] [长者端](../ui/README.md)可展示四种固定结果，无法分析任意输入。

## 首轮对齐（2026-12-19）

- [x] D 已准备首轮接口确认与交付验收表：[docs/15_FIRST_ROUND_CONFIRMATION.md](15_FIRST_ROUND_CONFIRMATION.md)。
- [x] D 已准备 E2E 验收计划与最终提交清单初稿：[tests/e2e/README.md](../tests/e2e/README.md) · [deliverables/SUBMISSION_CHECKLIST.md](../deliverables/SUBMISSION_CHECKLIST.md)。
- [x] D 已准备系统架构与信任边界说明、Demo 脚本初稿：[docs/16_ARCHITECTURE.md](16_ARCHITECTURE.md) · [deliverables/DEMO_SCRIPT.md](../deliverables/DEMO_SCRIPT.md)；均为设计 / 计划，不代表功能已实现。
- [x] D 提前准备提案 PPT 初稿 v0.1：[PPTX](../deliverables/proposal_draft_v0.1.pptx) · [PDF 预览](../deliverables/proposal_draft_v0.1.pdf)；真实截图、测试数据、正式姓名与账号信息待补，不能直接提交。
- [ ] A、B 已交付首版，接口冻结仍待团队确认。
- [x] C 的首轮验收见[实测报告](../deliverables/TEST_REPORT.md)。
- [ ] 报名信息私下核对待报名联系人完成；仓库不上传原件。

## 已确认

- [x] 用户决定把项目范围收窄为「只做长者反诈」。
- [x] 团队由四名 HKU 学生组成；成员姓名按用户提供原文记录。
- [x] 已提出四人职责分工建议。
- [x] 已生成《智赋香江｜长者反诈 AI 助手：四人分工与完整执行计划 V1.0》PDF，并随本交接包附上。
- [x] 已查阅数码港官方赛事页面：团队最多 5 人；开放赛道设学生组；官方活动页面列出的报名截止日为 2027-01-03；要求先在线报名取得申请编号，再邮件提交提案和 Demo。
- [x] 用户本人明确表示没有 Gemini API。
- [x] 用户提供的报名确认内容显示，团队 CLYM 已成功报名公开赛道学生组，参赛编号为 `OC-SS-1095`。
- [x] 已阅读用户提供的赛事简报、参赛手册和团队平台使用指南。团队算力优惠活动需支付 US$1，资格及实际资源条件仍需核实。

## 尚未确认／没有完成证据

- [ ] 算力申请表是否另有截止时间、团队账号是否已获资格确认，以及具体模型能力、价格和数据条款。已查看申请表，页面未显示截止时间。
- [ ] 是否已提交算力资源申请。
- [ ] 四位成员是否都能使用 VS Code 和 GitHub。
- [ ] 其他成员是否拥有可用模型 API。
- [ ] 模型供应商、型号、部署区域和付费方式。
- [ ] PRD、SPEC 是否经四人确认并冻结。
- [ ] scam_db.json 已入库，案例出处仍需逐条复核。
- [x] 文字界面已接通离线工具，云模型未验证。
- [ ] 已测试部分虚构标识符的遮盖，真实场景覆盖范围未验证。
- [x] D 已完成[工程预检和基线报告](../deliverables/TEST_REPORT.md)，补充[文案与提案审校](17_COPY_REVIEW.md)、[贡献记录](../deliverables/RESOURCES.md)与[提交邮件草稿](../deliverables/SUBMISSION_EMAIL.md)。
- [ ] 提案 v0.3 与字幕已预检，仍需正式录影、逐人核对贡献和提案定稿。
- [ ] 是否完成最终提交。

## 当前建议基线（不是已完成事实）

- 产品：香港长者反诈 AI 助手。
- 主流程：文字输入 → 本地脱敏 → 网址／案例库／官方来源取证 → 风险说明 → 粤语语音提醒 → 模拟守护人看板。
- 技术倾向：Python + Streamlit + JSON + 模块化工具函数。
- 模型 API：供应商未定；用户没有 Gemini API；任何候选都要先验证。
- 内部提交目标：2027-01-02；官方页面列出的截止日期为 2027-01-03。
- 目标：先完成稳定 MVP，不为展示而堆砌未经验证的 Agent 功能。

## 当前最重要的 5 件事

1. 确认是否已申请算力、是否收到活动账号邮件，并核实申请表期限及具体资源条件。
2. 确认四人分工及成员姓名正式写法。
3. 先复测 A 的编译、超时和信息不足回退，再核验 B 的真实工具与 C 的输入上限。
4. 完成 PRD、SPEC 和统一 JSON 接口。
5. 对至少一个候选模型 API 做 smoke test；在此之前先用 Mock 数据开发前端。
