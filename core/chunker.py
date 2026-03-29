"""
语义分块模块
对文档进行智能分块，保留语义完整性

chunk_id 用 file_hash + 页码 + 块序号 拼成，
是增量更新的核心——同一份文件内容没变，hash 不变，chunk_id 就不变，Chroma 里已有的块可以直接跳过不重复写入
"""


# core/chunker.py
from typing import List
from dataclasses import dataclass
from core.parser import ParsedDocument


@dataclass
class Chunk:
    chunk_id: str        # 唯一标识，用于增量更新
    file_name: str
    file_hash: str
    content: str
    page_index: int
    chunk_index: int


def chunk_document(doc: ParsedDocument, chunk_size: int = 512, overlap: int = 50) -> List[Chunk]:
    chunks = []
    for page_idx, page_text in enumerate(doc.pages):
        page_chunks = _split_text(page_text, chunk_size, overlap)
        for chunk_idx, content in enumerate(page_chunks):
            chunk_id = f"{doc.file_hash}_{page_idx}_{chunk_idx}"
            chunks.append(Chunk(
                chunk_id=chunk_id,
                file_name=doc.file_name,
                file_hash=doc.file_hash,
                content=content,
                page_index=page_idx,
                chunk_index=chunk_idx
            ))
    return chunks


def _split_text(text: str, chunk_size: int, overlap: int) -> List[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks