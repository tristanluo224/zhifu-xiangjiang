"""Fixed, fictitious sample inputs for the C module.

The UI uses each scenario's input_text only to prefill the text area. Every
visible result is produced by A's analyze_message(); these result dictionaries
are retained as shape/level fixtures for empty-tool checks and legacy tests.
They use the nine-field draft in docs/03_TECH_SPEC_DRAFT.md and are never
presented as real tool output. The merged A backend runs B's offline tools by
default, so its default results can contain real tool evidence instead of the
fixture's all-not-run mock shape.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .texts import TOOL_KEYS


def _tools_not_run() -> dict[str, str]:
    return {key: "not_run" for key in TOOL_KEYS}


@dataclass(frozen=True)
class DemoScenario:
    key: str
    label: str
    input_text: str
    result: dict[str, Any]


HIGH_INPUT = (
    "【香港郵政】你的包裹因地址錯誤未能派送，"
    "請於24小時內點擊 hkpost-delivery.example 更新資料，否則退回。"
)
CHECK_INPUT = "【通知】你嘅帳戶有異常，請盡快回覆處理。"
NORMAL_INPUT = "【示例長者中心】各位會員，明天上午十時有健康講座，請帶會員證出席。"
UNKNOWN_INPUT = "【通知】詳情請聯絡我們。"
HKETOLL_INPUT = (
    "【易通行】你嘅車輛尚有未繳隧道費，請於24小時內點擊 hketoll-pay-hk.example "
    "輸入信用卡補交隧道費，否則罰款。"
)
FAMILY_TRANSFER_INPUT = "【虛構】媽，我換咗電話，急住用錢，請立即轉帳畀我，唔好打嚟。"


DEMO_SCENARIOS: dict[str, DemoScenario] = {
    "high": DemoScenario(
        key="high",
        label="示例 1：郵政派遞通知",
        input_text=HIGH_INPUT,
        result={
            "risk_level": "HIGH",
            "summary": "訊息要求你點擊連結更新資料，並以限時方式催促。",
            "evidence": [
                {
                    "source_type": "mock",
                    "label": "演示：包裹派送失敗的限時通知",
                    "detail": "這是模擬情境，未執行真實工具查詢；請勿點擊訊息內連結。",
                    "source_url": None,
                    "confidence": "medium",
                }
            ],
            "recommendations": [
                "不要按連結、轉帳或提供驗證碼",
                "用自己找到的官方電話或網站核實",
            ],
            "voice_text": "呢個訊息好可疑，唔好撳連結，唔好過數。",
            "guardian_alert": True,
            "limitations": [
                "這是離線示範，未執行真實工具或模型分析。",
                "本結果不代表對自行輸入訊息的判斷。",
            ],
            "tool_status": _tools_not_run(),
            "is_mock": True,
        },
    ),
    "check": DemoScenario(
        key="check",
        label="示例 2：陌生帳戶通知",
        input_text=CHECK_INPUT,
        result={
            "risk_level": "CHECK",
            "summary": "陌生通知要求盡快回覆，但目前沒有足夠資料核對發訊人。",
            "evidence": [
                {
                    "source_type": "mock",
                    "label": "演示：要求盡快回覆的陌生通知",
                    "detail": "尚未執行真實工具；無法確認發訊人。",
                    "source_url": None,
                    "confidence": "low",
                }
            ],
            "recommendations": [
                "先停一停，不要急住回覆",
                "用自己找到的官方電話查詢",
            ],
            "voice_text": "等一等，自己搵官方電話問清楚先。",
            "guardian_alert": False,
            "limitations": [
                "這是離線示範，未執行真實工具或模型分析。",
                "資料不足時不作詐騙判斷。",
            ],
            "tool_status": _tools_not_run(),
            "is_mock": True,
        },
    ),
    "normal": DemoScenario(
        key="normal",
        label="示例 3：長者中心活動",
        input_text=NORMAL_INPUT,
        result={
            "risk_level": "NO_OBVIOUS_RISK",
            "summary": "這是一則活動通知，未見連結、索取資料或付款要求。",
            "evidence": [
                {
                    "source_type": "mock",
                    "label": "演示：一般活動通知",
                    "detail": "未見明顯可疑元素；這不是安全保證。",
                    "source_url": None,
                    "confidence": "low",
                }
            ],
            "recommendations": [
                "仍請核對發訊人和內容",
                "如對方要求付款或個人資料，先停一停",
            ],
            "voice_text": "暫時睇唔到明顯風險，記得核對邊個發畀你。",
            "guardian_alert": False,
            "limitations": [
                "這是離線示範，未執行真實工具或模型分析。",
                "暫未發現明顯風險不等於絕對安全。",
            ],
            "tool_status": _tools_not_run(),
            "is_mock": True,
        },
    ),
    "unknown": DemoScenario(
        key="unknown",
        label="示例 4：資料不足通知",
        input_text=UNKNOWN_INPUT,
        result={
            "risk_level": "UNKNOWN",
            "summary": "訊息內容不足，暫時無法判斷。",
            "evidence": [
                {
                    "source_type": "mock",
                    "label": "演示：資料不足的訊息",
                    "detail": "缺少可供核實的連結、發訊人或內容。",
                    "source_url": None,
                    "confidence": "low",
                }
            ],
            "recommendations": [
                "先暫停操作",
                "找可信任的人或官方渠道幫忙核實",
            ],
            "voice_text": "暫時判斷唔到，停一停，搵信得過嘅人幫手。",
            "guardian_alert": False,
            "limitations": [
                "這是離線示範，未執行真實工具或模型分析。",
                "資料不足時不作詐騙判斷。",
            ],
            "tool_status": _tools_not_run(),
            "is_mock": True,
        },
    ),
    "hketoll": DemoScenario(
        key="hketoll",
        label="示例 5：易通行隧道費短訊（高危）",
        input_text=HKETOLL_INPUT,
        result={
            "risk_level": "HIGH",
            "summary": "高度可疑。請先停手，不要按連結、轉帳或提供驗證碼。",
            "evidence": [
                {
                    "source_type": "mock",
                    "label": "演示：冒充易通行附連結催交隧道費",
                    "detail": "這是模擬情境，未執行真實工具查詢；易通行不會發送附超連結的繳費短訊。",
                    "source_url": None,
                    "confidence": "high",
                }
            ],
            "recommendations": [
                "不要按連結、轉帳或提供驗證碼",
                "自行開啟易通行官網 hketoll.gov.hk 或致電 3853 7333 查核",
            ],
            "voice_text": "呢個訊息好可疑，唔好撳連結，唔好過數。",
            "guardian_alert": True,
            "limitations": [
                "這是離線示範，未執行真實工具或模型分析。",
                "本結果不代表對自行輸入訊息的判斷。",
            ],
            "tool_status": _tools_not_run(),
            "is_mock": True,
        },
    ),
    "family_transfer": DemoScenario(
        key="family_transfer",
        label="示例 6：粵語換號急借錢（高危冒認）",
        input_text=FAMILY_TRANSFER_INPUT,
        result={
            "risk_level": "HIGH",
            "summary": "高度可疑。請先停手，不要按連結、轉帳或提供驗證碼。",
            "evidence": [
                {
                    "source_type": "mock",
                    "label": "演示：冒認親友換號急借錢並叫勿致電",
                    "detail": "這是模擬情境，未執行真實工具查詢；請先用舊號碼致電親友核實。",
                    "source_url": None,
                    "confidence": "high",
                }
            ],
            "recommendations": [
                "先暫停轉帳，改用通訊錄原有舊號碼致電親友確認",
                "如有疑問，可致電防騙易熱線 18222",
            ],
            "voice_text": "呢個訊息好可疑，唔好撳連結，唔好過數。",
            "guardian_alert": True,
            "limitations": [
                "這是離線示範，未執行真實工具或模型分析。",
                "本結果不代表對自行輸入訊息的判斷。",
            ],
            "tool_status": _tools_not_run(),
            "is_mock": True,
        },
    ),
}

DEFAULT_SCENARIO_KEY = "high"
