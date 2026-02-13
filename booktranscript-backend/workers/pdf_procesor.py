from __future__ import annotations
from typing import List, Dict
from dataclasses import dataclass
from .cleaner import TextCleaner
from .identify import DocumentStructureIdentifier

@dataclass
class PDFPage:
    page_number: int
    text: str

class PDFProcessor:
    def extract_pages(self, path: str) -> List[PDFPage]:
        # próba: PyPDF2
        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(path)
            out: List[PDFPage] = []
            for i, pg in enumerate(reader.pages, start=1):
                txt = (pg.extract_text() or "").strip()
                out.append(PDFPage(i, txt))
            return out
        except Exception:
            pass

        # fallback: pdfminer.six
        try:
            from pdfminer.high_level import extract_text
            txt = extract_text(path) or ""
            pages = txt.split("\f")
            return [PDFPage(i + 1, p) for i, p in enumerate(pages)]
        except Exception:
            return []

    def from_bytes(self, data: bytes) -> List[PDFPage]:
        try:
            from PyPDF2 import PdfReader
            import io
            reader = PdfReader(io.BytesIO(data))
            out: List[PDFPage] = []
            for i, pg in enumerate(reader.pages, start=1):
                txt = (pg.extract_text() or "").strip()
                out.append(PDFPage(i, txt))
            return out
        except Exception:
            pass

        try:
            from pdfminer.high_level import extract_text
            import io
            txt = extract_text(io.BytesIO(data)) or ""
            pages = txt.split("\f")
            return [PDFPage(i + 1, p) for i, p in enumerate(pages)]
        except Exception:
            return []

    def to_chunks(self, pages: List[PDFPage], doc_id: str) -> List[Dict]:
        identifier = DocumentStructureIdentifier()
        cleaner = TextCleaner()
        chunks: List[Dict] = []

        for pg in pages:
            raw = (pg.text or "").strip()
            if not raw:
                continue

            # klasyfikacja raw
            ctype_raw, _ = identifier.classify_chunk(raw)

            # prosta polityka: semi → proza
            if ctype_raw == "code":
                cleaned = cleaner.compact_code_text(raw)
            else:
                cleaned = cleaner.compact_pdf_text(raw)

            # re-klasyfikacja po czyszczeniu
            ctype, score = identifier.classify_chunk(cleaned)

            chunks.append({
                "doc_id": doc_id,
                "page_number": pg.page_number,
                "text": cleaned,
                "content_type": ctype,
                "code_score": round(float(score), 3),
            })
        return chunks

