# from dotenv import load_dotenv
# load_dotenv()


# from core.parser import parse
# from core.chunker import chunk_document
# from core.embedder import Embedder
# from core.indexer import Indexer
# from core.retriever import Retriever


# indexer = Indexer()
# doc = parse("./data/RAG_技术深度详解报告.docx")  # 加载文本并解析成 Document 对象
# chunks = chunk_document(doc)  #分块
# indexer.index_document(chunks)  #索引

# print(f"文件名: {doc.file_name}")
# print(f"哈希值: {doc.file_hash}")
# print(f"共 {len(doc.pages)} 页")
# print(f"\n第一页内容预览:\n{doc.pages[0][:500]}")

# print(f"共切出 {len(chunks)} 个块")
# for c in chunks[:3]:
#     print(f"\nchunk_id: {c.chunk_id}")
#     print(f"内容: {c.content[:]}")

#向量化
# embedder = Embedder()
# embeddings = embedder.embed_texts([c.content for c in chunks[:3]])  # 这里只向量化前3个块做示例
# print(f"生成了 {len(embeddings)} 个向量，每个向量维度: {len(embeddings[0])}")
# print(f"第一个向量预览:\n{embeddings[0][:10]}")


# 第一次索引
# result = indexer.index_document(chunks)
# print(f"第一次索引: {result}")

# # 再跑一次，模拟文档未变更
# result = indexer.index_document(chunks)
# print(f"第二次索引（应全部跳过）: {result}")


# retriever = Retriever(indexer)
# results = retriever.retrieve("rag的优势在哪里?")

# print(f"召回 {len(results)} 条结果")
# for i, r in enumerate(results):
#     print(f"\n[{i+1}] 文件: {r['metadata']['file_name']}")
#     print(f"重排分数: {r['rerank_score']:.4f}")
#     print(f"内容: {r['content'][:150]}")


# from dotenv import load_dotenv
# load_dotenv()

# from core.parser import parse
# from core.chunker import chunk_document
# from core.indexer import Indexer
# from core.retriever import Retriever
# from core.qa import QAChain

# # 建索引
# indexer = Indexer()
# doc = parse("./data/RAG_技术深度详解报告.docx")
# chunks = chunk_document(doc)
# indexer.index_document(chunks)

# # 问答
# retriever = Retriever(indexer)
# qa = QAChain(retriever, session_id="test_session_001")

# # 第一轮
# result = qa.chat("rag是什么?")
# print(f"回答：{result['answer']}")
# print(f"来源：{result['sources']}")

# # 第二轮，测试多轮记忆
# result = qa.chat("他的优点是什么呢?")
# print(f"\n第二轮回答：{result['answer']}")

# main.py
from dotenv import load_dotenv
load_dotenv()

import uvicorn

if __name__ == "__main__":
    uvicorn.run("api.routes:app", host="0.0.0.0", port=8000, reload=True)