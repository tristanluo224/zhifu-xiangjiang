# 文字分析接口 · V1.1 对齐稿

**确认状态（2026-12-19）：草案，未冻结；首轮确认记录见 [docs/15_FIRST_ROUND_CONFIRMATION.md](docs/15_FIRST_ROUND_CONFIRMATION.md)。**

目标在 2026-12-19 确认。以下是拟议接口，尚未实现或冻结。变更先在 [#4](https://github.com/tristanluo224/zhifu-xiangjiang/issues/4) 由上下游与 D 确认，更新规格后再改代码和测试。

```mermaid
flowchart LR
    C["C · 文字输入"] --> A["A · 本地脱敏与编排"]
    A --> B["B · 离线工具"]
    B -->|ToolResult| A
    A -->|风险 JSON| U["C · 证据、建议与短语音"]
    U -->|仅高风险| G["模拟守护人卡片"]
```

## B → A　离线取证

| 函数 | 只使用 | 返回内容 |
|---|---|---|
| `url_check(text)` | 本地规则与白名单 | 提取的域名及可疑特征，不访问网址 |
| `search_scam_db(text, k=3)` | `data/scam_db.json` | 至多 k 条案例、匹配依据和出处 |
| `lookup_official(domain)` | `data/official_sources.csv` | 已核对的机构和来源，不代表实时核验 |

三者返回统一的 ToolResult。以下仅示范查询成功但未命中，不能据此认定安全。

```json
{"ok":true,"tool":"lookup_official","data":{"matches":[]},"sources":[],"error":null}
```

失败时 `ok=false`，`error` 为不带原文的错误码。引用来源须保留机构、标题、官方 URL 和核查日期。A 限制工具白名单、轮次和超时，脱敏失败时停止外发，不记录原始输入。

## A → C　风险结果

A 实现 `analyze_message(text)`，以拟建的 `schemas.py` 统一校验。C 按[完整 JSON 示例](docs/03_TECH_SPEC_DRAFT.md)消费九个字段，不另造字段。`is_mock=true` 时醒目标注「演示模式」。工具状态按实际运行显示，语音只读脱敏短提示，失败保留文字。

## D → 全员　文案与验收

| 结果 | 给长者的提示草案 |
|---|---|
| `HIGH` | 高度可疑。请先停止操作，不要付款或提供验证码。 |
| `CHECK` | 需要进一步核实。请通过自己查到的官方渠道确认。 |
| `NO_OBVIOUS_RISK` | 暂未发现明显风险，仍请核对发件人和内容。 |
| `UNKNOWN`（异常回退） | 资料不足，暂时无法判断。请先暂停操作。 |

能用虚构样本复现三档展示和异常回退，证据与工具记录相符，无密钥可演示。详见[测试计划](docs/10_TEST_PLAN.md)和[分工](docs/04_TEAM.md)。
