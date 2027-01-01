"""
智赋香江｜B 模块离线工具：official_lookup

功能：
- 查询本地 data/official_sources.csv 中已登记、已核对的香港官方来源域名。
- 严格离线执行，不做任何联网请求。
- 采用严格域名/子域名边界匹配，防止仿冒域名误判为官方（如 hongkongpost.hk.evil.com）。
- 未命中仅表示本地表未收录，不代表安全，也不代表已证实为诈骗。
"""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

try:
    from schemas import SourceReference, ToolName, ToolResult
except ImportError:
    from Schemas import SourceReference, ToolName, ToolResult

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OFFICIAL_SOURCES_PATH = PROJECT_ROOT / "data" / "official_sources.csv"
REQUIRED_COLUMNS = ("organization", "title", "domain", "url", "checked_date")

_DOMAIN_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


class OfficialSourcesError(Exception):
    """本地官方来源表加载或校验异常（仅携带不含用户原文的错误码）。"""

    def __init__(self, error_code: str) -> None:
        super().__init__(error_code)
        self.error_code = error_code


def _normalize_domain(raw: str) -> Optional[str]:
    """
    将域名或 URL 规范化为小写纯主机名（去除协议、路径、查询参数、端口和末尾点号）。
    非法格式返回 None。
    """
    if not isinstance(raw, str):
        return None
    candidate = raw.strip()
    if not candidate or any(ch.isspace() for ch in candidate):
        return None

    try:
        parsed = urlparse(candidate if "://" in candidate else f"http://{candidate}")
    except ValueError:
        return None

    hostname = parsed.hostname
    if not hostname:
        return None

    normalized = hostname.strip().rstrip(".").lower()
    if not normalized or ".." in normalized:
        return None

    # 校验端口字段（如有）是否为合法数值，避免 malformed 输入被静默放行
    try:
        _ = parsed.port
    except ValueError:
        return None

    # 拒绝包含非法控制字符或明显非域名的字符
    if any(ord(ch) < 32 or ch in "/\\?#@:" for ch in normalized):
        return None

    labels = normalized.split(".")
    if len(labels) < 2:
        return None

    # ASCII 主机名逐段校验 DNS label；若含非 ASCII 字符（IDN），拒绝作为官方表合法查询值之外的乱码
    for label in labels:
        if not label:
            return None
        if label.isascii() and not _DOMAIN_LABEL_RE.match(label):
            return None

    return normalized


def is_domain_match(candidate_domain: str, official_domain: str) -> bool:
    """
    严格防仿冒域名匹配：仅接受完全一致或合法子域名。
    例如：www.hongkongpost.hk 匹配 hongkongpost.hk；
          hongkongpost.hk.evil.com 与 fakehongkongpost.hk 均不匹配。
    """
    cand = candidate_domain.strip().rstrip(".").lower()
    off = official_domain.strip().rstrip(".").lower()
    if not cand or not off:
        return False
    return cand == off or cand.endswith(f".{off}")


def load_official_sources(
    csv_path: Optional[Path] = None,
) -> List[Dict[str, str]]:
    """
    读取并校验本地 official_sources.csv。
    失败时抛出携带安全错误码的 OfficialSourcesError。
    """
    target_path = Path(csv_path) if csv_path is not None else DEFAULT_OFFICIAL_SOURCES_PATH
    if not target_path.exists() or not target_path.is_file():
        raise OfficialSourcesError("OFFICIAL_SOURCES_NOT_FOUND")

    try:
        with target_path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            fieldnames = reader.fieldnames or []
            if not all(col in fieldnames for col in REQUIRED_COLUMNS):
                raise OfficialSourcesError("OFFICIAL_SOURCES_INVALID_SCHEMA")

            rows: List[Dict[str, str]] = []
            for row in reader:
                if row is None:
                    continue
                cleaned: Dict[str, str] = {}
                for col in REQUIRED_COLUMNS:
                    val = row.get(col)
                    if not isinstance(val, str) or not val.strip():
                        raise OfficialSourcesError("OFFICIAL_SOURCES_INVALID_ROW")
                    cleaned[col] = val.strip()

                normalized_domain = _normalize_domain(cleaned["domain"])
                if not normalized_domain:
                    raise OfficialSourcesError("OFFICIAL_SOURCES_INVALID_ROW")
                cleaned["domain"] = normalized_domain

                # 复用 schemas.SourceReference 校验必要溯源字段
                SourceReference(
                    organization=cleaned["organization"],
                    title=cleaned["title"],
                    url=cleaned["url"],
                    checked_date=cleaned["checked_date"],
                ).validate()
                rows.append(cleaned)
    except OfficialSourcesError:
        raise
    except (OSError, UnicodeDecodeError, csv.Error, ValueError):
        raise OfficialSourcesError("OFFICIAL_SOURCES_INVALID_SCHEMA")

    return rows


def _make_source_ref(row: Dict[str, str]) -> Dict[str, str]:
    ref = SourceReference(
        organization=row["organization"],
        title=row["title"],
        url=row["url"],
        checked_date=row["checked_date"],
    )
    return ref.to_dict()


def lookup_official(
    domain: str,
    *,
    csv_path: Optional[Path] = None,
) -> ToolResult:
    """
    在本地 data/official_sources.csv 中查询域名是否属于已登记官方来源。
    返回经 schemas.ToolResult 校验的结构化对象。
    """
    normalized = _normalize_domain(domain)
    if not normalized:
        result = ToolResult(
            ok=False,
            tool=ToolName.LOOKUP_OFFICIAL.value,
            data={},
            sources=[],
            error="INVALID_DOMAIN",
        )
        result.validate()
        return result

    try:
        rows = load_official_sources(csv_path)
    except OfficialSourcesError as exc:
        result = ToolResult(
            ok=False,
            tool=ToolName.LOOKUP_OFFICIAL.value,
            data={},
            sources=[],
            error=exc.error_code,
        )
        result.validate()
        return result

    matches: List[Dict[str, str]] = []
    sources: List[Dict[str, str]] = []
    seen_source_keys: set[Tuple[str, str, str, str]] = set()

    for row in rows:
        if is_domain_match(normalized, row["domain"]):
            matches.append(
                {
                    "domain": row["domain"],
                    "organization": row["organization"],
                    "title": row["title"],
                    "url": row["url"],
                    "checked_date": row["checked_date"],
                    "match_type": "exact" if normalized == row["domain"] else "subdomain",
                }
            )
            src = _make_source_ref(row)
            key = (src["organization"], src["title"], src["url"], src["checked_date"])
            if key not in seen_source_keys:
                seen_source_keys.add(key)
                sources.append(src)

    if matches:
        data = {
            "query_domain": normalized,
            "matched": True,
            "matches": matches,
            "note": "僅核對本地已登記官方來源表，不代表即時核驗或絕對安全。",
        }
    else:
        data = {
            "query_domain": normalized,
            "matched": False,
            "matches": [],
            "note": "未在本地官方來源表中找到該域名。未命中不代表安全，亦不代表已證實為詐騙，請透過獨立官方渠道核實。",
        }

    result = ToolResult(
        ok=True,
        tool=ToolName.LOOKUP_OFFICIAL.value,
        data=data,
        sources=sources,
        error=None,
    )
    result.validate()
    return result
