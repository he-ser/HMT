# 私域知识库问答系统

基于 RAG 架构构建的私域知识库问答系统，支持 PDF / Word / Excel 多格式文档接入，通过混合检索、Query 改写与自适应检索策略提升召回质量，结合短期会话记忆实现多轮连贯问答。

---

## 技术栈

| 模块 | 技术 |
|------|------|
| 检索框架 | LangChain |
| 向量数据库 | ChromaDB |
| 关键词检索 | rank-bm25 |
| Embedding 模型 | BGE-small（sentence-transformers） |
| 重排序模型 | BGE-Reranker-base |
| 会话记忆 | Redis + RedisChatMessageHistory |
| 生成模型 | deepseek |
| API 框架 | FastAPI |
| 前端界面 | streamlit |

---

## 项目结构

```
rag-project/
├── core/
│   ├── parser.py        # 文档解析（PDF / Word / Excel）
│   ├── chunker.py       # 语义分块
│   ├── embedder.py      # Embedding 模型封装
│   ├── indexer.py       # 增量索引（Chroma + BM25）
│   ├── retriever.py     # 混合检索 + RRF 融合 + 重排序
│   ├── rewriter.py      # Query 改写
│   └── qa.py            # 问答链（记忆 + 检索 + 生成）
├── api/
│   └── routes.py        # FastAPI 接口
├── uploaded_docs/       # 上传文档存储目录
├── chroma_db/           # Chroma 向量库持久化目录
├── bm25_index.json      # BM25 索引持久化文件
├── main.py              # 启动入口
├── start.bat            # Windows 一键启动脚本
|—— app.py
├── .env                 # 环境变量（不提交 Git）
├── .env.example         # 环境变量示例
└── requirements.txt     # 依赖列表
```

---

## 快速开始

### 1. 环境准备

```bash
# 克隆项目
git clone https://github.com/your-username/rag-project.git
cd rag-project

# 创建虚拟环境
conda create -n rag python=3.11
conda activate rag

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `.env.example` 为 `.env`，填入配置：

```bash
cp .env.example .env
```

`.env` 内容：

```
OPENAI_API_KEY=你的 api Key
REDIS_URL=redis://localhost:6379
```

### 3. 启动 Redis

```bash
docker run -d -p 6379:6379 redis
```

### 4. 启动服务

```bash
# 终端 1：后端
python main.py

# 终端 2：前端
streamlit run app.py
```

打开 [http://localhost:8000/docs](http://localhost:8000/docs) 进入交互式 API 文档。

> Windows 用户也可以直接双击 `start.bat` 一键启动。

---

## API 接口

### 上传文档

```
POST /documents/upload
```

支持 `.pdf` / `.docx` / `.xlsx` 格式，自动触发增量索引。

```json
// 返回示例
{
  "file_name": "产品手册.pdf",
  "added": 12,
  "skipped": 0,
  "deleted": 0
}
```

### 删除文档

```
DELETE /documents/delete
```

```json
// 请求体
{ "file_name": "产品手册.pdf" }
```

### 查看已索引文档

```
GET /documents/list
```

### 多轮问答

```
POST /chat
```

```json
// 请求体
{
  "session_id": "user_001",
  "query": "退款政策是什么"
}

// 返回示例
{
  "session_id": "user_001",
  "answer": "根据文档第3页，退款需在购买后30天内申请...\n\n来源：产品手册.pdf 第3页",
  "sources": [
    { "file_name": "产品手册.pdf", "page": 3, "score": 0.92 }
  ],
  "rewritten_query": "退款申请的条件和流程是什么"
}
```

### 健康检查

```
GET /health
```

---

## 核心设计

### 增量索引

以文件 MD5 哈希为唯一标识，索引前与 Chroma 已有记录对比，内容未变的块直接跳过，仅对新增块执行向量化与写入；文档更新时先删除旧索引再重建，避免全量重建开销。

### 混合检索

ChromaDB 向量检索与 BM25 关键词检索双路各召回 Top-10，经 RRF 算法融合排名后，由 BGE-Reranker 二阶段精排至 Top-5 送入 LLM，相比纯向量检索召回命中率提升约 15%。

### Query 改写

检索前引入 Query Rewriter 节点，结合最近 3 轮历史上下文，将口语化、指代模糊的输入改写为语义完整的检索语句，提升多轮对话场景下的召回覆盖率。

### 防幻觉

Prompt 模板强制模型仅基于检索上下文作答，无相关信息时明确告知用户，每条回答携带来源文档名称与页码定位。

---

## 依赖安装

```bash
pip install -r requirements.txt
```

`requirements.txt` 内容：

```
fastapi
uvicorn
python-multipart
langchain
langchain-openai
langchain-community
chromadb
rank-bm25
sentence-transformers
pdfplumber
python-docx
pandas
openpyxl
redis
python-dotenv
```

---

## 注意事项

- BGE Embedding 和 Reranker 模型首次运行时自动下载，需要等待几分钟
- `chroma_db/` 和 `bm25_index.json` 为本地索引文件，不需要提交 Git
- 同一 `session_id` 的对话历史存储在 Redis 中，TTL 24 小时后自动过期
- `.env` 文件包含 API Key，务必加入 `.gitignore`
