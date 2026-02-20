from pathlib import Path
from typing import List
import fitz          # PyMuPDF
import docx

def extract_text_by_page(file_path: str) -> List[str]:
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return _pdf_pages(file_path)
    elif suffix in (".docx", ".doc"):
        return _docx_pages(file_path)
    elif suffix == ".txt":
        return [path.read_text(encoding="utf-8")]
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

def _pdf_pages(path: str) -> List[str]:
    doc = fitz.open(path)
    return [page.get_text("text") for page in doc]

def _docx_pages(path: str) -> List[str]:
    doc = docx.Document(path)
    # Treat every 10 paragraphs as a "page" for metadata purposes
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    pages = ["\n".join(paragraphs[i:i+10]) for i in range(0, len(paragraphs), 10)]
    return pages
