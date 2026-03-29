# api/routes.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
import shutil
import os
from core.parser import parse
from core.chunker import chunk_document
from core.indexer import Indexer
from core.retriever import Retriever
from core.qa import QAChain

app = FastAPI(title="RAG Knowledge Base API")

# 全局初始化，避免每次请求重新加载模型
indexer = Indexer()
retriever = Retriever(indexer)

UPLOAD_DIR = "./uploaded_docs"
os.makedirs(UPLOAD_DIR, exist_ok=True)


class ChatRequest(BaseModel):
    session_id: str
    query: str


class DeleteRequest(BaseModel):
    file_name: str


# ── 文档管理 ──────────────────────────────────────────────────

@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    """上传并索引文档，支持增量更新"""
    suffix = os.path.splitext(file.filename)[1].lower()
    if suffix not in [".pdf", ".docx", ".xlsx"]:
        raise HTTPException(status_code=400, detail="仅支持 PDF / Word / Excel 格式")

    # 保存文件到本地
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # 解析 → 分块 → 增量索引
    doc = parse(file_path)
    chunks = chunk_document(doc)
    result = indexer.update_document(chunks)

    return {
        "file_name": file.filename,
        "added": result["added"],
        "skipped": result["skipped"],
        "deleted": result.get("deleted", 0)
    }


@app.delete("/documents/delete")
async def delete_document(req: DeleteRequest):
    """删除指定文档的全部索引"""
    file_path = os.path.join(UPLOAD_DIR, req.file_name)

    # 通过文件名查找 hash 再删除索引
    file_hash = indexer._get_hash_by_filename(req.file_name)
    if not file_hash:
        raise HTTPException(status_code=404, detail="文档不存在")

    deleted = indexer.delete_document(file_hash)

    # 删除本地文件
    if os.path.exists(file_path):
        os.remove(file_path)

    return {"file_name": req.file_name, "deleted_chunks": deleted}


@app.get("/documents/list")
async def list_documents():
    """列出所有已索引的文档"""
    result = indexer.collection.get(include=["metadatas"])
    # 按文件名去重
    seen = {}
    for meta in result["metadatas"]:
        name = meta["file_name"]
        if name not in seen:
            seen[name] = meta["file_hash"]
    return {"documents": [{"file_name": k, "file_hash": v} for k, v in seen.items()]}


# ── 问答 ──────────────────────────────────────────────────────

@app.post("/chat")
async def chat(req: ChatRequest):
    """多轮问答接口"""
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="query 不能为空")

    qa = QAChain(retriever, session_id=req.session_id)
    result = qa.chat(req.query)

    return {
        "session_id": req.session_id,
        "answer": result["answer"],
        "sources": result["sources"]
    }


@app.get("/health")
async def health():
    return {"status": "ok"}