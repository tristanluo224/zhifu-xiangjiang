"""
智赋香江｜B 模块离线工具：scam_db

功能：
- 纯离线检索本地 data/scam_db.json 香港官方可溯源诈骗案例库。
- 内置轻量繁简体归一化映射，确保繁体/简体输入均可准确匹配。
- 严格校验案例与 official_source 溯源字段，缺失或损坏时返回结构化错误码（不含用户原文）。
- 未命中仍返回 ok=True 且 matches=[]，明确说明“未命中不代表安全”。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from schemas import SourceReference, ToolName, ToolResult
except ImportError:
    from Schemas import SourceReference, ToolName, ToolResult

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCAM_DB_PATH = PROJECT_ROOT / "data" / "scam_db.json"

MIN_MATCH_SCORE = 6  # 至少命中两项特征（防单一机构名如 #HKPost 或“回乡证”在正常通知中误报）
_REQUIRED_CASE_FIELDS = ("case_id", "title", "scam_type", "summary", "official_source")
_REQUIRED_SOURCE_FIELDS = ("organization", "title", "url", "checked_date")

# 常用香港反诈场景繁→简字符映射（零第三方依赖）
_TRAD_TO_SIMP = str.maketrans(
    {
        "誰": "谁",
        "郵": "邮",
        "訊": "讯",
        "騙": "骗",
        "轉": "转",
        "帳": "账",
        "賬": "账",
        "證": "证",
        "鄉": "乡",
        "驗": "验",
        "碼": "码",
        "銀": "银",
        "連": "连",
        "結": "结",
        "遞": "递",
        "費": "费",
        "繳": "缴",
        "親": "亲",
        "處": "处",
        "網": "网",
        "資": "资",
        "護": "护",
        "聯": "联",
        "絡": "络",
        "號": "号",
        "電": "电",
        "話": "话",
        "釣": "钓",
        "魚": "鱼",
        "偽": "伪",
        "員": "员",
        "凍": "冻",
        "緝": "缉",
        "稅": "税",
        "關": "关",
        "險": "险",
        "錢": "钱",
        "滙": "汇",
        "匯": "汇",
        "認": "认",
        "領": "领",
        "過": "过",
        "誤": "误",
        "點": "点",
        "擊": "击",
        "鏈": "链",
        "務": "务",
        "內": "内",
        "國": "国",
        "執": "执",
        "機": "机",
        "構": "构",
        "戶": "户",
        "個": "个",
        "來": "来",
        "這": "这",
        "係": "系",
        "邊": "边",
        "聽": "听",
        "師": "师",
        "幫": "帮",
        "還": "还",
        "進": "进",
        "該": "该",
        "無": "无",
        "法": "法",
        "退": "退",
        "請": "请",
        "給": "给",
        "發": "发",
        "送": "送",
        "盜": "盗",
        "旅": "旅",
        "遊": "游",
        "檢": "检",
        "察": "察",
        "院": "院",
        "錄": "录",
        "語": "语",
        "駁": "驳",
        "境": "境",
        "脫": "脱",
        "協": "协",
        "調": "调",
        "審": "审",
        "議": "议",
        "緊": "紧",
        "時": "时",
        "間": "间",
        "書": "书",
        "信": "信",
        "將": "将",
        "被": "被",
        "應": "应",
        "用": "用",
        "程": "程",
        "識": "识",
        "別": "别",
        "稱": "称",
        "聲": "声",
        "換": "换",
        "新": "新",
        "舊": "旧",
        "記": "记",
        "得": "得",
        "麼": "么",
        "沒": "没",
        "為": "为",
        "與": "与",
        "或": "或",
        "產": "产",
        "額": "额",
        "續": "续",
        "確": "确",
        "實": "实",
        "對": "对",
        "方": "方",
        "動": "动",
        "作": "作",
        "說": "说",
        "看": "看",
        "問": "问",
        "題": "题",
        "需": "需",
        "要": "要",
        "款": "款",
        "項": "项",
        "件": "件",
        "單": "单",
        "據": "据",
        "警": "警",
        "局": "局",
        "官": "官",
        "急": "急",
        "案": "案",
        "拘": "拘",
        "捕": "捕",
        "通": "通",
        "卡": "卡",
        "車": "车",
        "輛": "辆",
        "貼": "贴",
        "補": "补",
        "敗": "败",
        "級": "级",
        "設": "设",
        "暫": "暂",
        "數": "数",
        "異": "异",
        "預": "预",
        "撳": "揿",
        "講": "讲",
        "虛": "虚",
        "帶": "带",
        "評": "评",
        "幣": "币",
        "斷": "断",
        "現": "现",
        "豬": "猪",
        "盤": "盘",
        "監": "监",
        "會": "会",
        "騎": "骑",
        "掃": "扫",
        "維": "维",
        "頁": "页",
        "裝": "装",
        "廣": "广",
        "傳": "传",
        "體": "体",
    }
)

# 额外繁→简短语归一化（处理港式粤语/异体表达）
_PHRASE_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("唔记得", "不记得"),
    ("唔好话畀人听", "不要告诉其他人"),
    ("唔好打嚟", "不要告诉其他人"),
    ("唔好打来", "不要告诉其他人"),
    ("唔好打电话", "不要告诉其他人"),
    ("唔好打畀我", "不要告诉其他人"),
    ("唔好打给我", "不要告诉其他人"),
    ("唔好打过来", "不要告诉其他人"),
    ("畀人听", "告诉人"),
    ("换咗电话", "换了新号码"),
    ("换左电话", "换了新号码"),
    ("换咗号码", "换了新号码"),
    ("换左号码", "换了新号码"),
    ("急住用钱", "急需用钱"),
    ("急住", "急用"),
    ("快啲转账", "转账到陌生户口"),
    ("快啲过数", "转账到陌生户口"),
    ("转账畀我", "转账到陌生户口"),
    ("过数畀我", "转账到陌生户口"),
    ("过数", "转账"),
    ("揿连结", "点击链接"),
    ("揿链接", "点击链接"),
    ("连结", "链接"),
    ("帐户", "账户"),
    ("户口", "户口"),
    ("回乡卡", "回乡证"),
)

_STOP_TITLE_TOKENS: frozenset[str] = frozenset(
    {
        "骗案",
        "电话",
        "短信",
        "短讯",
        "诈骗",
        "假冒",
        "伪冒",
        "警惕",
        "提防",
        "慎防",
        "冒认",
        "以及",
        "内地",
        "香港",
    }
)


def _normalize_text(text: str) -> str:
    lowered = text.lower().translate(_TRAD_TO_SIMP)
    for src, dst in _PHRASE_REPLACEMENTS:
        lowered = lowered.replace(src, dst)
    # 移除常见中英文空白以便短语连续匹配
    return re.sub(r"[\s\u3000]+", "", lowered)


def _extract_title_keywords(title: str) -> List[str]:
    cleaned = re.sub(r"[「」『』《》【】（）()／/、，。！？：；·!?,.:;\"'-]+", " ", title)
    tokens: List[str] = []
    for part in cleaned.split():
        norm = _normalize_text(part)
        if len(norm) >= 2 and norm not in _STOP_TITLE_TOKENS and norm not in tokens:
            tokens.append(norm)
    return tokens


def _load_and_validate_db(db_path: Path) -> List[Dict[str, Any]]:
    if not db_path.exists() or not db_path.is_file():
        raise RuntimeError("SCAM_DB_NOT_FOUND")

    try:
        raw_text = db_path.read_text(encoding="utf-8")
        payload = json.loads(raw_text)
    except json.JSONDecodeError:
        raise RuntimeError("SCAM_DB_INVALID_JSON")
    except (OSError, UnicodeDecodeError):
        raise RuntimeError("SCAM_DB_NOT_FOUND")

    if not isinstance(payload, dict) or not isinstance(payload.get("cases"), list):
        raise RuntimeError("SCAM_DB_INVALID_SCHEMA")

    cases: List[Dict[str, Any]] = []
    for item in payload["cases"]:
        if not isinstance(item, dict):
            raise RuntimeError("SCAM_DB_INVALID_SCHEMA")
        for req_field in _REQUIRED_CASE_FIELDS:
            val = item.get(req_field)
            if req_field == "official_source":
                if not isinstance(val, dict):
                    raise RuntimeError("SCAM_DB_INVALID_SOURCE_FIELDS")
                for src_field in _REQUIRED_SOURCE_FIELDS:
                    sval = val.get(src_field)
                    if not isinstance(sval, str) or not sval.strip():
                        raise RuntimeError("SCAM_DB_INVALID_SOURCE_FIELDS")
                try:
                    SourceReference(
                        organization=val["organization"].strip(),
                        title=val["title"].strip(),
                        url=val["url"].strip(),
                        checked_date=val["checked_date"].strip(),
                    ).validate()
                except ValueError:
                    raise RuntimeError("SCAM_DB_INVALID_SOURCE_FIELDS")
            else:
                if not isinstance(val, str) or not val.strip():
                    raise RuntimeError("SCAM_DB_INVALID_SCHEMA")
        cases.append(item)

    return cases


def _score_case(norm_query: str, case: Dict[str, Any]) -> Tuple[int, List[str]]:
    score = 0
    matched_indicators: List[str] = []

    indicators = case.get("indicators", [])
    if isinstance(indicators, list):
        for ind in indicators:
            if not isinstance(ind, str) or not ind.strip():
                continue
            norm_ind = _normalize_text(ind)
            if norm_ind and norm_ind in norm_query:
                score += 3
                if ind not in matched_indicators:
                    matched_indicators.append(ind)

    tactics = case.get("common_tactics", [])
    if isinstance(tactics, list):
        for tactic in tactics:
            if not isinstance(tactic, str) or not tactic.strip():
                continue
            norm_tactic = _normalize_text(tactic)
            if norm_tactic and norm_tactic in norm_query:
                score += 2
                if tactic not in matched_indicators:
                    matched_indicators.append(tactic)

    for kw in _extract_title_keywords(str(case.get("title", ""))):
        if kw in norm_query:
            score += 1

    return score, matched_indicators


def search_scam_db(
    text: str,
    k: int = 3,
    *,
    db_path: Optional[Path] = None,
) -> ToolResult:
    """
    检索本地香港官方诈骗案例库，返回最多 k 条匹配案例与可溯源出处。
    """
    if not isinstance(text, str):
        result = ToolResult(
            ok=False,
            tool=ToolName.SEARCH_SCAM_DB.value,
            data={},
            sources=[],
            error="INVALID_INPUT_TYPE",
        )
        result.validate()
        return result

    if not isinstance(k, int) or isinstance(k, bool) or k < 1:
        result = ToolResult(
            ok=False,
            tool=ToolName.SEARCH_SCAM_DB.value,
            data={},
            sources=[],
            error="INVALID_K",
        )
        result.validate()
        return result

    target_path = Path(db_path) if db_path is not None else DEFAULT_SCAM_DB_PATH
    try:
        cases = _load_and_validate_db(target_path)
    except RuntimeError as exc:
        result = ToolResult(
            ok=False,
            tool=ToolName.SEARCH_SCAM_DB.value,
            data={},
            sources=[],
            error=str(exc),
        )
        result.validate()
        return result

    norm_query = _normalize_text(text)
    scored_matches: List[Tuple[int, Dict[str, Any], List[str]]] = []

    if norm_query:
        for case in cases:
            score, matched_indicators = _score_case(norm_query, case)
            if score >= MIN_MATCH_SCORE:
                scored_matches.append((score, case, matched_indicators))

    scored_matches.sort(key=lambda item: (-item[0], str(item[1].get("case_id", ""))))
    top_matches = scored_matches[:k]

    matches_payload: List[Dict[str, Any]] = []
    sources: List[Dict[str, str]] = []
    seen_source_keys: set[Tuple[str, str, str, str]] = set()

    for score, case, matched_indicators in top_matches:
        off_src = case["official_source"]
        src_ref = SourceReference(
            organization=off_src["organization"].strip(),
            title=off_src["title"].strip(),
            url=off_src["url"].strip(),
            checked_date=off_src["checked_date"].strip(),
        ).to_dict()
        key = (
            src_ref["organization"],
            src_ref["title"],
            src_ref["url"],
            src_ref["checked_date"],
        )
        if key not in seen_source_keys:
            seen_source_keys.add(key)
            sources.append(src_ref)

        matches_payload.append(
            {
                "case_id": case["case_id"],
                "title": case["title"],
                "scam_type": case["scam_type"],
                "score": score,
                "matched_indicators": matched_indicators,
                "summary": case["summary"],
                "recommended_actions": list(case.get("recommended_actions", [])),
                "official_source": src_ref,
                "evidence_type": case.get("evidence_type", "official_alert"),
                "confidence": case.get("confidence", "high"),
            }
        )

    if matches_payload:
        data = {
            "matches": matches_payload,
            "total_cases_scanned": len(cases),
            "note": "僅比對本地已收錄官方警示案例，供輔助核實參考，不代表官方即時通報。",
        }
    else:
        data = {
            "matches": [],
            "total_cases_scanned": len(cases),
            "note": "本地案例庫未命中相似案例。未命中不代表安全，仍請謹慎核實。",
        }

    result = ToolResult(
        ok=True,
        tool=ToolName.SEARCH_SCAM_DB.value,
        data=data,
        sources=sources,
        error=None,
    )
    result.validate()
    return result
