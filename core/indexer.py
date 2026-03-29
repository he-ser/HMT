# core/indexer.py
import json
import chromadb
from rank_bm25 import BM25Okapi
from typing import List, Optional
from core.chunker import Chunk
from core.embedder import Embedder


class Indexer:
    def __init__(self, chroma_path: str = "./chroma_db", bm25_path: str = "./bm25_index.json"):
        # Chroma 持久化到本地磁盘
        self.client = chromadb.PersistentClient(path=chroma_path)
        self.collection = self.client.get_or_create_collection(
            name="rag_documents",
            # 使用余弦相似度，与 BGE 向量化时 normalize 对应
            metadata={"hnsw:space": "cosine"}
        )
        self.embedder = Embedder()
        self.bm25_path = bm25_path

        # BM25 相关数据，启动时从磁盘加载
        self.bm25: Optional[BM25Okapi] = None
        self.bm25_chunks: List[dict] = []  # 存原始文本块，BM25 重建用
        self._load_bm25()

    # ── 增量更新入口 ──────────────────────────────────────────

    def index_document(self, chunks: List[Chunk]) -> dict:
        """
        增量索引核心方法：
        - 已存在且内容未变的块直接跳过
        - 新增块写入 Chroma 和 BM25
        - 返回本次操作统计
        """
        if not chunks:
            return {"added": 0, "skipped": 0}

        # 取出当前文档所有已存在的 chunk_id
        file_hash = chunks[0].file_hash
        existing_ids = self._get_existing_ids(file_hash)

        to_add = []
        skipped = 0

        for chunk in chunks:
            if chunk.chunk_id in existing_ids:
                # chunk_id 已存在说明内容未变，跳过
                skipped += 1
            else:
                to_add.append(chunk)

        if to_add:
            self._add_chunks(to_add)

        return {"added": len(to_add), "skipped": skipped}

    def delete_document(self, file_hash: str) -> int:
        """
        删除某份文档的全部索引，文档更新时先删再重建
        """
        existing_ids = self._get_existing_ids(file_hash)
        if not existing_ids:
            return 0

        # 从 Chroma 删除
        self.collection.delete(ids=list(existing_ids))

        # 从 BM25 数据中删除对应块
        self.bm25_chunks = [c for c in self.bm25_chunks if c["file_hash"] != file_hash]
        self._rebuild_bm25()
        self._save_bm25()

        return len(existing_ids)

    def update_document(self, chunks: List[Chunk]) -> dict:
        """
        文档更新：先删除旧索引，再重新写入
        文件 hash 变了说明内容有变更，触发此方法
        """
        file_name = chunks[0].file_name
        # 通过文件名找到旧的 file_hash
        old_hash = self._get_hash_by_filename(file_name)
        deleted = 0
        if old_hash and old_hash != chunks[0].file_hash:
            # 内容有变更，删除旧索引
            deleted = self.delete_document(old_hash)

        result = self.index_document(chunks)
        result["deleted"] = deleted
        return result

    # ── 内部方法 ──────────────────────────────────────────────

    def _add_chunks(self, chunks: List[Chunk]):
        """批量写入 Chroma 和 BM25"""
        contents = [c.content for c in chunks]

        # 批量向量化
        embeddings = self.embedder.embed_texts(contents)

        # 写入 Chroma
        self.collection.add(
            ids=[c.chunk_id for c in chunks],
            embeddings=embeddings,
            documents=contents,
            metadatas=[{
                "file_name": c.file_name,
                "file_hash": c.file_hash,
                "page_index": c.page_index,
                "chunk_index": c.chunk_index
            } for c in chunks]
        )

        # 追加到 BM25 数据并重建索引
        for chunk, content in zip(chunks, contents):
            self.bm25_chunks.append({
                "chunk_id": chunk.chunk_id,
                "file_name": chunk.file_name,
                "file_hash": chunk.file_hash,
                "content": content
            })
        self._rebuild_bm25()
        self._save_bm25()

    def _get_existing_ids(self, file_hash: str) -> set:
        """查询 Chroma 中某文档已有的 chunk_id"""
        result = self.collection.get(
            where={"file_hash": file_hash},
            include=[]  # 只取 id，不取向量和文本，速度快
        )
        return set(result["ids"])

    def _get_hash_by_filename(self, file_name: str) -> Optional[str]:
        """通过文件名查找已索引的 file_hash"""
        result = self.collection.get(
            where={"file_name": file_name},
            include=["metadatas"],
            limit=1
        )
        if result["metadatas"]:
            return result["metadatas"][0]["file_hash"]
        return None

    def _rebuild_bm25(self):
        """根据当前 bm25_chunks 重建 BM25 索引"""
        if not self.bm25_chunks:
            self.bm25 = None
            return
        # 简单按空格分词，中文场景可替换为 jieba
        tokenized = [c["content"].lower().split() for c in self.bm25_chunks]
        self.bm25 = BM25Okapi(tokenized)

    def _save_bm25(self):
        """将 BM25 原始数据持久化到磁盘"""
        with open(self.bm25_path, "w", encoding="utf-8") as f:
            json.dump(self.bm25_chunks, f, ensure_ascii=False)

    def _load_bm25(self):
        """启动时从磁盘加载 BM25 数据并重建索引"""
        try:
            with open(self.bm25_path, "r", encoding="utf-8") as f:
                self.bm25_chunks = json.load(f)
            self._rebuild_bm25()
            print(f"BM25 索引加载完成，共 {len(self.bm25_chunks)} 个块")
        except FileNotFoundError:
            # 第一次启动，文件不存在属于正常情况
            self.bm25_chunks = []
            self.bm25 = None