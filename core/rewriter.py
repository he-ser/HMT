# core/rewriter.py
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

REWRITE_PROMPT = """你是一个查询改写助手。
根据对话历史和用户当前输入，将用户输入改写为一个语义完整、无指代模糊的独立检索语句。

要求：
1. 如果用户输入已经语义完整，直接返回原句
2. 如果存在"这个"、"那个"、"它"、"上面说的"等指代，结合历史还原具体含义
3. 只返回改写后的语句，不要任何解释

示例：
历史：用户问了agents是什么，助手做了解释
当前输入：那他的优点呢
改写结果：agents的优点是什么
"""


class QueryRewriter:
    def __init__(self):
        # 改写任务用轻量模型，节省成本
        self.llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0)

    def rewrite(self, query: str, history: list) -> str:
        """
        结合历史消息改写当前查询
        history 为空或查询已完整时直接返回原句
        """
        if not history:
            # 无历史直接返回，省一次 LLM 调用
            return query

        # 将历史格式化为文本
        history_text = "\n".join([
            f"{'用户' if m.type == 'human' else '助手'}：{m.content}"
            for m in history[-6:]  # 只取最近 3 轮
        ])

        response = self.llm.invoke([
            SystemMessage(content=REWRITE_PROMPT),
            HumanMessage(content=f"对话历史：\n{history_text}\n\n当前输入：{query}")
        ])

        rewritten = response.content.strip()
        print(f"[Query Rewriter] 原始：{query} → 改写：{rewritten}")
        return rewritten