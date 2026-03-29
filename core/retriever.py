"""
检索模块
支持混合检索、RRF（倒数排名融合）和重排序
"""


# core/retriever.py

from sentence_transformers import CrossEncoder
from typing import List, Tuple
from core.indexer import Indexer
from core.embedder import Embedder


class Retriever:
    def __init__(self, indexer: Indexer, top_k: int = 10):
        self.indexer = indexer
        self.embedder = Embedder()
        self.top_k = top_k  # 每路召回数量

    def retrieve(self, query: str) -> List[dict]:
        """
        混合检索主入口：向量检索 + BM25 → RRF 融合 → 重排序
        """
        # 向量检索召回
        vector_results = self._vector_search(query)
        # BM25 关键词召回
        bm25_results = self._bm25_search(query)
        # RRF 融合两路结果
        fused = self._rrf_fusion(vector_results, bm25_results)
        # BGE-Reranker 精排，取 Top-5
        reranked = self._rerank(query, fused, top_n=5)
        return reranked

    def _vector_search(self, query: str) -> List[Tuple[str, float]]:
        """向量检索，返回 (chunk_id, score) 列表"""
        query_embedding = self.embedder.embed_query(query)
        results = self.indexer.collection.query(
            query_embeddings=[query_embedding],
            n_results=self.top_k,
            include=["distances", "metadatas", "documents"]
        )
        # 距离转相似度分数，余弦距离越小越相似
        items = []
        for chunk_id, distance, doc, meta in zip(
            results["ids"][0],
            results["distances"][0],
            results["documents"][0],
            results["metadatas"][0]
        ):
            items.append({
                "chunk_id": chunk_id,
                "score": 1 - distance,  # 转为相似度
                "content": doc,
                "metadata": meta
            })
        return items

    def _bm25_search(self, query: str) -> List[Tuple[str, float]]:
        """BM25 关键词检索，返回带分数的块列表"""
        if self.indexer.bm25 is None:
            return []

        # 分词后检索
        tokenized_query = query.lower().split()
        scores = self.indexer.bm25.get_scores(tokenized_query)

        # 取 Top-K
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:self.top_k]

        items = []
        for idx in top_indices:
            if scores[idx] > 0:  # 过滤掉完全不相关的结果
                chunk = self.indexer.bm25_chunks[idx]
                items.append({
                    "chunk_id": chunk["chunk_id"],
                    "score": float(scores[idx]),
                    "content": chunk["content"],
                    "metadata": {
                        "file_name": chunk["file_name"],
                        "file_hash": chunk["file_hash"]
                    }
                })
        return items

    def _rrf_fusion(self, vector_results: List[dict], bm25_results: List[dict], k: int = 60) -> List[dict]:
        """
        RRF（Reciprocal Rank Fusion）融合两路排名
        公式：RRF(d) = Σ 1/(k + rank(d))
        k=60 是经验值，平衡头部和尾部文档的权重
        """
        rrf_scores = {}
        chunk_data = {}

        # 计算向量检索的 RRF 分数
        for rank, item in enumerate(vector_results):
            cid = item["chunk_id"]
            rrf_scores[cid] = rrf_scores.get(cid, 0) + 1 / (k + rank + 1)
            chunk_data[cid] = item

        # 计算 BM25 的 RRF 分数并累加
        for rank, item in enumerate(bm25_results):
            cid = item["chunk_id"]
            rrf_scores[cid] = rrf_scores.get(cid, 0) + 1 / (k + rank + 1)
            if cid not in chunk_data:
                chunk_data[cid] = item

        # 按 RRF 分数降序排列
        sorted_ids = sorted(rrf_scores, key=lambda x: rrf_scores[x], reverse=True)
        return [chunk_data[cid] for cid in sorted_ids]

    def _rerank(self, query: str, candidates: List[dict], top_n: int = 5) -> List[dict]:
        """
        BGE-Reranker 二阶段精排
        对 RRF 融合后的候选集重新打分，取 Top-N
        """

        # CrossEncoder 模式，输入 (query, passage) 对直接输出相关性分数
        reranker = CrossEncoder("BAAI/bge-reranker-base")

        pairs = [(query, item["content"]) for item in candidates]
        scores = reranker.predict(pairs)

        # 按重排分数降序，取 Top-N
        ranked = sorted(zip(scores, candidates), key=lambda x: x[0], reverse=True)
        results = []
        for score, item in ranked[:top_n]:
            item["rerank_score"] = float(score)
            results.append(item)
        return results
    


    