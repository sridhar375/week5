"""load_document(path) -> list of {text, source, page_or_section}."""
from pathlib import Path


def load_document(path):
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".pdf":
        return _load_pdf(path)
    if ext == ".docx":
        return _load_docx(path)
    if ext in (".xlsx", ".xlsm"):
        return _load_xlsx(path)
    if ext in (".html", ".htm"):
        return _load_html(path)
    if ext in (".txt", ".md"):
        return [{"text": path.read_text(encoding="utf-8"), "source": path.name, "page_or_section": "full"}]
    raise ValueError(f"Unsupported file type: {ext}")


def _load_pdf(path):
    import pdfplumber
    items = []
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = (page.extract_text() or "").strip()
            if len(text) < 20:  # likely a scanned page: OCR fallback
                text = _ocr_page(path, i)
            if text:
                items.append({"text": text, "source": path.name, "page_or_section": f"page {i}"})
    return items


def _ocr_page(path, page_no):
    try:
        import pytesseract
        from pdf2image import convert_from_path
        img = convert_from_path(str(path), dpi=300, first_page=page_no, last_page=page_no)[0]
        return pytesseract.image_to_string(img).strip()
    except Exception as exc:
        print(f"[ocr] unavailable for {path.name} page {page_no}: {exc}")
        return ""


def _load_docx(path):
    import docx
    doc = docx.Document(path)
    items, section, buf = [], "Introduction", []

    def flush():
        if buf:
            items.append({"text": "\n".join(buf), "source": path.name, "page_or_section": section})

    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            continue
        if p.style.name.startswith("Heading"):
            flush()
            buf = []
            section = text
        else:
            buf.append(text)
    flush()
    return items


def _load_xlsx(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    items = []
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        header = [str(h) for h in rows[0]]
        lines = [
            " | ".join(f"{h}: {v}" for h, v in zip(header, r) if v is not None)
            for r in rows[1:] if any(v is not None for v in r)
        ]
        items.append({"text": "\n".join(lines), "source": path.name, "page_or_section": f"sheet {ws.title}"})
    return items


def _load_html(path):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return [{"text": soup.get_text("\n", strip=True), "source": path.name, "page_or_section": "html"}]
