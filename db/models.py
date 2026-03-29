"""
数据库模型模块
定义 PostgreSQL 数据库表结构，存储原始分块文本
"""

from sqlalchemy import Column, String, Integer, DateTime, Text, create_engine
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class ChunkModel(Base):
    """文本分块模型"""
    
    __tablename__ = "chunks"

    id = Column(String(255), primary_key=True, comment="分块ID")
    document_id = Column(String(255), nullable=False, comment="文档ID")
    document_name = Column(String(255), nullable=False, comment="文档名称")
    content = Column(Text, nullable=False, comment="分块文本内容")
    chunk_index = Column(Integer, nullable=False, comment="分块在文档中的索引")
    metadata = Column(Text, nullable=True, comment="元数据（JSON格式）")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")


class DocumentModel(Base):
    """文档模型"""
    
    __tablename__ = "documents"

    id = Column(String(255), primary_key=True, comment="文档ID")
    name = Column(String(255), nullable=False, comment="文档名称")
    file_path = Column(String(500), nullable=True, comment="源文件路径")
    file_type = Column(String(50), nullable=False, comment="文件类型（PDF/Word/Excel等）")
    total_chunks = Column(Integer, default=0, comment="总分块数")
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")


def init_db(database_url: str):
    """初始化数据库"""
    engine = create_engine(database_url)
    Base.metadata.create_all(engine)
    return engine
