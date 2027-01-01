# 四人团队与职责

**成员姓名按用户提供及本人确认记录：毛楚涵（C，2026-12-29）及尹子航（B，2027-01-01）均已本人确认写法与职责；其余成员待本人确认，报名／证件正式写法仍需核对。**

## V1.1 模块边界（2026-12-18）

| 模块与建议负责人 | 负责文件（含待建） | 独立交付 |
|---|---|---|
| [A 成景行](https://github.com/tristanluo224/zhifu-xiangjiang/issues/1) | `agent/`、`schemas.py`、`privacy.py`、`tests/test_agent.py` | CLI 输出合法风险 JSON，含本地脱敏、模型适配、有限工具调用、Mock 和失败回退 |
| [B 尹子航](https://github.com/tristanluo224/zhifu-xiangjiang/issues/2) | `data/`、`tools/`、`tests/test_tools.py`、`tests/test_cases.json` | 案例与官方来源、三个离线工具、14 条回归样本、数据审查与测试记录 |
| [C 毛楚涵](https://github.com/tristanluo224/zhifu-xiangjiang/issues/3) | `app.py`、`ui/`、`voice/`、`tests/test_ui.py` | 长者界面、粤语短提示、模拟看板、截图和 Demo 录制剪辑 |
| [D 罗培铭](https://github.com/tristanluo224/zhifu-xiangjiang/issues/4) | `docs/`、`tests/e2e/`、`deliverables/`、`SPEC.md`、`README.md`、`requirements.txt`、`.env.example`、`.github/` 与协作说明 | 接口与文案、GitHub、合并与验收、架构图、测试报告、脚本、PPT 与提交检查 |

B 提供脱敏样本，A 实现，C 提示，D 验收。三档文案由 D 定稿，B 复核，A 写入提示词，C 展示。C 录制剪辑，D 写脚本和验收。每人交一页 PPT 素材，由 D 汇总。12/26–28 再由 D 与 A 评估演示链接，仓库保持私有。

只改本模块文件。每个模块交付代码或数据、自测记录、一页 README 和一段演示讲解。[接口变更流程](../SPEC.md) · [提交指南](../CONTRIBUTING.md)

## 协作原则

- 每个模块只设一个主负责人。
- 每个人都要理解整个系统的基本流程，不能只会解释自己模块。
- 罗培铭负责统筹和验收，不应代替其他成员完成所有开发工作。
- 每天 15 分钟同步：昨天完成、今天交付、当前阻塞。
- 每完成一个可运行功能就 Git commit。
- 角色确认后在本文件更新“确认状态”和成员实际承诺。

## 角色确认状态

| 成员 | 姓名确认 | 职责确认 | 开发环境确认 |
|---|---|---|---|
| 成景行 | 待成员确认 | 待成员确认 | 未知 |
| 尹子航 | 已确认（本人，2027-01-01） | 已确认（本人，2027-01-01，模块 B） | macOS / Python 3.12 / GitHub |
| 毛楚涵 | 已确认（本人，2026-12-29） | 已确认（本人，2026-12-29） | Windows / Python / GitHub |
| 罗培铭 | 用户本人 | 待本人确认 | 未知 |

2026-12-20 按 README 提交 `e9a11d7` 同步 B 的显示姓名。C 首轮由 `MaoChuhanJerry`（毛楚涵）提交。2026-12-29 毛楚涵本人确认姓名写法与 C 模块职责；全仓库、提案 PPT/PDF 的姓名已同步更正。2027-01-01 尹子航本人确认姓名写法、模块 B 职责与本地开发环境。报名用姓名与其余成员正式分工仍待核对。
