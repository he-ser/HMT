"""文档解析"""

# core/parser.py
from pathlib import Path
from typing import List
from dataclasses import dataclass

import pdfplumber
from docx import Document
import pandas as pd


@dataclass
class ParsedDocument:
    file_name: str
    file_hash: str      # 用于增量更新的关键字段
    pages: List[str]    # 每页/每sheet的原始文本


def parse(file_path: str) -> ParsedDocument:
    path = Path(file_path)
    suffix = path.suffix.lower()
    file_hash = _hash_file(path)

    if suffix == ".pdf":
        pages = _parse_pdf(path)
    elif suffix == ".docx":
        pages = _parse_docx(path)
    elif suffix == ".xlsx":
        pages = _parse_excel(path)
    else:
        raise ValueError(f"不支持的文件类型: {suffix}")

    return ParsedDocument(
        file_name=path.name,
        file_hash=file_hash,
        pages=pages
    )


def _hash_file(path: Path) -> str:
    import hashlib
    return hashlib.md5(path.read_bytes()).hexdigest()


def _parse_pdf(path: Path) -> List[str]:
    pages = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text and text.strip():
                pages.append(text.strip())
    return pages


def _parse_docx(path: Path) -> List[str]:
    doc = Document(path)
    text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    return [text]


def _parse_excel(path: Path) -> List[str]:
    pages = []
    xls = pd.read_excel(path, sheet_name=None)
    for sheet_name, df in xls.items():
        text = f"[{sheet_name}]\n{df.to_string(index=False)}"
        pages.append(text)
    return pages