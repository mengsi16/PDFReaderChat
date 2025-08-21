"""
依赖注入管理
"""

from functools import lru_cache
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.connection import get_session, AsyncSessionLocal
from app.repositories.sqlite_impl import (
    ProviderRepositoryImpl,
    ModelRepositoryImpl,
    SessionRepositoryImpl,
    StrategyRepositoryImpl,
    FileRepositoryImpl,
    ProcessedDocumentRepositoryImpl
)
from app.services import (
    DocumentProcessorService,
    ProviderService,
    SessionService,
    ChatService,
    StrategyManager
)


# Repository依赖
def get_provider_repository():
    """获取提供商Repository"""
    return ProviderRepositoryImpl()


def get_model_repository():
    """获取模型Repository"""
    return ModelRepositoryImpl()


async def get_session_repository(session: AsyncSession = Depends(get_session)):
    """获取会话Repository"""
    repo = SessionRepositoryImpl()
    repo.set_session(session)
    return repo


async def get_strategy_repository(session: AsyncSession = Depends(get_session)):
    """获取策略Repository"""
    repo = StrategyRepositoryImpl()
    repo.set_session(session)
    return repo


async def get_file_repository(session: AsyncSession = Depends(get_session)):
    """获取文件Repository"""
    return FileRepositoryImpl(session)


async def get_processed_document_repository(session: AsyncSession = Depends(get_session)):
    """获取处理后文档Repository"""
    return ProcessedDocumentRepositoryImpl(session)


# Service依赖
async def get_document_processor_service(
    processed_doc_repo = Depends(get_processed_document_repository),
    file_repo = Depends(get_file_repository)
):
    """获取文档处理服务"""
    return DocumentProcessorService(processed_doc_repo, file_repo)


def get_provider_service(
    provider_repo: ProviderRepositoryImpl = Depends(get_provider_repository),
    model_repo: ModelRepositoryImpl = Depends(get_model_repository)
) -> ProviderService:
    """获取提供商服务"""
    return ProviderService(
        provider_repo=provider_repo,
        model_repo=model_repo,
        session_factory=AsyncSessionLocal
    )


async def get_session_service(
    session_repo = Depends(get_session_repository)
):
    """获取会话服务"""
    return SessionService(session_repo)


async def get_strategy_manager(
    strategy_repo = Depends(get_strategy_repository)
):
    """获取策略管理器"""
    return StrategyManager(strategy_repo)


async def get_chat_service(
    document_processor_service = Depends(get_document_processor_service),
    provider_service = Depends(get_provider_service),
    session_service = Depends(get_session_service)
):
    """获取聊天服务"""
    return ChatService(
        document_processor_service,
        provider_service,
        session_service
    )