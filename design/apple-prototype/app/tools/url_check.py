"""
智赋香江｜B 模块离线工具：url_check

功能：
- 仅在本地提取文本中的 URL / 域名并执行规则与白名单风险检查。
- 严格离线执行：绝不访问任何用户提供的网址、不解析短链跳转、不发起 DNS/HTTP 请求。
- 返还 data["domains"] 供 A 模块编排器（agent/orchestrator.py）直接提取域名调用 lookup_official。
"""

from __future__ import annotations

import ipaddress
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

from tools.official_lookup import (
    OfficialSourcesError,
    is_domain_match,
    load_official_sources,
)

try:
    from schemas import SourceReference, ToolName, ToolResult
except ImportError:
    from Schemas import SourceReference, ToolName, ToolResult

# 常见短链域名（P0 不展开跳转，仅标记需核实）
SHORTENER_DOMAINS: frozenset[str] = frozenset(
    {
        "bit.ly",
        "tinyurl.com",
        "t.co",
        "goo.gl",
        "reurl.cc",
        "shorturl.at",
        "rb.gy",
        "is.gd",
        "cutt.ly",
        "ow.ly",
        "t.cn",
    }
)

# 高滥用免费/常见钓鱼顶级域
SUSPICIOUS_TLDS: frozenset[str] = frozenset(
    {
        ".xyz",
        ".top",
        ".cc",
        ".tk",
        ".ml",
        ".ga",
        ".cf",
        ".gq",
        ".buzz",
        ".click",
        ".vip",
        ".icu",
    }
)

# 常见香港官方与金融机构仿冒关键词 -> 关联的官方白名单域名（用于附带可核验官方提示来源）
BRAND_KEYWORDS: Dict[str, Optional[str]] = {
    "hongkongpost": "hongkongpost.hk",
    "hkpost": "hongkongpost.hk",
    "hketoll": "hketoll.gov.hk",
    "hkma": "hkma.gov.hk",
    "adcc": "adcc.gov.hk",
    "police": "adcc.gov.hk",
    "immd": "immd.gov.hk",
    "cyberdefender": "cyberdefender.hk",
    "scameter": "cyberdefender.hk",
    "ofca": "ofca.gov.hk",
    "td-hk": "td.gov.hk",
    "sfc-hk": "sfc.hk",
    "sfchk": "sfc.hk",
    "ird-hk": "ird.gov.hk",
    "irdhk": "ird.gov.hk",
    "whatsapp-web": "cyberdefender.hk",
    "whatsappweb": "cyberdefender.hk",
    "gov-hk": None,
    "govhk": None,
    "hsbc": None,
    "bochk": None,
    "hangseng": None,
    "payme": None,
    "alipayhk": None,
    "octopus": None,
    "sfexpress": None,
    "sf-express": None,
    "ehealth": None,
    "hago": None,
}

# HTTP 明文链接下需要重点留意的敏感路径关键词
SENSITIVE_PATH_KEYWORDS: tuple[str, ...] = (
    "pay",
    "login",
    "verify",
    "parcel",
    "otp",
    "bank",
    "signin",
    "account",
    "tax",
    "refund",
    "update",
    "fee",
)

_TRAILING_PUNCT = ".,;:!?)]}>'\"。，；：！？）】》」』、"

_SCHEME_TOKEN_RE = re.compile(
    r"\b(?:https?|ftp|javascript|data)://[^\s<>\"'，。！？；：、（）【】「」『』]*|\b(?:javascript|data):[^\s<>\"'，。！？；：、（）【】「」『』]+",
    re.IGNORECASE,
)
_WWW_TOKEN_RE = re.compile(
    r"(?<![/\w.-])www\.[^\s<>\"'，。！？；：、（）【】「」『』]+",
    re.IGNORECASE,
)
# 仅匹配带明确 TLD（>=2 个字母或 xn-- Punycode）且前面不是 @ / 字母数字的裸域名
_BARE_DOMAIN_RE = re.compile(
    r"(?<![@\w/.-])((?:[a-zA-Z0-9\u0080-\uffff-]+\.)+(?:xn--[a-zA-Z0-9-]+|[a-zA-Z]{2,24}))(?:/[^\s<>\"'，。！？；：、（）【】「」『』]*)?",
    re.IGNORECASE,
)
_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")


def _clean_token(token: str) -> str:
    return token.strip().rstrip(_TRAILING_PUNCT)


def _is_ip_or_local(host: str) -> bool:
    h = host.strip().rstrip(".").lower()
    if h == "localhost" or h.endswith(".localhost") or h.endswith(".local"):
        return True
    try:
        ipaddress.ip_address(h.strip("[]"))
        return True
    except ValueError:
        return False


def _detect_punycode_or_homograph(host: str) -> bool:
    h = host.lower()
    if "xn--" in h:
        return True
    has_non_ascii = any(ord(ch) > 127 for ch in h)
    if has_non_ascii:
        return True
    scripts: Set[str] = set()
    for ch in h:
        if ch.isalpha():
            name = unicodedata.name(ch, "")
            if name:
                scripts.add(name.split()[0])
    return len(scripts) > 1


def _has_embedded_userinfo(raw_url: str, scheme: str) -> bool:
    if scheme not in ("http", "https", "ftp"):
        return False
    after_scheme = raw_url.split("://", 1)[1] if "://" in raw_url else raw_url
    authority = re.split(r"[/?#]", after_scheme, maxsplit=1)[0]
    return "@" in authority


def _extract_candidates(text: str) -> Tuple[List[str], List[str]]:
    """从文本中提取 (合法待分析 URL/域名列表, 畸形 URL 列表)。"""
    found: List[str] = []
    malformed: List[str] = []
    occupied: List[Tuple[int, int]] = []

    def _overlaps(start: int, end: int) -> bool:
        return any(not (end <= s or start >= e) for s, e in occupied)

    # 1. 带协议 token（优先提取，避免 https://user@evil.invalid 被邮箱正则截断）
    for m in _SCHEME_TOKEN_RE.finditer(text):
        if _overlaps(m.start(), m.end()):
            continue
        raw = _clean_token(m.group(0))
        if not raw:
            continue
        occupied.append((m.start(), m.end()))
        low = raw.lower()
        if low.startswith(("javascript:", "data:")):
            found.append(raw)
            continue
        try:
            parsed = urlparse(raw)
            host = parsed.hostname
            _ = parsed.port  # 触发非法端口校验
            if not host or host.startswith(".") or host.endswith(".") or ".." in host:
                malformed.append(raw)
            else:
                found.append(raw)
        except ValueError:
            malformed.append(raw)

    # 2. 标记独立邮箱区间，避免将邮箱域名误提为裸域名链接
    for m in _EMAIL_RE.finditer(text):
        if not _overlaps(m.start(), m.end()):
            occupied.append((m.start(), m.end()))

    # 3. www. 开头无协议链接
    for m in _WWW_TOKEN_RE.finditer(text):
        if _overlaps(m.start(), m.end()):
            continue
        raw = _clean_token(m.group(0))
        if not raw:
            continue
        occupied.append((m.start(), m.end()))
        try:
            parsed = urlparse(f"http://{raw}")
            host = parsed.hostname
            _ = parsed.port
            if not host or "." not in host:
                malformed.append(raw)
            else:
                found.append(raw)
        except ValueError:
            malformed.append(raw)

    # 3. 裸域名链接
    for m in _BARE_DOMAIN_RE.finditer(text):
        if _overlaps(m.start(), m.end()):
            continue
        raw = _clean_token(m.group(0))
        if not raw:
            continue
        # 跳过形如 "foo.py" / "test.json" 等明显代码文件后缀之外的非链接数字组合
        domain_part = m.group(1).lower()
        if domain_part.endswith((".py", ".json", ".csv", ".md", ".txt", ".pdf")):
            continue
        occupied.append((m.start(), m.end()))
        found.append(raw)

    return found, malformed


def _match_official_rows(domain: str, official_rows: List[Dict[str, str]]) -> List[Dict[str, str]]:
    return [row for row in official_rows if is_domain_match(domain, row["domain"])]


def _make_source_ref(row: Dict[str, str]) -> Dict[str, str]:
    return SourceReference(
        organization=row["organization"],
        title=row["title"],
        url=row["url"],
        checked_date=row["checked_date"],
    ).to_dict()


def url_check(
    text: str,
    *,
    official_sources_path: Optional[Path] = None,
) -> ToolResult:
    """
    对输入文本中的 URL / 域名执行纯离线风险检查。
    返回 ToolResult，其中 data["domains"] 供 A 模块编排器串联 lookup_official。
    """
    if not isinstance(text, str):
        result = ToolResult(
            ok=False,
            tool=ToolName.URL_CHECK.value,
            data={},
            sources=[],
            error="INVALID_INPUT_TYPE",
        )
        result.validate()
        return result

    try:
        official_rows = load_official_sources(official_sources_path)
    except OfficialSourcesError:
        result = ToolResult(
            ok=False,
            tool=ToolName.URL_CHECK.value,
            data={},
            sources=[],
            error="OFFICIAL_SOURCES_LOAD_ERROR",
        )
        result.validate()
        return result

    official_rows_by_domain = {row["domain"]: row for row in official_rows}
    candidates, malformed_urls = _extract_candidates(text)

    urls_found: List[Dict[str, Any]] = []
    domains: List[str] = []
    seen_domains: Set[str] = set()
    sources: List[Dict[str, str]] = []
    seen_source_keys: Set[Tuple[str, str, str, str]] = set()

    def _add_source(row: Dict[str, str]) -> None:
        src = _make_source_ref(row)
        key = (src["organization"], src["title"], src["url"], src["checked_date"])
        if key not in seen_source_keys:
            seen_source_keys.add(key)
            sources.append(src)

    for raw in candidates:
        low = raw.lower()
        risk_signals: List[str] = []

        if low.startswith(("javascript:", "data:")):
            scheme = low.split(":", 1)[0]
            risk_signals.append("non_http_scheme")
            urls_found.append(
                {
                    "url": raw,
                    "domain": "",
                    "scheme": scheme,
                    "is_official_whitelist": False,
                    "risk_signals": risk_signals,
                    "suspicious": True,
                }
            )
            continue

        has_scheme = "://" in raw
        parse_target = raw if has_scheme else f"http://{raw}"
        parsed = urlparse(parse_target)
        scheme = parsed.scheme.lower() if has_scheme else "unknown"
        domain = (parsed.hostname or "").strip().rstrip(".").lower()

        if domain and domain not in seen_domains:
            seen_domains.add(domain)
            domains.append(domain)

        matched_rows = _match_official_rows(domain, official_rows) if domain else []
        is_official = len(matched_rows) > 0
        for row in matched_rows:
            _add_source(row)

        if scheme not in ("http", "https", "unknown"):
            risk_signals.append("non_http_scheme")

        if _has_embedded_userinfo(raw, scheme):
            risk_signals.append("embedded_userinfo")

        if domain and _is_ip_or_local(domain):
            risk_signals.append("ip_or_local_host")

        if domain and any(is_domain_match(domain, s) for s in SHORTENER_DOMAINS):
            risk_signals.append("url_shortener")

        if domain and _detect_punycode_or_homograph(domain):
            risk_signals.append("punycode_or_homograph")

        if domain and not is_official:
            # 去掉点号与连字符前先检查原始域名，覆盖 hkpost / gov-hk / hongkongpost 等仿冒写法
            compact_domain = domain.replace(".", "")
            for kw, ref_domain in BRAND_KEYWORDS.items():
                if kw in domain or (kw != "gov-hk" and kw in compact_domain):
                    if "brand_impersonation" not in risk_signals:
                        risk_signals.append("brand_impersonation")
                    if ref_domain and ref_domain in official_rows_by_domain:
                        _add_source(official_rows_by_domain[ref_domain])
                    break

            for tld in SUSPICIOUS_TLDS:
                if domain.endswith(tld):
                    risk_signals.append("suspicious_tld")
                    break

            if len(domain.split(".")) >= 4 and not _is_ip_or_local(domain):
                risk_signals.append("excessive_subdomains")

        if scheme == "http" and not is_official:
            path_and_query = f"{parsed.path}?{parsed.query}".lower()
            if any(word in path_and_query for word in SENSITIVE_PATH_KEYWORDS):
                risk_signals.append("insecure_http_with_sensitive_path")

        urls_found.append(
            {
                "url": raw,
                "domain": domain,
                "scheme": scheme,
                "is_official_whitelist": is_official,
                "risk_signals": risk_signals,
                "suspicious": len(risk_signals) > 0,
            }
        )

    has_suspicious_url = any(item["suspicious"] for item in urls_found) or len(malformed_urls) > 0
    if not urls_found and not malformed_urls:
        summary = "訊息中未檢測到網址或域名；仍須結合發訊人與話術判斷。"
    elif has_suspicious_url:
        summary = (
            f"共檢測到 {len(urls_found)} 個網址／域名、{len(malformed_urls)} 個畸形連結，"
            "存在可疑特徵，請勿直接點擊。"
        )
    elif all(item["is_official_whitelist"] for item in urls_found):
        summary = f"共檢測到 {len(urls_found)} 個網址／域名，均命中本地已登記官方域名表（仍請核對全文內容）。"
    else:
        summary = f"共檢測到 {len(urls_found)} 個網址／域名，暫未命中明顯規則特徵，但未在官方域名表中確認。"

    result = ToolResult(
        ok=True,
        tool=ToolName.URL_CHECK.value,
        data={
            "domains": domains,
            "urls_found": urls_found,
            "malformed_urls": malformed_urls,
            "has_suspicious_url": has_suspicious_url,
            "summary": summary,
            "note": "僅基於本地規則與白名單作離線檢查，未訪問任何網址；未發現異常不代表安全。",
        },
        sources=sources,
        error=None,
    )
    result.validate()
    return result
