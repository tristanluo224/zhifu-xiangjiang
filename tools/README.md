# 模块 B｜香港诈骗案例库与离线取证工具

**负责人：** 尹子航（`henryyin14`）　**关联任务：** Issue `#2` / Issue `#4` / Issue `#6`  
**文件边界：** `data/`、`tools/`、`tests/test_tools.py`、`tests/test_cases.json`  
**基线更新日期：** `2027-01-01`

所有工具均仅使用 Python 标准库实现，**严格离线运行**（不访问用户提交的任何 URL、不展开短链、不发起 DNS/HTTP 请求、不在 `error` 中回显用户原文）。工具面向用户的 `summary` / `note` 文案已对齐 `docs/17_COPY_REVIEW.md` 的繁体中文口径。

> **跨模块同步说明：** `design/apple-prototype/app/` 内的 `data/official_sources.csv`、`data/scam_db.json`、`tools/scam_db.py` 副本已于 `2027-01-01` 同步至与根目录一致。

---

## 1. 数据来源摘要

- **`data/official_sources.csv`（10 条已登记官方域名，均经 HTTP 200 核对）**
  - `2026-12-24` 核查（6 条）：
    - `adcc.gov.hk` — 香港警務處反詐騙協調中心（ADCC）最新騙案警示
    - `hongkongpost.hk` / `hongkongpost.gov.hk` — 香港郵政官方防偽冒訊息指引
    - `cyberdefender.hk` — 香港警務處守網者「防騙視伏器 Scameter」
    - `ofca.gov.hk` — 通訊事務管理局辦公室（短訊發送人登記制 SSRS）
    - `immd.gov.hk` — 香港入境事務處電話騙案新聞公報
  - `2027-01-01` 补充核查（4 条，已细化为具体官方防骗专页／繁体主页）：
    - `hketoll.gov.hk` — 運輸署「易通行」（HKeToll）呼籲市民提防偽冒欺詐短訊專頁（`https://www2.hketoll.gov.hk/Support/Anti-Fraud/47?lang=tc`）
    - `td.gov.hk` — 香港運輸署官方網站（繁體主頁 `https://www.td.gov.hk/tc/home/index.html`）
    - `hkma.gov.hk` — 香港金融管理局（HKMA）「小心騙徒!」防範欺詐網站及偽冒短訊專頁（`https://www.hkma.gov.hk/chi/smart-consumers/beware-of-fraudsters/`）
    - `gov.hk` — 香港特別行政區政府一站通官方入口（`https://www.gov.hk`）
- **`data/scam_db.json`（6 条可溯源官方案例，符合 `data/scam_db.schema.json`）**
  - `HK-SCAM-0001`：「猜猜我是誰」冒認親友電話及短訊騙案（ADCC，发布 `2026-07-14`，核查 `2026-12-24`）
  - `HK-SCAM-0002`：偽冒「香港郵政」包裹派遞及繳費釣魚短訊騙案（ADCC，发布 `2021-07-22`，核查 `2026-12-24`）
  - `HK-SCAM-0003`：假冒內地官員／旅遊局聲稱「回鄉證被盜用」電話騙案（ADCC，发布 `2025-08-04`，核查 `2026-12-24`）
  - `HK-SCAM-0004`：假冒入境事務處或內地出入境工作人員電話及短訊騙案（ADCC，发布 `2023-11-30`，核查 `2026-12-24`）
  - `HK-SCAM-0005`：偽冒運輸署「易通行（HKeToll）」隧道費繳費釣魚短訊騙案（ADCC，发布 `2023-09-20`，核查 `2027-01-01`，`alerts-1704438670600503297.html`）
  - `HK-SCAM-0006`：偽冒香港銀行或金管局附超連結索取登入密碼／驗證碼釣魚騙案（HKMA「小心騙徒!」，`official_advice`，核查 `2027-01-01`）
- **`tests/test_cases.json`（15 条纯虚构回归样本，符合 `data/test_cases.template.json`）**
  - `high_risk` 4 条、`needs_check` 3 条、`normal` 5 条、`edge_case` 3 条（含短链、残缺文本、畸形链接与虚构 PII 脱敏样本）；在 `tests/e2e/run_regression.py` 中与 UI 6 条演示场景合并组成 **21/21 零差异离线回归**。

---

## 2. 工具签名与繁体 `ToolResult` 示例（对齐 `agent/orchestrator.py` 与 `schemas.py`）

| 模块路径 | 函数签名 | 用途 |
|---|---|---|
| `tools/url_check.py` | `url_check(text: str) -> ToolResult` | 提取 URL/域名并做离线规则与白名单检查；`data["domains"]` 供 A 串联 `lookup_official`（支持白域名掩护绕过时优先检查可疑域名） |
| `tools/scam_db.py` | `search_scam_db(text: str, k: int = 3) -> ToolResult` | 繁简及粤语归一化检索 `data/scam_db.json`，返回最多 `k` 条案例及出处（已收紧宽泛词映射以防「唔好打的／唔好打擾」误报） |
| `tools/official_lookup.py` | `lookup_official(domain: str) -> ToolResult` | 严格防仿冒域名/子域名查询 `data/official_sources.csv`（未命中不代表安全） |

- **命中示例（`lookup_official("www.hongkongpost.hk")`）**
```json
{"ok": true, "tool": "lookup_official", "data": {"query_domain": "www.hongkongpost.hk", "matched": true, "matches": [{"domain": "hongkongpost.hk", "organization": "香港郵政", "title": "慎防偽冒訊息及欺詐網站 / 社交媒體頁面 / 短訊發送人", "url": "https://www.hongkongpost.hk/tc/about_us/phishing_attempts/index.html", "checked_date": "2026-12-24", "match_type": "subdomain"}], "note": "僅核對本地已登記官方來源表，不代表即時核驗或絕對安全。"}, "sources": [{"organization": "香港郵政", "title": "慎防偽冒訊息及欺詐網站 / 社交媒體頁面 / 短訊發送人", "url": "https://www.hongkongpost.hk/tc/about_us/phishing_attempts/index.html", "checked_date": "2026-12-24"}], "error": null}
```

- **未命中示例（`lookup_official("unknown-demo.invalid")`）**
```json
{"ok": true, "tool": "lookup_official", "data": {"query_domain": "unknown-demo.invalid", "matched": false, "matches": [], "note": "未在本地官方來源表中找到該域名。未命中不代表安全，亦不代表已證實為詐騙，請透過獨立官方渠道核實。"}, "sources": [], "error": null}
```

- **失败示例（`search_scam_db("...", db_path=missing)`）**
```json
{"ok": false, "tool": "search_scam_db", "data": {}, "sources": [], "error": "SCAM_DB_NOT_FOUND"}
```

---

## 3. 自测与一键离线验收命令

```sh
/usr/local/bin/python3 -X utf8 -B -m unittest tests/test_tools.py -v
/usr/local/bin/python3 -X utf8 -B -m unittest tests/test_agent.py -v
/usr/local/bin/python3 -X utf8 -B scripts/run_all_checks.py
/usr/local/bin/python3 -X utf8 -B tests/e2e/run_regression.py
```

*(本机默认 `python3` 指向 pyenv 3.6.15，请使用 Python 3.12+ 运行。)*

---

## 4. 演示讲解要点

- **演示讲解**：展示假冒香港邮政／易通行短信时，先由 `url_check` 离线识别 `brand_impersonation`（即使夹带官网链接掩护，也会优先路由可疑域名），再由 `search_scam_db` 命中 `HK-SCAM-0002` / `HK-SCAM-0005` 并附 ADCC 官方警示链接，最后由 `lookup_official` 证明该域名不在本地已登记官方表内；全程零联网请求、零原始信息泄露。
- **诚实边界**：21/21 离线回归仅代表虚构样本下的工程逻辑一致性，不代表真实防骗准确率；未命中本地案例库或官方域名表均不等于安全。
