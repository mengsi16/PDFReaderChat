"""
Repository层 - 数据访问抽象
"""

from .interfaces import (
    IProviderRepository,
    IModelRepository,
    ISessionRepository,
    IStrategyRepository,
    IFileRepository,
    IProcessedDocumentRepository
)

from .sqlite_impl import (
    ProviderRepositoryImpl,
    ModelRepositoryImpl,
    SessionRepositoryImpl,
    StrategyRepositoryImpl,
    FileRepositoryImpl,
    ProcessedDocumentRepositoryImpl
)

__all__ = [
    # 接口
    "IProviderRepository",
    "IModelRepository", 
    "ISessionRepository",
    "IStrategyRepository",
    "IFileRepository",
    "IProcessedDocumentRepository",
    
    # SQLite实现
    "ProviderRepositoryImpl",
    "ModelRepositoryImpl",
    "SessionRepositoryImpl", 
    "StrategyRepositoryImpl",
    "FileRepositoryImpl",
    "ProcessedDocumentRepositoryImpl"
]