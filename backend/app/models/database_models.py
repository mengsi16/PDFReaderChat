"""
数据库模型定义
基于SQLModel，兼容SQLAlchemy
"""

from sqlmodel import SQLModel, Field, Relationship, Column, JSON, Text, UniqueConstraint
from datetime import datetime
from typing import Optional, List, Dict, Any
import uuid


class Provider(SQLModel, table=True):
    """模型提供商表"""
    __tablename__ = "providers"
    
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(index=True)
    type: str = Field(index=True)  # openai|ollama|zhipu...
    endpoint: str
    api_key: str = Field(default="")
    is_default: bool = Field(default=False)
    status: str = Field(default="inactive")  # inactive|active|error
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # 关系
    models: List["Model"] = Relationship(back_populates="provider")


class Model(SQLModel, table=True):
    """模型表"""
    __tablename__ = "models"
    
    model_config = {"protected_namespaces": ()}
    
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(index=True)
    model_id: str = Field(index=True)  # 实际的模型ID
    provider_id: str = Field(foreign_key="providers.id", index=True)
    context_length: Optional[int] = Field(default=None)
    is_active: bool = Field(default=False, index=True)
    status: str = Field(default="available")  # available|error
    capabilities: Optional[List[str]] = Field(sa_column=Column(JSON), default_factory=list)
    tags: Optional[List[str]] = Field(sa_column=Column(JSON), default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # 关系
    provider: Provider = Relationship(back_populates="models")


class File(SQLModel, table=True):
    """文件上传表"""
    __tablename__ = "files"
    
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    filename: str
    original_title: Optional[str] = Field(default=None)
    file_size: Optional[int] = Field(default=None)
    upload_time: datetime = Field(default_factory=datetime.utcnow)
    
    # 关系
    strategy: Optional["Strategy"] = Relationship(back_populates="file")
    processed_documents: List["ProcessedDocument"] = Relationship(back_populates="file")


class Strategy(SQLModel, table=True):
    """文档处理策略表"""
    __tablename__ = "strategies"
    
    file_id: str = Field(primary_key=True, foreign_key="files.id")
    config: Dict[str, Any] = Field(sa_column=Column(JSON))  # StrategyConfig JSON
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # 关系
    file: File = Relationship(back_populates="strategy")


class ProcessedDocument(SQLModel, table=True):
    """处理后文档表"""
    __tablename__ = "processed_documents"
    
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    file_id: str = Field(foreign_key="files.id", index=True)
    original_filename: str
    processed_path: str
    character_count: int = Field(default=0)
    processing_strategy: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # 关系
    file: File = Relationship(back_populates="processed_documents")


class Session(SQLModel, table=True):
    """会话表"""
    __tablename__ = "sessions"
    
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    title: str
    document: Dict[str, Any] = Field(sa_column=Column(JSON))  # 文档信息JSON
    processing_strategy: Optional[Dict[str, Any]] = Field(sa_column=Column(JSON), default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # 关系
    messages: List["SessionMessage"] = Relationship(back_populates="session")


class SessionMessage(SQLModel, table=True):
    """会话消息表"""
    __tablename__ = "session_messages"
    __table_args__ = (UniqueConstraint("session_id", "seq", name="uix_session_seq"),)
    
    id: str = Field(primary_key=True, default_factory=lambda: str(uuid.uuid4()))
    session_id: str = Field(foreign_key="sessions.id", index=True)
    role: str = Field(index=True)  # user|assistant|system
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    seq: int  # 消息序号
    # 转发来源信息
    source_info: Optional[Dict[str, Any]] = Field(default=None, sa_column=Column(JSON))
    
    # 关系
    session: Session = Relationship(back_populates="messages")


class LogEntry(SQLModel, table=True):
    """日志条目表"""
    __tablename__ = "logs"
    
    id: Optional[int] = Field(primary_key=True, default=None)  # 自增主键
    timestamp: datetime = Field(default_factory=datetime.utcnow, index=True)
    level: str = Field(index=True)  # DEBUG, INFO, WARNING, ERROR, CRITICAL
    module: str = Field(index=True)  # 模块名
    message: str = Field(sa_column=Column(Text))  # 日志消息，支持长文本
    ctx: Optional[Dict[str, Any]] = Field(sa_column=Column(JSON), default=None)  # 上下文信息
    extra: Optional[Dict[str, Any]] = Field(sa_column=Column(JSON), default=None)  # 额外信息