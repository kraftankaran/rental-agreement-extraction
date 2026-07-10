"""
Unified Document data model.

Every reader (docx, image/OCR) produces one of these, so every downstream
stage (extraction, normalization, validation) only ever has to deal with
ONE shape of object instead of raw strings scattered across the codebase.
"""
from dataclasses import dataclass, field
from typing import List


@dataclass
class Document:
    file_name: str          # e.g. "24158401-Rental-Agreement"
    source_path: str        # full path on disk
    file_type: str          # "docx" | "image"
    text: str                # cleaned, plain-text representation of the document
    tables: List[str] = field(default_factory=list)   # any table rows found (docx only)
    ocr_confidence: float = 1.0   # 1.0 for native docx text, tesseract mean confidence for images

    def preview(self, n: int = 300) -> str:
        return self.text[:n].replace("\n", " ") + ("..." if len(self.text) > n else "")
