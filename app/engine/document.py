"""Document intake: PDF, Word (.docx), images (OCR) and text files, with page-level citations.

The text is reviewed with the same engine, so every quote must be found in the document.
Each page (or Word section) keeps its character range, so a quote can be traced to its page.
"""
from __future__ import annotations

import io
import re
import zipfile
from xml.etree import ElementTree as ET

from . import llm, pipeline, rules
from .models import DocPage, DocumentResponse, Status
from .verify import merge, verify_llm_items

MAX_TEXT = 60_000
CHUNK = 8_000
IMAGE_MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
HEADING = re.compile(r"^(?=(?:\S+\s+){0,4}\S+$)[A-Za-z][A-Za-z &/,'-]{0,40}$")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _pdf(data: bytes) -> list[tuple[str, str]]:
    from pypdf import PdfReader
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            reader.decrypt("")
        return [(f"Page {n}", (p.extract_text() or "").strip()) for n, p in enumerate(reader.pages, 1)]
    except Exception as e:  # pypdf raises many error types for damaged files
        raise ValueError("That PDF could not be read. Is it password-protected or damaged?") from e


def _docx(data: bytes) -> list[tuple[str, str]]:
    try:
        root = ET.fromstring(zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml"))
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as e:
        raise ValueError("That Word file could not be read. Save it as .docx and try again.") from e
    sections: list[tuple[str, list[str]]] = [("Start", [])]
    for p in root.iter(f"{W}p"):
        text = "".join(t.text or "" for t in p.iter(f"{W}t")).strip()
        if not text:
            continue
        style = p.find(f"{W}pPr/{W}pStyle")
        if style is not None and re.match(r"(?i)heading|title", style.get(f"{W}val", "")):
            sections.append((text[:60], [text]))
        else:
            sections[-1][1].append(text)
    return [(name, "\n".join(lines)) for name, lines in sections if lines]


def extract_pages(filename: str, data: bytes) -> tuple[str, list[tuple[str, str]], bool]:
    name = filename.lower()
    ext = name[name.rfind("."):] if "." in name else ""
    if ext == ".pdf" or data[:5] == b"%PDF-":
        pages = _pdf(data)
        if not any(t for _, t in pages):
            raise ValueError("This PDF has no text layer (it is a scan). Upload the pages as images instead.")
        return "pdf", pages, False
    if ext == ".docx":
        return "docx", _docx(data), False
    if ext in IMAGE_MIME:
        if not llm.ocr_available():
            raise ValueError("Reading images needs an AI provider with a vision model. Paste the text instead.")
        try:
            text = llm.ocr(data, IMAGE_MIME[ext])
        except llm.LLMError as e:
            raise ValueError(f"Could not read the image ({e}). Try again or paste the text.") from e
        if not text.strip():
            raise ValueError("No text found in that image.")
        return "image", [("Image", text)], True
    if ext in (".txt", ".md", ".eml", "") :
        return "text", [("Text", data.decode("utf-8", errors="replace"))], False
    raise ValueError("Unsupported file. Use PDF, Word (.docx), PNG, JPG, WebP or .txt.")


def review_document(filename: str, data: bytes, use_llm: bool = False) -> DocumentResponse:
    kind, raw_pages, ocr = extract_pages(filename, data)
    parts, pages, pos, warnings = [], [], 0, []
    for n, (label, text) in enumerate(raw_pages, 1):
        text = re.sub(r"[ \t]+\n", "\n", text).strip()
        if not text:
            continue
        if pos + len(text) > MAX_TEXT:
            warnings.append(f"Only the first {MAX_TEXT:,} characters were reviewed (up to {label}).")
            text = text[: max(0, MAX_TEXT - pos)]
            if not text:
                break
        parts.append(text)
        pages.append(DocPage(n=n, label=label, start=pos, end=pos + len(text)))
        pos += len(text) + 2
        if pos >= MAX_TEXT:
            break
    full = "\n\n".join(parts)
    if not full.strip():
        raise ValueError("No text found in that file.")

    items, vague, w = rules.extract(full)
    warnings += w
    # A heading such as "Timeline and budget" names a topic; it is not the client saying anything about it.
    headings = {ln.strip().lower() for ln in full.splitlines() if HEADING.match(ln.strip())}
    items = [i for i in items if not (i.status != Status.confirmed and not i.excluded and i.evidence
                                      and i.evidence.quote.strip().lower() in headings)]
    mode = "rules"
    if use_llm:
        client = llm.from_env()
        if client is None:
            warnings.append("AI assist requested but no LLM is configured; showing rules-only result")
        else:
            added = failed = 0
            for chunk in _chunks(pages, full):  # long documents go to the model a few pages at a time
                try:
                    raw = llm.extract(chunk, client)
                except llm.LLMError:
                    failed += 1
                    continue
                verified, vw = verify_llm_items(full, raw)
                warnings += vw
                items, n = merge(items, verified)
                added += n
            mode = "rules+llm" if not failed else "rules (AI fallback)"
            if failed:
                warnings.append(f"AI assist failed on {failed} part(s) of the document; rules were used there")
            if added:
                warnings.append(f"AI assist added {added} verified item(s)")
    if ocr:
        warnings.append("Text was read from the image by AI. Check quotes against the image before relying on them.")
    review = pipeline._finish(full, items, vague, warnings, mode)
    return DocumentResponse(review=review, kind=kind, filename=filename[:200], pages=pages, ocr=ocr)


def _chunks(pages: list[DocPage], full: str):
    buf_start = None
    for p in pages:
        if buf_start is None:
            buf_start = p.start
        if p.end - buf_start >= CHUNK:
            yield full[buf_start:p.end]
            buf_start = None
    if buf_start is not None:
        yield full[buf_start:]
