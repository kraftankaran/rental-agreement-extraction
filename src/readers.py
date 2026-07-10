"""
readers.py
----------
Single responsibility: turn a file on disk into a `Document`.

No extraction logic lives here. No cleaning/normalization logic lives here.
Just: open the file, get text out of it, hand back a Document.

Supports:
  - .docx  -> parsed natively with python-docx (paragraphs + tables)
  - .png/.jpg/.jpeg -> OCR'd with pytesseract

Adding a new input format (e.g. PDF) later means adding one function here
and one line in `read_document()` - nothing else in the pipeline changes.
"""
import os
from docx import Document as DocxDocument
from PIL import Image
import pytesseract

from .document import Document

_KNOWN_EXTS = {".docx", ".pdf", ".png", ".jpg", ".jpeg"}


def _clean_file_name(path: str) -> str:
    """Strip ALL trailing known extensions, not just the last one.
    Handles source files like '...-Kns-Home.pdf.docx' (a PDF that was
    converted to .docx) so the resulting file_name matches the ground-truth
    CSV's 'File Name' column exactly."""
    name = os.path.basename(path)
    while True:
        base, ext = os.path.splitext(name)
        if ext.lower() in _KNOWN_EXTS:
            name = base
        else:
            break
    return name


def _read_docx(path: str) -> Document:
    d = DocxDocument(path)

    paragraphs = [p.text for p in d.paragraphs if p.text.strip()]
    tables = []
    for t in d.tables:
        for row in t.rows:
            cells = [c.text.strip() for c in row.cells]
            if any(cells):
                tables.append(" | ".join(cells))

    text = "\n".join(paragraphs)
    file_name = _clean_file_name(path)

    return Document(
        file_name=file_name,
        source_path=path,
        file_type="docx",
        text=text,
        tables=tables,
        ocr_confidence=1.0,
    )


def _read_image(path: str) -> Document:
    img = Image.open(path)

    # Basic upscale + grayscale improves tesseract accuracy on scanned
    # agreements without doing anything template/rule-specific.
    if img.width < 1500:
        scale = 1500 / img.width
        img = img.resize((int(img.width * scale), int(img.height * scale)))
    gray = img.convert("L")

    text = pytesseract.image_to_string(gray)

    try:
        data = pytesseract.image_to_data(gray, output_type=pytesseract.Output.DICT)
        confs = [int(c) for c in data["conf"] if c not in ("-1", -1)]
        mean_conf = (sum(confs) / len(confs) / 100.0) if confs else 0.5
    except Exception:
        mean_conf = 0.5

    file_name = _clean_file_name(path)

    return Document(
        file_name=file_name,
        source_path=path,
        file_type="image",
        text=text,
        tables=[],
        ocr_confidence=round(mean_conf, 3),
    )


READERS = {
    ".docx": _read_docx,
    ".png": _read_image,
    ".jpg": _read_image,
    ".jpeg": _read_image,
}


def read_document(path: str) -> Document:
    ext = os.path.splitext(path)[1].lower()
    if ext not in READERS:
        raise ValueError(f"Unsupported file type: {ext} ({path})")
    return READERS[ext](path)


def read_folder(folder: str) -> list:
    """Read every supported file in a folder, returning a list of Documents."""
    docs = []
    for fname in sorted(os.listdir(folder)):
        ext = os.path.splitext(fname)[1].lower()
        if ext in READERS:
            docs.append(read_document(os.path.join(folder, fname)))
    return docs
