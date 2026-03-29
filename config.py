"""
配置文件
存储项目的所有配置参数
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# 项目根目录
BASE_DIR = Path(__file__).parent

# 加载项目根目录的 .env 文件
load_dotenv(dotenv_path=BASE_DIR / ".env", override=True)

# ==================== 数据库配置 ====================
DB_TYPE = os.getenv("DB_TYPE", "postgresql")  # postgresql or sqlite
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", 5432))
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_NAME = os.getenv("DB_NAME", "rag_db")

# 构建数据库连接 URL
if DB_TYPE == "postgresql":
    DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
else:
    DATABASE_URL = f"sqlite:///{BASE_DIR}/rag_db.sqlite"

# ==================== 向量数据库配置（Chroma） ====================
CHROMA_PATH = os.getenv("CHROMA_PATH", str(BASE_DIR / "chroma_db"))
CHROMA_COLLECTION_NAME = "documents"

# ==================== BM25 索引配置 ====================
BM25_INDEX_PATH = os.getenv("BM25_INDEX_PATH", str(BASE_DIR / "bm25_index"))

# ==================== Embedding 模型配置 ====================
EMBEDDING_MODEL_NAME = os.getenv(
    "EMBEDDING_MODEL_NAME",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)
EMBEDDING_DEVICE = os.getenv("EMBEDDING_DEVICE", "cpu")  # cpu or cuda
EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", 32))

# ==================== 文本分块配置 ====================
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 512))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 50))

# ==================== 检索配置 ====================
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", 10))
USE_RERANKER = os.getenv("USE_RERANKER", "True").lower() == "true"
RERANKER_MODEL_NAME = os.getenv("RERANKER_MODEL_NAME", "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1")

# ==================== 文件上传配置 ====================
UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "uploads"))
ALLOWED_EXTENSIONS = {"pdf", "docx", "xlsx", "txt"}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

# ==================== 日志配置 ====================
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", str(BASE_DIR / "logs" / "app.log"))

# ==================== LLM 配置（可选，用于生成回答） ====================
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL_NAME = os.getenv("LLM_MODEL_NAME", "gpt-3.5-turbo")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", 0.7))
