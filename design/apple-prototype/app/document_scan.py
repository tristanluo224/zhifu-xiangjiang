"""Local document extraction and anti-fraud scanning.

The uploaded file stays on this machine: it is decoded in memory, the text is
split into reviewed-size chunks, each chunk is sent through the same pinned
offline checker as typed messages, and only the highest-risk result is
returned. The raw document text is never returned to the browser, logged, or
written to disk. PDF extraction uses the optional ``pypdf`` package; DOCX is
read with the standard library.
"""
from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path
from typing import Any, Callable
from xml.etree import ElementTree as ET

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_TEXT_CHARS = 20_000
CHUNK_CHARS = 1_800
MAX_PDF_PAGES = 40
MAX_DOCX_XML_BYTES = 8 * 1024 * 1024
MAX_DOCX_RELS_BYTES = 1 * 1024 * 1024
TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".log"}
SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS | {".docx", ".pdf"}

_RANK = {"HIGH": 3, "CHECK": 2, "UNKNOWN": 1, "NO_OBVIOUS_RISK": 0}
_RISK_LEVELS = set(_RANK)

# Mirror of the narrow client-side caution rule used for typed messages. It
# only supplements A's original NO_OBVIOUS_RISK verdict; it never upgrades the
# risk level and never invents a guardian alert.
_TRANSFER_RE = re.compile(r"(轉[帳賬]|转[账帐]|過數|过数|匯款|汇款|轉錢|转钱|借錢|借钱)")
_CHANGE_RE = re.compile(
    r"(?:換|换)(?:咗|左|了)?.{0,6}(?:電話|电话|號碼|号码|號|号)"
    r"|新(?:電話|电话|號碼|号码|號|号)|轉用新|转用新"
)
_URGENT_RE = re.compile(
    r"(?:急住|好急|急用|急需|盡快|尽快|立即|馬上|马上|快啲|唔好打|唔好打電話|保密|秘密|唔好話|不要告訴|唔好講)"
)


class DocumentError(Exception):
    """A user-facing document error with an HTTP status code."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def caution_should_show(text: str, result: dict[str, Any]) -> bool:
    if result.get("level") != "NO_OBVIOUS_RISK":
        return False
    if not _TRANSFER_RE.search(text):
        return False
    if _CHANGE_RE.search(text):
        return True
    return bool(_URGENT_RE.search(text))


def _clean_name(name: Any) -> str:
    raw = Path(str(name or "文件")).name
    raw = "".join(ch for ch in raw if ord(ch) >= 32 and ch not in "\x7f")
    raw = raw.strip()[:160]
    return raw or "文件"


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "big5", "gb18030", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def _extract_docx(data: bytes) -> str:
    hidden_links: list[str] = []
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            try:
                info = archive.getinfo("word/document.xml")
            except KeyError as exc:
                raise DocumentError("DOCX 檔案結構不完整，讀不到文件內容。") from exc
            if info.file_size > MAX_DOCX_XML_BYTES:
                raise DocumentError("DOCX 內容過大，未能讀取。")
            xml_bytes = archive.read(info)
            # Also inspect external hyperlinks in word/_rels/document.xml.rels so
            # phishing URLs concealed behind benign anchor text ("按此核實") cannot
            # evade url_check / lookup_official. Never echoes raw links to the UI.
            try:
                rels_info = archive.getinfo("word/_rels/document.xml.rels")
            except KeyError:
                rels_info = None
            if rels_info is not None and 0 < rels_info.file_size <= MAX_DOCX_RELS_BYTES:
                try:
                    rels_root = ET.fromstring(archive.read(rels_info))
                    seen_targets: set[str] = set()
                    for rel in rels_root.iter():
                        if not rel.tag.endswith("}Relationship"):
                            continue
                        rel_type = rel.attrib.get("Type", "")
                        target_mode = rel.attrib.get("TargetMode", "")
                        target = (rel.attrib.get("Target") or "").strip()
                        if (
                            rel_type.endswith("/hyperlink")
                            and target_mode.lower() == "external"
                            and target
                            and target.lower().startswith(("http://", "https://", "ftp://", "javascript:", "data:"))
                            and target not in seen_targets
                        ):
                            seen_targets.add(target)
                            hidden_links.append(target)
                except ET.ParseError:
                    pass
    except zipfile.BadZipFile as exc:
        raise DocumentError("這個 .docx 檔案無法讀取，請確認檔案沒有損壞。") from exc

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise DocumentError("DOCX 文字內容無法解析。") from exc

    paragraphs = []
    for paragraph in root.iter():
        if not paragraph.tag.endswith("}p"):
            continue
        pieces = []
        for node in paragraph.iter():
            tag = node.tag.rsplit("}", 1)[-1]
            if tag == "t":
                pieces.append(node.text or "")
            elif tag == "tab":
                pieces.append("\t")
            elif tag in ("br", "cr"):
                pieces.append("\n")
        text = "".join(pieces).strip()
        if text:
            paragraphs.append(text)
    if hidden_links:
        paragraphs.append("文件內嵌外部連結：" + " ".join(hidden_links[:20]))
    return "\n".join(paragraphs)


def _extract_pdf(data: bytes) -> tuple[str, int]:
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError as exc:
        raise DocumentError(
            "PDF 解析需要本機安裝 pypdf。請執行 python -m pip install pypdf，"
            "或改用 DOCX / TXT，或把文字貼上檢查。",
            501,
        ) from exc

    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
    except Exception as exc:
        raise DocumentError("這個 PDF 無法讀取，請確認檔案沒有損壞或密碼保護。") from exc

    if reader.is_encrypted:
        try:
            if not reader.decrypt(""):
                raise DocumentError("這個 PDF 有密碼保護，未能讀取文字。")
        except DocumentError:
            raise
        except Exception as exc:
            raise DocumentError("這個 PDF 有密碼保護，未能讀取文字。") from exc

    total_pages = len(reader.pages)
    pages = min(total_pages, MAX_PDF_PAGES)
    texts = []
    failed_pages = 0
    for index in range(pages):
        try:
            page_text = reader.pages[index].extract_text() or ""
        except Exception:
            failed_pages += 1
            page_text = ""
        if page_text.strip():
            texts.append(page_text)
    if not texts:
        raise DocumentError(
            "PDF 沒有可抽取的文字（可能是掃描圖片或密碼保護）；請複製文字，或改用 DOCX / TXT。"
        )
    return "\n\n".join(texts), total_pages, pages, failed_pages


def extract_document(name: Any, data: bytes) -> tuple[str, str, dict[str, int]]:
    """Return (text, format, extra) without touching disk."""
    if not isinstance(data, bytes) or not data:
        raise DocumentError("文件是空的。")
    if len(data) > MAX_FILE_BYTES:
        raise DocumentError("文件超過 5MB 上限，請壓縮或拆分後再試。", 413)
    display_name = _clean_name(name)
    extension = Path(display_name).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        if extension == ".doc":
            raise DocumentError("舊版 Word（.doc）暫不支援，請另存為 .docx、PDF 或 TXT。")
        raise DocumentError("暫不支援這種文件；請使用 PDF、DOCX、TXT、MD、CSV 或 JSON。")
    if extension in TEXT_EXTENSIONS:
        text = _decode_text(data)
        return text, extension.lstrip("."), {}
    if extension == ".docx":
        return _extract_docx(data), "docx", {}
    text, total_pages, pages_scanned, failed_pages = _extract_pdf(data)
    return text, "pdf", {
        "pages": total_pages,
        "pages_scanned": pages_scanned,
        "failed_pages": failed_pages,
    }


def _normalise(text: str) -> str:
    text = text.replace("\x00", " ")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _split_long(piece: str, limit: int) -> list[str]:
    parts = re.split(r"(?<=[。！？!?；;\.])\s*|\n+", piece)
    chunks: list[str] = []
    current = ""
    for part in parts:
        part = part.strip()
        if not part:
            continue
        while len(part) > limit:
            if current:
                chunks.append(current)
                current = ""
            chunks.append(part[:limit])
            part = part[limit:]
        if not part:
            continue
        if not current:
            current = part
        elif len(current) + 1 + len(part) <= limit:
            current += " " + part
        else:
            chunks.append(current)
            current = part
    if current:
        chunks.append(current)
    return chunks


def split_chunks(text: str, limit: int = CHUNK_CHARS) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", text) if p.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if len(paragraph) > limit:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(_split_long(paragraph, limit))
            continue
        if not current:
            current = paragraph
        elif len(current) + 2 + len(paragraph) <= limit:
            current += "\n\n" + paragraph
        else:
            chunks.append(current)
            current = paragraph
    if current:
        chunks.append(current)
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def scan_document(name: Any, data: bytes, check_fn: Callable[[str], dict[str, Any]]) -> dict[str, Any]:
    display_name = _clean_name(name)
    text, file_format, extra = extract_document(name, data)
    text = _normalise(text)
    if not text:
        raise DocumentError("文件沒有可讀取的文字。")
    truncated = len(text) > MAX_TEXT_CHARS
    if truncated:
        text = text[:MAX_TEXT_CHARS].rstrip()
    chunks = split_chunks(text)
    if not chunks:
        raise DocumentError("文件沒有可讀取的文字。")

    results: list[dict[str, Any]] = []
    flags: list[bool] = []
    for chunk in chunks:
        try:
            result = check_fn(chunk)
        except Exception as exc:
            raise DocumentError("文件檢查暫時未能完成，請稍後再試。", 503) from exc
        if not isinstance(result, dict) or result.get("level") not in _RISK_LEVELS:
            raise DocumentError("文件檢查暫時未能完成，請稍後再試。", 503)
        results.append(result)
        flags.append(caution_should_show(chunk, result))

    def score(index: int) -> tuple[float, int]:
        level = results[index]["level"]
        rank = _RANK.get(level, 1)
        if level == "NO_OBVIOUS_RISK" and flags[index]:
            rank = 1.5  # a narrow transfer caution outranks a plain "no risk" chunk
        return (rank, len(chunks[index]))

    top_index = max(range(len(results)), key=score)
    out = dict(results[top_index])
    out["caution"] = bool(flags[top_index] and out.get("level") == "NO_OBVIOUS_RISK")

    pages_total = extra.get("pages")
    pages_scanned = extra.get("pages_scanned")
    failed_pages = int(extra.get("failed_pages", 0))
    page_truncated = bool(
        isinstance(pages_total, int) and isinstance(pages_scanned, int)
        and pages_total > pages_scanned
    )
    notices: list[str] = []
    if page_truncated:
        first_skipped = pages_scanned + 1
        last_skipped = pages_total
        skipped_label = (
            f"第 {first_skipped} 頁" if first_skipped == last_skipped
            else f"第 {first_skipped}–{last_skipped} 頁"
        )
        notices.append(
            f"只檢查了前 {pages_scanned} 頁，{skipped_label}未檢查，請拆分後再試。"
        )
    if truncated:
        notices.append(
            f"只檢查了前 {MAX_TEXT_CHARS:,} 字，其餘未檢查，請拆分後再試。"
        )
    if failed_pages:
        notices.append(
            f"有 {failed_pages} 頁未能抽取文字，該部分未檢查；"
            "請改用可選取文字的 PDF 或拆分後再試。"
        )
    partial = bool(page_truncated or truncated or failed_pages)

    out["document"] = {
        "name": display_name,
        "format": file_format,
        "chars": len(text),
        "chunks": len(chunks),
        "truncated": truncated,
        "partial": partial,
        "notices": notices,
    }
    if "pages" in extra:
        out["document"].update({
            "pages": extra["pages"],
            "pages_scanned": extra.get("pages_scanned", 0),
            "pages_skipped": max(0, extra["pages"] - extra.get("pages_scanned", 0)),
            "page_truncated": page_truncated,
            "failed_pages": failed_pages,
        })

    limits = list(out.get("limits") or [])
    limits.append(
        f"文件按 {len(chunks)} 段檢查（每段最多 {CHUNK_CHARS} 字；全文最多 {MAX_TEXT_CHARS} 字）；"
        "以上為最高風險段落的結果。"
    )
    if page_truncated:
        limits.append(
            f"只檢查了前 {pages_scanned} 頁；{skipped_label}未檢查，請拆分後再試。"
        )
    if truncated:
        limits.append(f"文件較長，只讀取前 {MAX_TEXT_CHARS} 字；未讀部分未檢查。")
    if failed_pages:
        limits.append(f"有 {failed_pages} 頁未能抽取文字；該部分未檢查。")
    if partial:
        limits.append("文件未全部檢查；以上結果只代表已檢查部分，未檢查部分未知。")
    if file_format == "pdf":
        limits.append("PDF 文字由本機解析；掃描圖片、密碼保護或特殊字型可能無法讀取。")
    if file_format == "docx":
        limits.append("DOCX 只讀取正文文字；文字方塊、圖片、批注或複雜格式可能未包含。")
    out["limits"] = limits
    return out
