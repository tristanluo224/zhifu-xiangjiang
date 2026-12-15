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

```text
project-root/
├── AGENTS.md
├── README.md
├── app.py
├── config.py
├── requirements.txt
├── .env.example
├── .gitignore
├── backend/
│   ├── agent.py
│   ├── schemas.py
│   ├── risk_engine.py
│   └── model_provider.py
├── tools/
│   ├── privacy_redactor.py
│   ├── url_checker.py
│   ├── scam_kb.py
│   └── official_lookup.py
├── data/
│   ├── scam_db.json
│   └── test_cases.json
├── ui/
│   ├── elderly_view.py
│   └── guardian_dashboard.py
├── services/
│   └── cantonese_tts.py
└── tests/
    ├── test_redactor.py
    ├── test_url_checker.py
    ├── test_scam_kb.py
    └── test_risk_engine.py
```

## 3. 统一分析结果结构

```json
{
  "risk_level": "HIGH",
  "summary": "这条消息有明显可疑之处，请先不要点击链接。",
  "evidence": [
    {
      "source_type": "url_check",
      "label": "域名与所声称机构不匹配",
      "detail": "检查结果摘要",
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
    "url_checker": "success",
    "scam_kb": "success",
    "official_lookup": "not_run"
  },
  "is_mock": false
}
```

## 4. 工具契约建议

### `redact_sensitive_text(text) -> RedactionResult`
- 输入：用户粘贴的原始文字。
- 输出：脱敏文本、命中的规则类型、脱敏状态。
- 不输出或记录原始敏感值。
- 姓名识别不可靠，不得声称完整覆盖。

### `check_urls(text) -> URLCheckResult`
- 提取 URL、规范化域名、检查明显拼写仿冒、可选查询可信信誉来源。
- 不要直接在服务器上无约束访问可疑 URL。
- 阻止 localhost、私网 IP、非预期协议、重定向到内网地址等 SSRF 风险。
- 网络查询必须超时并返回可解释的失败状态。

### `search_scam_db(text) -> ScamMatch[]`
- 在 `data/scam_db.json` 中匹配已核实案例。
- 返回 case_id、诈骗类型、匹配特征、官方出处和日期。
- 未命中不代表不是诈骗。

### `lookup_official_sources(text) -> SourceResult[]`
- 只使用经过审核的官方来源或可追溯的可信来源。
- 没有可靠联网能力时，明确返回 `not_available`，不要假装已搜索。
- 记录标题、发布机构、URL、核查时间和相关摘要。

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
