from typing import List, Tuple
from pypdf import PdfReader

def extract_pdf_text(path: str, max_chars: int = 6000) -> str:
    reader = PdfReader(path)
    texts = []
    for i, page in enumerate(reader.pages):
        try:
            t = page.extract_text() or ""
        except Exception:
            t = ""
        texts.append(f"[Page {i+1}]\n{t}")
        if sum(len(x) for x in texts) > max_chars:
            break
    return "\n\n".join(texts)

