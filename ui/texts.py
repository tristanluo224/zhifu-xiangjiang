"""Traditional Chinese UI copy for the C module.

Required copy follows docs/17_COPY_REVIEW.md and docs/09_PRIVACY_AND_SAFETY.md.
Keep product-facing wording in Traditional Chinese for Hong Kong elders.
"""

MAX_INPUT_CHARS = 2000

HERO_EYEBROW = "香港長者防騙"
HERO_SUBTITLE = "幫你睇清楚可疑訊息，同你講下一步可以點做。"
META_CHIPS = ("本地優先", "不會發送守護人通知")
EXAMPLE_EXPANDER_LABEL = "想試用虛構示例？（可選）"
EXAMPLE_HELP = "選擇示例會預填虛構文字；按「開始檢查」後由分析引擎判斷。"
FOOTER_NOTE = "本工具只提供風險提示，不會代你轉帳、付款或發送通知。"

INPUT_PRIVACY_NOTICE = (
    "請先刪走姓名、電話、證件號碼、銀行資料同驗證碼。"
    "系統未必認得所有個人資料。"
)
EMPTY_INPUT_MESSAGE = "請先貼上訊息"
TOO_LONG_MESSAGE = "訊息太長，請分段檢查"
DEMO_NOTICE = "演示模式，以下為模擬結果"
DEMO_DETAIL = "結果由演示模式產生；工具狀態會如實標示是否已執行。"
GUARDIAN_NOTICE = "模擬守護人提示，未有發送通知"
GUARDIAN_DETAIL = "此為介面模擬，沒有向任何人發送訊息。"
VOICE_UNAVAILABLE = "暫時未能播放，請看文字提示"
VOICE_NOTE = "只會讀出上方短提示；播放需要聯網及外部語音服務。"

NO_CASE_MATCH = "本地資料未有相符記錄"
NO_URL_MATCH = "本地清單未匹配"
TOOL_FAILED = "今次未能完成檢查"
TOOL_NOT_RUN = "未執行"
TOOL_DONE = "已完成"
TOOL_UNKNOWN = "狀態不明"

RISK_COPY = {
    "HIGH": "高度可疑。請先停手，不要按連結、轉帳或提供驗證碼。",
    "CHECK": "需要核實。請用自己找到的官方電話查詢。",
    "NO_OBVIOUS_RISK": "暫未發現明顯風險。仍請核對發訊人和內容。",
    "UNKNOWN": "暫時無法判斷。請先暫停操作，找可信任的人幫忙核實。",
}

TOOL_KEYS = ("url_check", "search_scam_db", "lookup_official")
TOOL_LABELS = {
    "url_check": "網址檢查",
    "search_scam_db": "本地案例庫",
    "lookup_official": "官方來源查核",
}
TOOL_STATUS_LABELS = {
    "success": TOOL_DONE,
    "failed": TOOL_FAILED,
    "not_run": TOOL_NOT_RUN,
}
# The evidence source_type values used by the interface draft.
TOOL_EVIDENCE_TYPES = {
    "url_check": "url_check",
    "search_scam_db": "scam_db",
    "lookup_official": "official_source",
}
TOOL_NO_MATCH_MESSAGE = {
    "url_check": NO_URL_MATCH,
    "search_scam_db": NO_CASE_MATCH,
    "lookup_official": NO_CASE_MATCH,
}

SOURCE_TYPE_LABELS = {
    "mock": "演示資料（非真實查詢）",
    "url_check": "網址檢查",
    "scam_db": "本地案例庫",
    "official_source": "官方來源",
    "official": "官方來源",
    "model": "模型解釋",
    "local": "本地資料",
}
CONFIDENCE_LABELS = {
    "high": "高",
    "medium": "中",
    "low": "低",
}

# Section labels (not part of the risk-result schema).
SECTION_SUMMARY = "系統摘要"
SECTION_CLUES = "可疑點放大鏡（一眼睇清邊度可疑）"
CLUES_NOTE = "只列出規則、香港「#」號發送人指引及本地工具命中的線索，不代表已發現全部風險；不會重印敏感個人資料。"
SECTION_COACH = "唔知點覆？粵語防騙反問口訣"
COACH_NOTE = "遇到陌生人催促時容易慌張，照住上面句子回覆或收線，幫自己爭取時間核實。"
SECTION_OFFICIAL_CARD = "本港官方核實名片（離線白名單）"
OFFICIAL_CARD_NOTE = "以下官方網址與電話來自本地已核對清單，切勿直接點擊短訊內連結，亦請自行核對最新官方公布。"
SECTION_EVIDENCE = "證據與來源"
SECTION_ACTIONS = "你可以咁做（可逐項打勾）"
SECTION_LIMITS = "需要留意"
SECTION_TOOLS = "工具狀態（本次）"
SECTION_VOICE = "粵語短提示"
TECH_TRACE_EXPANDER = "🔧 技術透視：本機脫敏護盾、Agent 編排軌跡與 9 字段契約（供評審核查）"
LARGE_FONT_TOGGLE = "特大字體（方便長者閱讀）"
DARK_MODE_TOGGLE = "深色護眼模式（減少夜間刺眼）"
CHECKLIST_NOTE = "打勾只作今次核對參考，不會儲存紀錄，亦不會自動撥號或發送訊息。"

# C-side safety net for a known A-mock false negative. This does not add a
# risk level or change A's nine-field result: the original A judgement stays
# visible, and the interface adds a narrow "verify before transferring" notice.
CAUTION_LABEL = "介面補充提醒"
CAUTION_TITLE = "轉帳前請先核實"
CAUTION_DETAIL = (
    "訊息同時涉及轉帳和催促或換號。請先暫停轉帳，用原有電話號碼聯絡對方；"
    "唔好按訊息提供的新號碼回撥，亦唔好交出驗證碼。"
)
CAUTION_NOTE = (
    "系統原本判斷：暫未發現明顯風險。這是介面額外提醒；請先核實，再決定是否轉帳。"
    "如有疑問，可致電防騙易熱線 18222。"
)
CAUTION_ACTIONS = (
    "用原有通訊錄致電對方，確認身分及借款原因。",
    "請勿按訊息提供的新號碼回撥，亦不要交出驗證碼。",
)
# Spoken caution must agree with the verify-first card. A's low-risk
# voice_text ("暫時睇唔到明顯風險…") would contradict the caution; use the same
# short Cantonese phrase as the third-edition local prototype instead. A's
# original judgement still stays visible in the risk card and caution note.
CAUTION_VOICE = "先唔好過數，用原本嘅電話號碼搵返屋企人。"

# User-initiated handoff card: the elder downloads or shows this to family.
# It intentionally contains only the risk notice, next steps and hotline; no
# original message, PII, raw evidence or external links.
HANDOFF_TITLE = "家人守護卡"
HANDOFF_SECTION = "家人守護卡（可下載）"
HANDOFF_BUTTON = "下載家人守護卡（.txt）"
HANDOFF_DEMO = "【演示模式】以下為模擬結果，並非真實分析。"
HANDOFF_NOTE = (
    "只含風險提示、下一步和熱線，不含你貼上的原文或個人資料；"
    "由你決定是否下載或轉交，工具不會自動發送。"
)
HANDOFF_FOOTER = "此卡只供你與家人參考，不能代替報警或專業意見。"
HOTLINE = "防騙易熱線 18222"
