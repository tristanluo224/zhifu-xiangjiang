"""
智赋香江｜长者反诈 AI 助手 — 本地隐私脱敏模块 (V1.2)

对应模块边界：A 模块（隐私与风险推理）
对应规范文档：SPEC.md、docs/03_TECH_SPEC_DRAFT.md、docs/09_PRIVACY_AND_SAFETY.md

设计原则：
1. 本地优先（Local-First）：所有脱敏操作仅在本机内存完成，在文本发送给外部模型或
   TTS 服务之前执行。
2. 失败即熔断（Fail-Closed）：只要输入非法、正则异常或二次复查发现敏感原值残留，
   一律返回 ok=False 且清空 redacted_text，由编排器阻断外发并回退到 UNKNOWN。
3. 零明文日志：函数内部不打印、不落盘、不在 error_code 中回显任何用户原始文本。
4. 精度与防误伤并重：
   - 规则链可插拔：支持 HKID、护照/回乡证、银行卡号、一次性验证码（OTP）、
     FPS 转数快识别码、香港/内地电话、电子邮箱；
   - 算法级校验：无括号 HKID 启用模 11 校验码，银行卡启用 Luhn 校验，降低快递单号/订单号误报；
   - 公开热线白名单豁免：保留香港警方防骗易 18222、香港邮政等公开官方热线，避免影响反诈判断。
5. 诚实声明边界：仅覆盖有明确格式的字段，不宣称能完整识别自由文本中的人名或住址。

12/22 后续改进说明：
- 仅脱敏不保留展示位置信息，遵循“零明文日志”的最小实现；
  可在 RedactionResult 中补充 redaction_count（各类型替换次数），让 C 端向长者直观提示“已在本机自动遮盖 1 个身份证号、1 个电话”，增强信任感。
- P1 本地 OCR 文本容错，P0 仅面向粘贴文本；
  P1 做截图 OCR 时，可在脱敏前增加轻度规整层（处理 OCR 常见的全角数字、多余空格或 O/0 误识别），再送入同一套脱敏与二次残留检查。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Dict, FrozenSet, Iterable, List, Optional, Pattern, Tuple

try:
    from schemas import RedactionResult
except ImportError:  # 兼容本地文件名暂为 Schemas.py 的情况
    from Schemas import RedactionResult


# =============================================================================
# 1. 算法级校验与公开热线白名单（降低误报，保护官方公开热线）
# =============================================================================

# 香港公开官方热线白名单（存储纯数字规范化形式，不含 +852 / 空格 / 连字符）
PUBLIC_HOTLINE_WHITELIST: FrozenSet[str] = frozenset(
    {
        "999",       # 香港紧急求助热线
        "18222",     # 香港警务处防骗易咨询热线（ADCC）
        "1823",      # 香港特区政府 1823 综合查询热线
        "29212222",  # 香港邮政一般查询热线
        "28246111",  # 香港入境事务处查询热线
        "28788196",  # 香港金融管理局查询热线
        "29616333",  # 通讯事务管理局办公室查询热线
        "25277177",  # 香港警务处反诈骗协调中心/警方热线示例
        "28605012",  # 香港警务处网络及科技罪案热线
        "38537333",  # 运输署「易通行」客户服务热线
        "22311222",  # 香港证券及期货事务监察委员会（SFC）查询热线
        "1878088",   # 香港税务局查询热线
    }
)

# 脱敏类型的香港繁体中文可读标签（供前端与限制说明向长者直观展示，避免暴露英文代码名）
REDACTION_TYPE_LABELS_ZH_HK: Dict[str, str] = {
    "hkid": "身份證號碼",
    "travel_doc": "護照／回鄉證號碼",
    "bank_card": "銀行卡號碼",
    "otp": "一次性驗證碼",
    "fps_id": "轉數快識別碼",
    "phone": "電話號碼",
    "email": "電郵地址",
}


def format_redaction_summary_zh_hk(
    redaction_counts: Optional[Dict[str, int]] = None,
    matched_types: Optional[List[str]] = None,
) -> str:
    """将本地脱敏计数转为长者易懂的香港繁体中文摘要（不含任何明文）。"""
    counts = redaction_counts or {}
    parts: List[str] = []
    ordered_keys = list(counts.keys()) if counts else list(matched_types or [])
    for key in ordered_keys:
        label = REDACTION_TYPE_LABELS_ZH_HK.get(key, key)
        num = counts.get(key)
        if isinstance(num, int) and num > 0:
            parts.append(f"{num} 個{label}")
        else:
            parts.append(label)
    return "、".join(parts)


def is_valid_hkid_checksum(raw_hkid: str) -> bool:
    """
    香港身份证号（HKID）模 11 校验码算法：
    - 1 位字母前缀：前补空格（值 36）+ 字母（A=10..Z=35）+ 6 位数字；
    - 2 位字母前缀：2 位字母（A=10..Z=35）+ 6 位数字；
    - 8 位字符分别乘以权重 [9, 8, 7, 6, 5, 4, 3, 2] 求和后对 11 取余：
      rem == 0 -> '0'；rem == 1 -> 'A'；其余 -> str(11 - rem)。
    """
    cleaned = re.sub(r"[\s()（）]", "", raw_hkid).upper()
    m = re.fullmatch(r"([A-Z]{1,2})(\d{6})([0-9A])", cleaned)
    if not m:
        return False

    prefix, digits, check_char = m.groups()
    if len(prefix) == 1:
        values = [36, ord(prefix[0]) - ord("A") + 10]
    else:
        values = [ord(prefix[0]) - ord("A") + 10, ord(prefix[1]) - ord("A") + 10]
    values.extend(int(ch) for ch in digits)

    weights = (9, 8, 7, 6, 5, 4, 3, 2)
    total = sum(v * w for v, w in zip(values, weights))
    rem = total % 11
    if rem == 0:
        expected = "0"
    elif rem == 1:
        expected = "A"
    else:
        expected = str(11 - rem)
    return check_char == expected


def is_valid_luhn(digits_only: str) -> bool:
    """
    银行卡号 Luhn（模 10）校验算法，用于区分真实银行卡号与普通 13–19 位订单号/运单号。
    """
    if not digits_only.isdigit() or not (13 <= len(digits_only) <= 19):
        return False
    total = 0
    for idx, ch in enumerate(reversed(digits_only)):
        val = int(ch)
        if idx % 2 == 1:
            val *= 2
            if val > 9:
                val -= 9
        total += val
    return total % 10 == 0


def _normalize_phone_digits(raw_phone: str) -> str:
    """将电话候选串规范化为本地纯数字（去除非数字及香港 +852/852 前缀）。"""
    digits = re.sub(r"\D", "", raw_phone)
    if len(digits) == 11 and digits.startswith("852"):
        return digits[3:]
    return digits


# =============================================================================
# 2. 可插拔脱敏规则链（按“长/高特异性 → 上下文敏感码 → 通用号码”排序）
# =============================================================================


@dataclass(frozen=True)
class _RedactionRule:
    """单条本地正则脱敏规则（支持可选守卫替换函数）。"""

    rule_type: str
    placeholder: str
    pattern: Pattern[str]
    # 返回 (替换后文本, 是否实际执行了脱敏)
    replacer: Optional[Callable[[re.Match[str], FrozenSet[str]], Tuple[str, bool]]] = None


# 规则 1：香港身份证号（HKID）
# - 带半角/全角括号（如 A123456(7)、K654321（0））：形态高度明确，直接脱敏（防止虚构/笔误证件号漏脱）；
# - 无括号形式（如 A1234563、AB123456A）：必须通过模 11 校验码才脱敏，防止误伤物流单号/商品编码（如 SF1234567）。
_HKID_PATTERN = re.compile(
    r"(?<![A-Za-z0-9/])"
    r"(?:"
    r"[A-Za-z]{1,2}\d{6}[\(（][0-9Aa][\)）]"
    r"|"
    r"[A-Z]{1,2}\d{6}[0-9A]"
    r")"
    r"(?![A-Za-z0-9])"
)


def _replace_hkid(match: re.Match[str], _whitelist: FrozenSet[str]) -> Tuple[str, bool]:
    raw = match.group(0)
    has_brackets = any(ch in raw for ch in ("(", ")", "（", "）"))
    if has_brackets or is_valid_hkid_checksum(raw):
        return "[HKID]", True
    return raw, False


# 规则 2：护照 / 回乡证号（明确前缀 + 固定位数）
# - 港澳居民来往内地通行证（回乡证）：H/M + 8 位或 10 位数字（如 H12345678、M1234567801）
# - 中国普通护照：E/G + 8 位数字 或 E + 字母 + 7 位数字（如 E12345678、EA1234567）
# - 香港特区护照：K + 8 位数字（如 K12345678）
_TRAVEL_DOC_PATTERN = re.compile(
    r"(?<![A-Za-z0-9/])"
    r"(?:"
    r"[HM]\d{8}(?:\d{2})?"
    r"|"
    r"E[A-Z]\d{7}"
    r"|"
    r"[EGK]\d{8}"
    r")"
    r"(?![A-Za-z0-9])"
)

# 规则 3：银行卡号 / 长金融账号（13–19 位数字，须通过 Luhn 校验）
# 必须在电话号码规则之前运行，防止 16 位银行卡号被拆成两段 8 位电话号。
_BANK_CARD_PATTERN = re.compile(
    r"(?<!\d)(?:\d{4}[-\s]?){3}\d{1,7}(?!\d)"
    r"|"
    r"(?<!\d)\d{13,19}(?!\d)"
)


def _replace_bank_card(match: re.Match[str], _whitelist: FrozenSet[str]) -> Tuple[str, bool]:
    raw = match.group(0)
    digits_only = re.sub(r"\D", "", raw)
    if is_valid_luhn(digits_only):
        return "[BANK_CARD]", True
    return raw, False


# 规则 4：一次性验证码（OTP）— 结合上下文关键词 + 4–8 位数字（含 WhatsApp 6 位转移码 123-456），仅替换数字部分并保留语义提示
_OTP_PATTERN = re.compile(
    r"((?:验证码|驗證碼|动态码|動態碼|一次密碼|一次性密码|校验码|校驗碼|安全码|安全碼"
    r"|登入碼|登录码|轉移碼|转移码|認證碼|认证码|確認碼|确认码"
    r"|OTP|verification\s*code|passcode)"
    r"[\s:：为為是]{0,4})"
    r"(\d{3}-\d{3}|\d{4,8})(?!\d)",
    re.IGNORECASE,
)


def _replace_group2_with(placeholder: str) -> Callable[[re.Match[str], FrozenSet[str]], Tuple[str, bool]]:
    def _inner(match: re.Match[str], _whitelist: FrozenSet[str]) -> Tuple[str, bool]:
        return f"{match.group(1)}{placeholder}", True

    return _inner


# 规则 5：FPS 转数快识别码 — 结合上下文关键词 + 7–9 位数字识别码，排在电话规则之前防止 8 位识别码被误判为电话
_FPS_ID_PATTERN = re.compile(
    r"((?:FPS(?:\s*ID|\s*識別碼|\s*识别码)?|转数快(?:识别码|號碼|号码|ID)?|轉數快(?:識別碼|號碼|ID)?|快速支付(?:识别码|識別碼)?)"
    r"[\s:：为為是号號]{0,4})"
    r"(\d{7,9})(?!\d)",
    re.IGNORECASE,
)

# 规则 6：香港及内地常见电话号码（带公开官方热线白名单豁免）
_PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:"
    r"(?:\+?852[-\s]?)[2356789]\d{3}[-\s]?\d{4}"
    r"|"
    r"(?:\+?86[-\s]?)1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}"
    r"|"
    r"1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}"
    r"|"
    r"[2356789]\d{3}[-\s]?\d{4}"
    r")(?!\d)"
)


def _replace_phone(match: re.Match[str], whitelist: FrozenSet[str]) -> Tuple[str, bool]:
    raw = match.group(0)
    normalized = _normalize_phone_digits(raw)
    if normalized in whitelist:
        return raw, False
    return "[PHONE]", True


# 规则 7：电子邮箱地址（明确格式，避免泄露个人邮箱，不影响纯 URL 域名）
_EMAIL_PATTERN = re.compile(
    r"(?<![A-Za-z0-9._%+-])"
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
    r"(?![A-Za-z0-9._%+-])"
)

# 按执行优先级排列的可插拔脱敏规则链
REDACTION_RULES: Tuple[_RedactionRule, ...] = (
    _RedactionRule(rule_type="hkid", placeholder="[HKID]", pattern=_HKID_PATTERN, replacer=_replace_hkid),
    _RedactionRule(rule_type="travel_doc", placeholder="[TRAVEL_DOC]", pattern=_TRAVEL_DOC_PATTERN),
    _RedactionRule(rule_type="bank_card", placeholder="[BANK_CARD]", pattern=_BANK_CARD_PATTERN, replacer=_replace_bank_card),
    _RedactionRule(rule_type="otp", placeholder="[OTP]", pattern=_OTP_PATTERN, replacer=_replace_group2_with("[OTP]")),
    _RedactionRule(rule_type="fps_id", placeholder="[FPS_ID]", pattern=_FPS_ID_PATTERN, replacer=_replace_group2_with("[FPS_ID]")),
    _RedactionRule(rule_type="phone", placeholder="[PHONE]", pattern=_PHONE_PATTERN, replacer=_replace_phone),
    _RedactionRule(rule_type="email", placeholder="[EMAIL]", pattern=_EMAIL_PATTERN),
)

# 二次残留复查使用的核心高敏规则（与主链共用同一套校验守卫，避免白名单热线或非卡号单号误触发熔断）
_RESIDUAL_CHECK_RULES: Tuple[_RedactionRule, ...] = REDACTION_RULES[:6]

# 诚实边界说明（对应 docs/09_PRIVACY_AND_SAFETY.md）
REDACTION_SCOPE_NOTE = (
    "本地脱敏仅覆盖明确格式字段（香港身份证号、护照/回乡证、通过 Luhn 校验的银行卡号、"
    "一次性验证码、FPS 转数快识别码、非公开热线电话号码、电子邮箱），"
    "不保证识别自由文本中的姓名、住址或其他非结构化个人资料。"
)


# =============================================================================
# 3. 辅助函数：规则执行与二次残留检查
# =============================================================================


def _apply_rule(
    rule: _RedactionRule,
    text: str,
    whitelist: FrozenSet[str],
) -> Tuple[str, int]:
    """执行单条脱敏规则，返回 (替换后文本, 实际替换次数)。"""
    if rule.replacer is None:
        return rule.pattern.subn(rule.placeholder, text)

    replaced_count = 0

    def _callback(match: re.Match[str]) -> str:
        nonlocal replaced_count
        out, changed = rule.replacer(match, whitelist)  # type: ignore[misc]
        if changed:
            replaced_count += 1
        return out

    return rule.pattern.sub(_callback, text), replaced_count


def _has_sensitive_residual(redacted_text: str, whitelist: FrozenSet[str]) -> bool:
    """
    脱敏后二次复查：复用同一套守卫逻辑检查是否仍残留应脱敏而未脱敏的高敏字段。
    """
    for rule in _RESIDUAL_CHECK_RULES:
        for match in rule.pattern.finditer(redacted_text):
            if rule.replacer is None:
                return True
            _, would_redact = rule.replacer(match, whitelist)
            if would_redact:
                return True
    return False


# =============================================================================
# 4. 对外主入口：redact_sensitive_text(text) -> RedactionResult
# =============================================================================


def redact_sensitive_text(
    text: str,
    *,
    whitelisted_numbers: Optional[Iterable[str]] = None,
) -> RedactionResult:
    """
    对用户粘贴的原始消息文本执行本地脱敏。

    参数：
        text: 用户输入的原始字符串。
        whitelisted_numbers: 可选的额外公开热线白名单（会自动与 PUBLIC_HOTLINE_WHITELIST 合并）。

    返回：
        RedactionResult:
            - ok=True 时，redacted_text 为可安全外发给模型的脱敏文本，
              matched_types 记录命中的所有敏感字段类型（去重并保持规则顺序）。
            - ok=False 时，redacted_text 为空字符串，error_code 仅记录错误码
              （绝不包含用户原文），上游必须中止外发。
    """
    # 1. 输入类型校验（Fail-Closed）
    if not isinstance(text, str):
        return RedactionResult(
            ok=False,
            redacted_text="",
            matched_types=[],
            error_code="INVALID_INPUT_TYPE",
            note=REDACTION_SCOPE_NOTE,
        )

    # 空文本直接视为无需脱敏的安全通过
    if not text.strip():
        return RedactionResult(
            ok=True,
            redacted_text=text,
            matched_types=[],
            error_code=None,
            note=REDACTION_SCOPE_NOTE,
        )

    try:
        effective_whitelist = PUBLIC_HOTLINE_WHITELIST
        if whitelisted_numbers is not None:
            extra = {_normalize_phone_digits(str(num)) for num in whitelisted_numbers}
            effective_whitelist = PUBLIC_HOTLINE_WHITELIST | frozenset(n for n in extra if n)

        current_text = text
        matched_types: List[str] = []
        redaction_counts: Dict[str, int] = {}

        # 2. 按优先级依次执行脱敏规则
        for rule in REDACTION_RULES:
            new_text, count = _apply_rule(rule, current_text, effective_whitelist)
            if count > 0:
                matched_types.append(rule.rule_type)
                redaction_counts[rule.rule_type] = count
                current_text = new_text

        # 3. 二次残留安全复查：确保高敏格式原值零残留
        if _has_sensitive_residual(current_text, effective_whitelist):
            return RedactionResult(
                ok=False,
                redacted_text="",
                matched_types=matched_types,
                redaction_counts={},
                error_code="REDACTION_RESIDUAL_DETECTED",
                note=REDACTION_SCOPE_NOTE,
            )

        result = RedactionResult(
            ok=True,
            redacted_text=current_text,
            matched_types=matched_types,
            redaction_counts=redaction_counts,
            error_code=None,
            note=REDACTION_SCOPE_NOTE,
        )
        result.validate()
        return result

    except Exception:
        # 严禁在异常或错误码中泄露任何原始输入
        return RedactionResult(
            ok=False,
            redacted_text="",
            matched_types=[],
            error_code="REDACTION_INTERNAL_ERROR",
            note=REDACTION_SCOPE_NOTE,
        )


if __name__ == "__main__":
    # 使用纯虚构样本快速自检（银行卡采用 Luhn 合法虚构卡号 4111-1111-1111-1111）
    sample_text = (
        "【虚构测试】陈先生，身份证 A123456(3)、回乡证 H12345678、卡号 4111-1111-1111-1111，"
        "验证码：482910，转数快识别码 16892345，订单号 2026122200012345，运单 SF1234567；"
        "陌生电话 +852 9123 4567，香港邮政官方热线 2921 2222，防骗易 18222，"
        "网址 https://hkpost-demo.invalid/pay。"
    )
    res = redact_sensitive_text(sample_text)
    print(res.to_dict())
