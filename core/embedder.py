"""
Embedding 模型封装模块
负责文本向量化
"""


# core/embedder.py
from typing import List
from sentence_transformers import SentenceTransformer


class Embedder:
    def __init__(self):
        # BGE-small 体积小速度快，适合本地开发
        # 文档以中文为主,使用 BAAI/bge-small-zh-v1.5
        # 如果追求效果换成 BAAI/bge-base-zh-v1.5 或 BAAI/bge-large-zh-v1.5
        # 保存位置：C:\Users\HMT\.cache\huggingface\hub\models--BAAI--bge-small-zh-v1.5\
        self.model = SentenceTransformer("BAAI/bge-small-zh-v1.5")

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        # 批量向量化，normalize 保证余弦相似度计算准确
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()

    def embed_query(self, query: str) -> List[float]:
        # BGE 查询时需要加前缀，能提升检索效果
        query = f"Represent this sentence for searching relevant passages: {query}"
        embedding = self.model.encode(query, normalize_embeddings=True)
        return embedding.tolist()