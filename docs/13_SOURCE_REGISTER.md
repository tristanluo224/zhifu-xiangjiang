# 来源登记与事实边界

## 官方赛事来源（已查阅，2026-12-15）

1. 数码港英文赛事页  
   https://www.cyberport.hk/file/news/hong-kong-ai-agent-challenge-agents-in-actions/  
   用于核对：赛事名称、开放赛道／学生组、团队人数上限 5 人、报名截止日 2027-01-03、申请编号流程、提交邮箱和主题、提案要求、评分标准及鼓励的补充材料。

2. 数码港中文赛事页  
   https://www.cyberport.hk/zh-cn/news/hong-kong-ai-agent-challenge-agents-in-actions/  
   用于交叉核对：参赛对象、每队不超过 5 人、提案 PPT 或 PDF、提交邮箱；该页面写明申请编号 5 个工作日内收到，与英文赛事页的 3 个工作日表述不同。

## 事实使用规则

- 官方赛事事实优先引用数码港官方页面。
- 不把新闻转载、社交媒体或模型回答当作官方规则。
- 对官方页面之间的差异，应记录差异并向主办方确认。
- 诈骗案例必须有具体来源 URL、机构、标题和核查日期。
- 模型总结的案例特征不能伪装成警方原文。
- 未核实的 API 型号、价格、地区、能力不能写入项目事实。

## 用户提供的报名确认内容（2026-12-15）

- 用户在对话中粘贴的报名确认内容列明团队 CLYM、参赛编号 `OC-SS-1095`、公开赛道—学生组和报名成功状态。
- 内容提及简报及算力资源申请附件，申请表为 <https://forms.cloud.microsoft/r/jwkcF0g2X4>，技术支持邮箱为 `service@scnet.ai`。2026-12-16 已查看表单，页面未显示单独的申请截止时间。

## 用户提供的赛事资料（2026-12-16）

- 《智賦香江 - 平臺使用指引手冊 - 團隊.pdf》第 1 页：算力优惠资格、费用、券额、有效期和开通步骤；第 2–11 页为平台操作图示。
- 《Hong Kong AI Agent Challenge_Contestant Briefing Deck.pdf》第 5、7、8、12 页：学生组、赛程与截止时间、计划书／视频要求和算力支持。
- 《Hong Kong AI Agents Challenge_Participant Handbook.pdf》第 18–20 页：计划书格式、提交方式和复赛／决赛要求。
- 以上文件由用户提供，原件位于用户本机；具体条件及差异见 `docs/06_CONTEST.md`。

## 模型 API 记录

- 用户本人没有 Gemini API。
- 曾讨论过阿里云百炼／Qwen 作为候选，但尚未完成当前官方文档核对和真实 smoke test。
- 当前供应商状态：未决定。

## 团队执行资料（2026-12-18）

- 用户提供《智赋香江_四人模块分工与第一步_V1.1.pdf》。第 1 页用于模块边界，第 2 页用于接口、首轮交付和内部排期。V1.0 保留为历史资料。分工待成员确认，赛制以赛事文件为准。

## 香港官方防骗来源扩充登记（2027-01-01 核查）

以下来源已同步入库至 `data/official_sources.csv` 与 `data/scam_db.json`（摘要由团队改写，不直接转载官方原文）：

1. 香港運輸署「易通行」（HKeToll）— `hketoll.gov.hk`  
   <https://www2.hketoll.gov.hk/Support/Anti-Fraud/47?lang=tc>（核查日期：`2027-01-01`，HTTP 200）  
   易通行不會透過附帶超連結的短訊要求繳交隧道費；官方短訊發送人前綴為 `#HKeToll`，官方客服熱線 `3853 7333` 已加入 `privacy.py` 公開熱線白名單。  
   对应案例 `HK-SCAM-0005` 主要溯源至香港警務處反詐騙協調中心（ADCC）警示（2023-09-20）：<https://www.adcc.gov.hk/zh-hk/alerts-detail/alerts-1704438670600503297.html>（與 `hketoll.gov.hk` 防偽冒短訊專頁交叉核對）。

2. 香港運輸署 — `td.gov.hk`  
   <https://www.td.gov.hk/tc/home/index.html>（核查日期：`2027-01-01`，HTTP 200，繁體主頁）  
   用于官方域名白名單核對與仿冒域名比對。

3. 香港金融管理局（HKMA）— `hkma.gov.hk`  
   <https://www.hkma.gov.hk/chi/smart-consumers/beware-of-fraudsters/>（核查日期：`2027-01-01`，HTTP 200，「小心騙徒!」專頁）  
   对应案例 `HK-SCAM-0006`（`official_advice`）：香港持牌銀行不會透過短訊或電郵內的超連結要求客戶登入辦理交易或提供一次性驗證碼（OTP）。

4. 香港特別行政區政府一站通 — `gov.hk`  
   <https://www.gov.hk>（核查日期：`2027-01-01`，HTTP 200）  
   用于政府官方域名白名單核對。

5. 香港證券及期貨事務監察委員會（SFC）— `sfc.hk`  
   <https://www.sfc.hk/tc/alert-list>（核查日期：`2027-01-01`）  
   對應案例 `HK-SCAM-0007`（虛假投資群組／老師帶單／解凍費騙案，對應 2026 香港投資騙案佔比近半趨勢），官方查詢熱線 `2231 1222` 已加入 `privacy.py` 公開熱線白名單。

6. 香港稅務局（IRD）— `ird.gov.hk`  
   <https://www.ird.gov.hk>（核查日期：`2027-01-01`）  
   用於官方域名白名單與 `#IRD` 短訊前綴核對，官方查詢熱線 `187 8088` 已加入 `privacy.py` 公開熱線白名單。

7. 香港警務處守網者（CyberDefender）— `cyberdefender.hk`  
   <https://cyberdefender.hk/scameter/>（核查日期：`2027-01-01`）  
   對應新增案例 `HK-SCAM-0008`（WhatsApp 帳號騎劫、誘掃假二維碼、索取六位數轉移碼及 AI 仿聲借錢騙案指引）。
