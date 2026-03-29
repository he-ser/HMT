# core/qa.py

import json
import os
import sys
from typing import List

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent.my_llm import LLM
from core.retriever import Retriever

try:
    import redis
    from redis.exceptions import ConnectionError as RedisConnectionError
except ImportError:  # Redis is optional for local development.
    redis = None
    RedisConnectionError = OSError

from core.rewriter import QueryRewriter  # 


SYSTEM_PROMPT = """你是一个私域知识库问答助手。
回答问题时必须遵守以下规则：
1. 只能基于下方提供的参考文档回答，不得使用你自身的知识
2. 如果参考文档中没有相关信息，直接回答"根据现有文档，暂无相关信息"
3. 每条回答末尾必须注明来源文档名称和段落位置

参考文档：
{context}
"""


class LocalChatHistory:
    def __init__(self):
        self.messages = []

    def add_user_message(self, content: str):
        self.messages.append(HumanMessage(content=content))

    def add_ai_message(self, content: str):
        self.messages.append(AIMessage(content=content))


class RedisBackedChatHistory(LocalChatHistory):
    def __init__(self, session_id: str, redis_url: str, ttl: int = 86400):
        super().__init__()
        self._ttl = ttl
        self._key = f"qa:history:{session_id}"
        self._client = redis.Redis.from_url(redis_url, decode_responses=True)
        self._load()

    def _serialize(self):
        payload = []
        for msg in self.messages:
            role = "human" if isinstance(msg, HumanMessage) else "ai"
            payload.append({"role": role, "content": msg.content})
        return json.dumps(payload, ensure_ascii=False)

    def _load(self):
        raw = self._client.get(self._key)
        if not raw:
            return
        for item in json.loads(raw):
            if item["role"] == "human":
                self.messages.append(HumanMessage(content=item["content"]))
            else:
                self.messages.append(AIMessage(content=item["content"]))

    def _save(self):
        self._client.set(self._key, self._serialize(), ex=self._ttl)

    def add_user_message(self, content: str):
        super().add_user_message(content)
        self._save()

    def add_ai_message(self, content: str):
        super().add_ai_message(content)
        self._save()


class QAChain:
    def __init__(self, retriever: Retriever, session_id: str, redis_url: str = "redis://localhost:6379"):
        self.retriever = retriever
        self.llm = LLM
        self.rewriter = QueryRewriter()  # 查询改写器实例
        self.history = self._build_history(session_id, redis_url)

    def _build_history(self, session_id: str, redis_url: str):
        disable_redis = os.getenv("DISABLE_REDIS", "").lower() in {"1", "true", "yes"}
        if disable_redis or redis is None:
            return LocalChatHistory()

        try:
            return RedisBackedChatHistory(session_id=session_id, redis_url=redis_url)
        except (RedisConnectionError, OSError, ValueError, json.JSONDecodeError):
            return LocalChatHistory()

    def chat(self, query: str) -> dict:
        retrieved = self.retriever.retrieve(query)
        context = self._build_context(retrieved)

        # 1. 结合历史改写查询，解决多轮对话中的指代问题
        recent_history = self.history.messages[-6:]

        # 2.改写查询
        rewritten_query = self.rewriter.rewrite(query, recent_history)

        # 3. 用改写后的 query 做检索
        retrieved = self.retriever.retrieve(rewritten_query)

        # 4. 拼装上下文
        context = self._build_context(retrieved)

        # 5. 构建消息列表
        messages = [SystemMessage(content=SYSTEM_PROMPT.format(context=context))]
        messages.extend(recent_history)
        messages.append(HumanMessage(content=query))

        # 6. 调用 LLM
        response = self.llm.invoke(messages)
        answer = response.content

         # 7. 保存本轮对话到历史中，供下一轮使用
        self.history.add_user_message(query)
        self.history.add_ai_message(answer)

        return {
            "answer": answer,
            "sources": self._extract_sources(retrieved),
            "rewritten_query": rewritten_query  # 方便调试时查看改写结果
        }

    def _build_context(self, retrieved: List[dict]) -> str:
        parts = []
        for i, item in enumerate(retrieved):
            file_name = item["metadata"]["file_name"]
            page = item["metadata"].get("page_index", 0) + 1
            parts.append(f"[{i+1}] 来源：{file_name} 第{page}页\n{item['content']}")
        return "\n\n".join(parts)

    def _extract_sources(self, retrieved: List[dict]) -> List[dict]:
        return [
            {
                "file_name": item["metadata"]["file_name"],
                "page": item["metadata"].get("page_index", 0) + 1,
                "score": item.get("rerank_score", 0),
            }
            for item in retrieved
        ]
