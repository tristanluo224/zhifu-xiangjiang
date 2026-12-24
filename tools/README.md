# 模块 B｜香港诈骗案例库与离线取证工具

**负责人：** 尹子航（`henryyin14`）　**关联任务：** Issue `#2` / Issue `#4`  
**文件边界：** `data/`、`tools/`、`tests/test_tools.py`、`tests/test_cases.json`

所有工具均仅使用 Python 标准库实现，**严格离线运行**（不访问用户提交的任何 URL、不展开短链、不发起 DNS/HTTP 请求、不在 `error` 中回显用户原文）。

---

## 1. 数据来源摘要（核查日期：`2026-12-24`）

- **`data/official_sources.csv`（6 条已登记官方域名，均 HTTP 200 核对）**
  - `adcc.gov.hk` — 香港警務處反詐騙協調中心（ADCC）
  - `hongkongpost.hk` / `hongkongpost.gov.hk` — 香港郵政官方防偽冒指引
  - `cyberdefender.hk` — 香港警務處守網者「防騙視伏器 Scameter」
  - `ofca.gov.hk` — 通訊事務管理局辦公室（短訊發送人登記制 SSRS）
  - `immd.gov.hk` — 香港入境事務處電話騙案新聞公報
- **`data/scam_db.json`（4 条可溯源官方案例，符合 `data/scam_db.schema.json`）**
  - `HK-SCAM-0001`：「猜猜我是誰」冒認親友（ADCC，发布 `2026-07-14`）
  - `HK-SCAM-0002`：偽冒「香港郵政」釣魚短訊（ADCC，发布 `2021-07-22`）
  - `HK-SCAM-0003`：假冒內地官員／旅遊局「回鄉證被盜用」（ADCC，发布 `2025-08-04`）
  - `HK-SCAM-0004`：假冒入境處或內地出入境工作人員（ADCC，发布 `2023-11-30`）
- **`tests/test_cases.json`（15 条纯虚构回归样本，符合 `data/test_cases.template.json`）**
  - `high_risk` 4 条、`needs_check` 3 条、`normal` 5 条、`edge_case` 3 条（含短链、残缺文本、畸形链接与虚构 PII 脱敏样本）。

---

## 2. 工具签名与 `ToolResult` 示例（对齐 `agent/orchestrator.py` 与 `schemas.py`）

| 模块路径 | 函数签名 | 用途 |
|---|---|---|
| `tools/url_check.py` | `url_check(text: str) -> ToolResult` | 提取 URL/域名并做离线规则与白名单检查；`data["domains"]` 供 A 串联 `lookup_official` |
| `tools/scam_db.py` | `search_scam_db(text: str, k: int = 3) -> ToolResult` | 繁简归一化检索 `data/scam_db.json`，返回最多 `k` 条案例及出处 |
| `tools/official_lookup.py` | `lookup_official(domain: str) -> ToolResult` | 严格防仿冒查询 `data/official_sources.csv`（未命中不代表安全） |

- **命中示例（`lookup_official("www.hongkongpost.hk")`）**
```json
{"ok": true, "tool": "lookup_official", "data": {"query_domain": "www.hongkongpost.hk", "matched": true, "matches": [{"domain": "hongkongpost.hk", "match_type": "subdomain", "organization": "香港郵政", "checked_date": "2026-12-24"}], "note": "仅核对本地已登记官方来源表，不代表实时核验或绝对安全。"}, "sources": [{"organization": "香港郵政", "title": "慎防偽冒訊息及欺詐網站 / 社交媒體頁面 / 短訊發送人", "url": "https://www.hongkongpost.hk/tc/about_us/phishing_attempts/index.html", "checked_date": "2026-12-24"}], "error": null}
```

- **未命中示例（`lookup_official("unknown-demo.invalid")`）**
```json
{"ok": true, "tool": "lookup_official", "data": {"query_domain": "unknown-demo.invalid", "matched": false, "matches": [], "note": "未在本地官方来源表中找到该域名。未命中不代表安全，也不代表已证实为诈骗，请通过独立官方渠道核实。"}, "sources": [], "error": null}
```

- **失败示例（`search_scam_db("...", db_path=missing)`）**
```json
{"ok": false, "tool": "search_scam_db", "data": {}, "sources": [], "error": "SCAM_DB_NOT_FOUND"}
```

---

## 3. 自测命令

```sh
/usr/local/bin/python3 -B -m unittest tests/test_tools.py -v
/usr/local/bin/python3 -B -m unittest tests/test_tools.py tests/test_agent.py tests/e2e/test_preflight.py -v
```

*(本机默认 `python3` 指向 pyenv 3.6.15，请使用 Python 3.12+ 运行。)*

---

## 4. 演示讲解要点与 Issue `#4` 确认文案

- **演示讲解**：展示假冒香港邮政短信时，先由 `url_check` 离线识别 `brand_impersonation`，再由 `search_scam_db` 命中 `HK-SCAM-0002` 并附 ADCC 官方链接，最后由 `lookup_official` 证明该域名不在已登记官方表内；全程零联网请求、零原始信息泄露。
- **Issue `#4` 确认模板（供提交 PR 后粘贴回复）：**

```text
【模块 B 确认】
接口基线：SPEC V1.1 对齐稿
B → A：确认（tools.url_check.url_check / tools.scam_db.search_scam_db / tools.official_lookup.lookup_official，统一返回 schemas.ToolResult）
D → 全员：确认（未命中不等于安全，仅用虚构测试样本）
仓库访问：能打开
能找到自己的 issue：能（#2）
能提交变更：能（分支 feature/2-tools-data）
阻塞：无
```
