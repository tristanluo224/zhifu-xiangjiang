# 任务清单与里程碑

**计划基准：2026-12-18 · V1.1；内部提交目标：2027-01-02；官方截止：2027-01-03。**

## 已完成／已有证据

- [x] 项目范围收窄为香港长者反诈。
- [x] 四名成员姓名由用户提供。
- [x] 提出四人分工建议。
- [x] 生成四人分工与完整执行计划 PDF V1.0。
- [x] 查阅数码港官方赛事页面，确认 4 人团队在 5 人上限内，开放赛道设学生组，报名截止日列为 2027-01-03。

## 当前阶段：项目接管与准备

- [ ] 团队确认正式姓名写法。
- [ ] 四名成员确认分工与交付责任。
- [x] 报名成功并收到参赛编号 `OC-SS-1095`，团队名称 CLYM，赛道为公开赛道学生组（依据用户提供的确认内容）。
- [x] 阅读用户提供的赛事简报、参赛手册和团队平台使用指南。
- [ ] 核实算力申请表是否另有截止时间、团队资格、具体资源能力、价格和数据处理条款。
- [ ] 评估并决定是否申请算力；如申请，提交后保留回执。
- [x] 创建私有 GitHub 仓库 `tristanluo224/zhifu-xiangjiang`。
- [x] 向 3 个 GitHub 账号发送仓库协作者邀请。
- [x] 已核实三名协作者的仓库写权限。
- [ ] 确认所有成员可以使用 VS Code 和 GitHub。
- [ ] 确定 API 预算和可使用的模型供应商。
- [ ] 完成模型 API smoke test；用户本人没有 Gemini API，其他成员状态未知。
- [ ] 四人审阅并冻结 PRD、SPEC、统一 JSON 契约。

## 开发里程碑

[协作看板](https://github.com/users/tristanluo224/projects/1) · [详细里程碑](https://github.com/tristanluo224/zhifu-xiangjiang/milestones)

### 2026-12-19 首轮交付与接口对齐

- [x] 建立四列看板、四个里程碑和八张任务卡。
- [x] 整理[一页接口草案](../SPEC.md)。
- [ ] [A 无密钥 CLI 与 Mock JSON](https://github.com/tristanluo224/zhifu-xiangjiang/issues/1)
- [ ] [B 三条可溯源案例、五条官方来源、三个工具签名与示例](https://github.com/tristanluo224/zhifu-xiangjiang/issues/2)
- [x] [C 可独立演示的长者首页](https://github.com/tristanluo224/zhifu-xiangjiang/issues/3)
- [ ] [D 组织三条接口确认与报名信息私下核对](https://github.com/tristanluo224/zhifu-xiangjiang/issues/4)
- [x] D 准备首轮接口确认与验收表（见 [docs/15_FIRST_ROUND_CONFIRMATION.md](15_FIRST_ROUND_CONFIRMATION.md)）；A/B/C 交付与确认仍待收齐。
- [x] D 准备 E2E 验收计划与最终提交清单初稿（见 [tests/e2e/README.md](../tests/e2e/README.md)、[deliverables/SUBMISSION_CHECKLIST.md](../deliverables/SUBMISSION_CHECKLIST.md)）。
- [x] D 提前准备系统架构文档与 Demo 脚本初稿（见 [docs/16_ARCHITECTURE.md](16_ARCHITECTURE.md)、[deliverables/DEMO_SCRIPT.md](../deliverables/DEMO_SCRIPT.md)）。
- [x] D 提前准备提案 PPT 初稿 v0.1（DRAFT；见 [deliverables/proposal_draft_v0.1.pptx](../deliverables/proposal_draft_v0.1.pptx)）；真实截图与测试数据待补。

### 2026-12-22 [MVP 联通并冻结](https://github.com/tristanluo224/zhifu-xiangjiang/issues/5)
12/28 复核　主线 ec52071 已合入 #18、#20、#19。自定义文字可直接触发本地脱敏和离线工具，风险结论由 Mock 规则生成。邮政示例的故障漏报已修复。5 条证据预期待复核，暂未冻结。

12/25 复核　主线已合入 #16 和 #17，A 的三个旧问题复测通过。无密钥调用 B 的离线工具已在 [PR #18](https://github.com/tristanluo224/zhifu-xiangjiang/pull/18) 验证，工具故障时仍有漏报。C 仍使用固定样例，暂缓冻结。

12/23 复核　联调受阻，保留原里程碑以便跟踪。A 的代码已合并，首轮验收未通过。B 未见交付。见[实测及复测条件](../deliverables/TEST_REPORT.md)。

- [x] 文字输入至风险结果端到端运行（离线）
- [x] Agent／编排器调用真实工具
- [ ] 工具状态和证据显示正确
- [ ] 粤语 TTS 可用；否则启用文字提示降级
- [ ] API 失败可降级，不无限等待
- [ ] MVP 功能冻结

### 2026-12-25 [真实场景测试](https://github.com/tristanluo224/zhifu-xiangjiang/issues/6)
- [x] 高风险、需核实、正常、边界样本首轮离线测试完成（15 条虚构样本）
- [x] [首轮误报／漏报记录](../deliverables/TEST_REPORT.md)完成
- [ ] 隐私脱敏测试完成
- [ ] 回归测试完成
- [x] 高风险示例在工具缺失和异常时漏报已修复

### 2026-12-28 [展示材料初稿](https://github.com/tristanluo224/zhifu-xiangjiang/issues/7)
- [x] [Demo 故事线与预排字幕](../deliverables/DEMO_SCRIPT.md)完成
- [ ] 2–3 分钟 Demo 可重复录制
- [x] [PPT 排练稿 v0.3](../deliverables/proposal_draft_v0.3.pptx)完成
- [x] 架构图、来源与测试摘要已编入提案第 5–10 页和讲者备注

### 2026-12-29 至 2027-01-01：版本冻结
- [ ] 依赖和模型配置锁定
- [ ] 完整排练
- [x] Mock 文字演示已通过三次页面提交检查，备用画面见提案第 3、4、6 页
- [x] 排练提案与字幕预检通过
- [ ] 最终提交文件命名、正式视频和链接权限复核
- [ ] 提前完成邮件提交准备

### 2027-01-02 [内部提交目标](https://github.com/tristanluo224/zhifu-xiangjiang/issues/8)
- [ ] 按官方要求提交
- [ ] 保存邮件和提交回执

## 停止规则

- 12 月 22 日后不新增核心功能。
- 12 月 28 日后不做架构重构。
- 截图 OCR、短链接、联网检索若影响主流程稳定性，延期到 P1。
- 任何未实际完成的事项不得打勾。
