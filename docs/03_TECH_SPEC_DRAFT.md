# 技术规格草案（SPEC）

**状态：Draft；模型 API 和最终目录结构尚未冻结。**

## 1. 当前架构倾向

- Python：核心逻辑。
- Streamlit：单体交互界面。
- JSON：本地诈骗案例数据。
- Python 函数：脱敏、URL 检查、知识库检索、官方来源查询。
- 一个可替换的模型 Provider Adapter。
- `edge-tts` 或其他经验证的粤语 TTS。
- GitHub：版本管理。

这是当前简化方案，不代表团队已最终批准。若成员发现 Streamlit 无法满足必要演示要求，应先提出具体问题和成本，再考虑调整。

## 2. 模块建议

[一页接口草案](../SPEC.md)列出三条交接关系。[模块边界](04_TEAM.md)维护文件清单。以下是拟建接口与模拟样例，不代表代码已实现。

## 3. 统一分析结果结构

```json
{
  "risk_level": "HIGH",
  "summary": "这条消息有明显可疑之处，请先不要点击链接。",
  "evidence": [
    {
      "source_type": "mock",
      "label": "演示样例中对方催促立即缴费",
      "detail": "模拟情景，未执行真实查询",
      "source_url": null,
      "confidence": "medium"
    }
  ],
  "recommendations": [
    "不要点击链接或输入个人资料",
    "通过机构官网自行查找联络方式核实"
  ],
  "voice_text": "呢条訊息有可疑地方，請先唔好撳入面條連結。",
  "guardian_alert": true,
  "limitations": [
    "本次未能确认该号码是否已被官方列入诈骗名单"
  ],
  "tool_status": {
    "url_check": "not_run",
    "search_scam_db": "not_run",
    "lookup_official": "not_run"
  },
  "is_mock": true
}
```

## 4. 工具契约建议

### `redact_sensitive_text(text) -> RedactionResult`
- 输入：用户粘贴的原始文字。
- 输出：脱敏文本、命中的规则类型、脱敏状态。
- 不输出或记录原始敏感值。
- 姓名识别不可靠，不得声称完整覆盖。

### B 模块离线工具

- `url_check(text)` 在本地提取和规范化域名，按规则与白名单检查，不访问网址或跟随重定向。
- `search_scam_db(text, k=3)` 检索 `data/scam_db.json`，返回匹配特征、案例编号、官方出处与日期。
- `lookup_official(domain)` 查询 `data/official_sources.csv`。未命中不能推断安全性。
- 三者遵循 [ToolResult](../SPEC.md)。拟议状态为 `success`、`failed`、`not_run`。以下游实际执行记录为准，模拟结果不得当作真实查询。

### `analyze_message(text) -> AnalysisResult`
- 协调脱敏、工具调用和模型分析。
- 工具调用限白名单、限最大轮数、限超时。
- 工具结果影响最终判断；模型不得覆盖或编造工具证据。
- 任何关键工具失败都要在结果中反映。

## 5. Agent 行为

- 允许模型从预定义工具中选择调用。
- 最大工具调用轮数建议 3–4 轮。
- 禁止任意 shell、任意 Python 执行、任意 URL fetch。
- 日志展示工具名称、参数摘要、结果摘要、耗时和状态；不展示模型内部思维链。
- 设计固定编排 fallback，避免模型 function calling 不可用时整个系统失效。

## 6. 模型 API

- 用户本人没有 Gemini API。
- 其他三名成员的 API 情况未知。
- 此前提到 Qwen／阿里云百炼仅是候选方向，尚未验证可用区域、具体型号、视觉输入、Function Calling、价格和数据处理政策。
- 不要把 `GEMINI_API_KEY` 或任何特定厂商变量写成唯一配置。
- 建议统一使用 `.env`：
  - `MODEL_PROVIDER=mock`
  - `MODEL_API_KEY=`
  - `MODEL_BASE_URL=`
  - `MODEL_NAME=`
- 初期 `mock` 为默认，完成 API smoke test 后再切换真实模型。

## 7. 可靠性

- 对模型、联网检索、TTS 分别设置超时。
- 任何外部依赖失败都要返回结构化错误。
- UI 不应无限 spinner。
- Demo 前准备 Mock 演示数据，并明确标识 Mock。
