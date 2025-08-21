"""
SQLite Repository实现
"""

from typing import List, Optional, Dict, Any
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from app.repositories.interfaces import (
    IProviderRepository, IModelRepository, ISessionRepository,
    IStrategyRepository, IFileRepository, IProcessedDocumentRepository
)
from app.models.database_models import (
    Provider, Model, Session, SessionMessage,
    File, Strategy, ProcessedDocument
)
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ProviderRepositoryImpl(IProviderRepository):
    """SQLite提供商Repository实现"""
    
    def __init__(self, session: Optional[AsyncSession] = None, session_factory: Optional[async_sessionmaker] = None):
        self.session = session
        self.session_factory = session_factory

    def set_session(self, session: AsyncSession):
        self.session = session

    async def add(self, provider: Provider) -> Provider:
        """添加提供商"""
        if not self.session:
            raise RuntimeError("Session is not set")
        self.session.add(provider)
        return provider
    
    async def list(self) -> List[Provider]:
        """查找所有提供商"""
        if not self.session:
            raise RuntimeError("Session is not set")
        result = await self.session.execute(select(Provider))
        return result.scalars().all()
    
    async def find_by_id(self, provider_id: str) -> Optional[Provider]:
        """根据ID查找提供商"""
        if not self.session:
            raise RuntimeError("Session is not set")
        result = await self.session.execute(select(Provider).where(Provider.id == provider_id))
        return result.scalars().first()

    async def get_default(self) -> Optional[Provider]:
        """获取默认提供商"""
        if not self.session:
            raise RuntimeError("Session is not set")
        result = await self.session.execute(select(Provider).where(Provider.is_default == True))
        return result.scalars().first()
    
    async def update(self, provider_id: str, update_data: Dict[str, Any]) -> Optional[Provider]:
        """更新提供商"""
        if not self.session:
            raise RuntimeError("Session is not set")
        
        update_data["updated_at"] = datetime.utcnow()
        result = await self.session.execute(
            update(Provider)
            .where(Provider.id == provider_id)
            .values(**update_data)
            .returning(Provider)
        )
        return result.scalars().first()

    async def update_status(self, provider_id: str, status: str):
        if not self.session:
            raise RuntimeError("Session is not set")
        await self.session.execute(
            update(Provider)
            .where(Provider.id == provider_id)
            .values(status=status, updated_at=datetime.utcnow())
        )

    async def unset_all_defaults(self, exclude_id: Optional[str] = None):
        if not self.session:
            raise RuntimeError("Session is not set")
        
        stmt = update(Provider).where(Provider.is_default == True)
        if exclude_id:
            stmt = stmt.where(Provider.id != exclude_id)
        await self.session.execute(stmt.values(is_default=False))
    
    async def delete(self, provider_id: str) -> bool:
        """删除提供商"""
        if not self.session:
            raise RuntimeError("Session is not set")
        result = await self.session.execute(delete(Provider).where(Provider.id == provider_id))
        return result.rowcount > 0


class ModelRepositoryImpl(IModelRepository):
    """SQLite模型Repository实现"""
    
    def __init__(self, session: Optional[AsyncSession] = None, session_factory: Optional[async_sessionmaker] = None):
        self.session = session
        self.session_factory = session_factory

    def set_session(self, session: AsyncSession):
        self.session = session

    async def add(self, model: Model) -> Model:
        """添加模型"""
        if not self.session:
            raise RuntimeError("Session is not set")
        self.session.add(model)
        return model
    
    async def list_by_provider(self, provider_id: str) -> List[Model]:
        """根据提供商ID查找所有模型"""
        if not self.session:
            raise RuntimeError("Session is not set")
        result = await self.session.execute(select(Model).where(Model.provider_id == provider_id))
        return result.scalars().all()

    async def list(self) -> List[Model]:
        """列出所有模型"""
        if not self.session:
            raise RuntimeError("Session is not set")
        result = await self.session.execute(select(Model))
        return result.scalars().all()
    
    async def find_by_id(self, model_id: str) -> Optional[Model]:
        """根据ID查找模型"""
        if not self.session:
            raise RuntimeError("Session is not set")
        result = await self.session.execute(select(Model).where(Model.id == model_id))
        return result.scalars().first()
    
    async def activate_model(self, model_id: str) -> bool:
        """激活指定模型"""
        if not self.session:
            raise RuntimeError("Session is not set")
        
        result = await self.session.execute(
            update(Model)
            .where(Model.id == model_id)
            .values(is_active=True, updated_at=datetime.utcnow())
        )
        return result.rowcount > 0

    async def deactivate_model(self, model_id: str) -> bool:
        """停用指定模型"""
        if not self.session:
            raise RuntimeError("Session is not set")
        
        result = await self.session.execute(
            update(Model)
            .where(Model.id == model_id)
            .values(is_active=False, updated_at=datetime.utcnow())
        )
        return result.rowcount > 0

    async def deactivate_all_models(self):
        """停用所有模型"""
        if not self.session:
            raise RuntimeError("Session is not set")
        
        await self.session.execute(update(Model).values(is_active=False))

    async def get_active_model_with_provider(self) -> Optional[Dict[str, Any]]:
        """查找当前激活的模型及其提供商信息"""
        if not self.session:
            raise RuntimeError("Session is not set")
        
        stmt = (
            select(Model, Provider)
            .join(Provider, Model.provider_id == Provider.id)
            .where(Model.is_active == True)
        )
        result = await self.session.execute(stmt)
        row = result.first()
        if row:
            model, provider = row
            return {
                "model_id": model.model_id,
                "name": model.name,
                "context_length": model.context_length,
                "provider_id": provider.id,
                "provider_name": provider.name,
                "provider_type": provider.type,
                "provider_endpoint": provider.endpoint,
                "provider_api_key": provider.api_key
            }
        return None
    
    async def update(self, model_id: str, update_data: Dict[str, Any]) -> Optional[Model]:
        """更新模型"""
        if not self.session:
            raise RuntimeError("Session is not set")
        
        update_data["updated_at"] = datetime.utcnow()
        result = await self.session.execute(
            update(Model)
            .where(Model.id == model_id)
            .values(**update_data)
            .returning(Model)
        )
        return result.scalars().first()
    
    async def delete(self, model_id: str) -> bool:
        """删除模型"""
        if not self.session:
            raise RuntimeError("Session is not set")
        result = await self.session.execute(delete(Model).where(Model.id == model_id))
        return result.rowcount > 0


class SessionRepositoryImpl(ISessionRepository):
    """SQLite会话Repository实现"""
    
    def __init__(self, session: Optional[AsyncSession] = None, session_factory: Optional[async_sessionmaker] = None):
        self.session = session
        self.session_factory = session_factory

    def set_session(self, session: AsyncSession):
        self.session = session
    
    async def save(self, session_obj: Session) -> Session:
        """保存会话"""
        if not self.session:
            raise RuntimeError("Session is not set")
        self.session.add(session_obj)
        await self.session.commit()
        await self.session.refresh(session_obj)
        return session_obj
    
    async def load(self, session_id: str) -> Optional[Session]:
        """根据ID加载会话"""
        if not self.session:
            raise RuntimeError("Session is not set")
        result = await self.session.execute(select(Session).where(Session.id == session_id))
        return result.scalars().first()
    
    async def list(self) -> List[Session]:
        """列出所有会话"""
        if not self.session:
            raise RuntimeError("Session is not set")
        result = await self.session.execute(select(Session).order_by(Session.created_at.desc()))
        return result.scalars().all()
    
    async def append_message(self, session_id: str, message: SessionMessage) -> Session:
        """向会话追加消息"""
        if not self.session:
            raise RuntimeError("Session is not set")
        # 获取当前最大序号
        result = await self.session.execute(
            select(SessionMessage.seq)
            .where(SessionMessage.session_id == session_id)
            .order_by(SessionMessage.seq.desc())
            .limit(1)
        )
        max_seq = result.scalars().first()
        message.seq = (max_seq + 1) if max_seq is not None else 1
        
        # 添加消息
        self.session.add(message)
        
        # 更新会话时间
        await self.session.execute(
            update(Session)
            .where(Session.id == session_id)
            .values(updated_at=datetime.utcnow())
        )
        
        await self.session.commit()
        
        # 返回更新后的会话
        result = await self.session.execute(select(Session).where(Session.id == session_id))
        return result.scalars().first()
    
    async def get_messages(self, session_id: str, limit: Optional[int] = None) -> List[SessionMessage]:
        """获取会话消息"""
        if not self.session:
            raise RuntimeError("Session is not set")
        query = select(SessionMessage).where(SessionMessage.session_id == session_id).order_by(SessionMessage.seq)
        if limit:
            query = query.limit(limit)
        
        result = await self.session.execute(query)
        return result.scalars().all()

    async def get_messages_by_ids(self, message_ids: List[str]) -> List[SessionMessage]:
        """根据ID列表批量获取消息"""
        if not self.session:
            raise RuntimeError("Session is not set")
        if not message_ids:
            return []
        result = await self.session.execute(
            select(SessionMessage).where(SessionMessage.id.in_(message_ids))
        )
        # 按传入ID顺序返回
        items = {m.id: m for m in result.scalars().all()}
        return [items[mid] for mid in message_ids if mid in items]
    
    async def clear_messages(self, session_id: str) -> bool:
        """清空会话消息"""
        result = await self.session.execute(delete(SessionMessage).where(SessionMessage.session_id == session_id))
        await self.session.commit()
        return result.rowcount > 0
    
    async def delete(self, session_id: str) -> bool:
        """删除会话"""
        # 删除相关消息
        await self.session.execute(delete(SessionMessage).where(SessionMessage.session_id == session_id))
        # 删除会话
        result = await self.session.execute(delete(Session).where(Session.id == session_id))
        await self.session.commit()
        return result.rowcount > 0
    
    async def update(self, session_obj: Session) -> Session:
        """更新会话"""
        session_obj.updated_at = datetime.utcnow()
        self.session.add(session_obj)
        await self.session.commit()
        await self.session.refresh(session_obj)
        return session_obj

    async def bulk_create_messages(self, session_id: str, messages: List[SessionMessage]) -> int:
        """批量创建消息，自动续接seq，并更新会话更新时间"""
        if not self.session:
            raise RuntimeError("Session is not set")
        if not messages:
            return 0
        # 获取当前最大序号
        result = await self.session.execute(
            select(SessionMessage.seq)
            .where(SessionMessage.session_id == session_id)
            .order_by(SessionMessage.seq.desc())
            .limit(1)
        )
        base_seq = result.scalars().first() or 0
        # 赋予连续seq并设置session_id
        for idx, msg in enumerate(messages, start=1):
            msg.session_id = session_id
            msg.seq = base_seq + idx
            self.session.add(msg)
        # 更新会话时间
        await self.session.execute(
            update(Session)
            .where(Session.id == session_id)
            .values(updated_at=datetime.utcnow())
        )
        await self.session.commit()
        return len(messages)


class StrategyRepositoryImpl(IStrategyRepository):
    """SQLite策略Repository实现"""
    
    def __init__(self, session: Optional[AsyncSession] = None):
        self.session = session

    def set_session(self, session: AsyncSession):
        self.session = session
    
    async def save(self, file_id: str, strategy_config: Dict[str, Any]) -> Strategy:
        """保存策略配置"""
        if not self.session:
            raise RuntimeError("Session is not set")
        strategy = Strategy(
            file_id=file_id,
            config=strategy_config
        )
        self.session.add(strategy)
        await self.session.commit()
        await self.session.refresh(strategy)
        return strategy
    
    async def get(self, file_id: str) -> Optional[Strategy]:
        """获取策略配置"""
        if not self.session:
            raise RuntimeError("Session is not set")
        result = await self.session.execute(select(Strategy).where(Strategy.file_id == file_id))
        return result.scalars().first()
    
    async def update(self, file_id: str, strategy_config: Dict[str, Any]) -> Strategy:
        """更新策略配置"""
        if not self.session:
            raise RuntimeError("Session is not set")
        await self.session.execute(
            update(Strategy)
            .where(Strategy.file_id == file_id)
            .values(config=strategy_config, updated_at=datetime.utcnow())
        )
        await self.session.commit()
        
        result = await self.session.execute(select(Strategy).where(Strategy.file_id == file_id))
        return result.scalars().first()
    
    async def delete(self, file_id: str) -> bool:
        """删除策略配置"""
        if not self.session:
            raise RuntimeError("Session is not set")
        result = await self.session.execute(delete(Strategy).where(Strategy.file_id == file_id))
        await self.session.commit()
        return result.rowcount > 0


class FileRepositoryImpl(IFileRepository):
    """SQLite文件Repository实现"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def save(self, file: File) -> File:
        """保存文件记录"""
        self.session.add(file)
        await self.session.commit()
        await self.session.refresh(file)
        return file
    
    async def find_by_id(self, file_id: str) -> Optional[File]:
        """根据ID查找文件"""
        result = await self.session.execute(select(File).where(File.id == file_id))
        return result.scalars().first()
    
    async def find_all(self) -> List[File]:
        """查找所有文件"""
        result = await self.session.execute(select(File).order_by(File.upload_time.desc()))
        return result.scalars().all()
    
    async def delete(self, file_id: str) -> bool:
        """删除文件记录"""
        result = await self.session.execute(delete(File).where(File.id == file_id))
        await self.session.commit()
        return result.rowcount > 0


class ProcessedDocumentRepositoryImpl(IProcessedDocumentRepository):
    """SQLite处理后文档Repository实现"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def save(self, doc: ProcessedDocument) -> ProcessedDocument:
        """保存处理后文档"""
        self.session.add(doc)
        await self.session.commit()
        await self.session.refresh(doc)
        return doc
    
    async def find_by_id(self, doc_id: str) -> Optional[ProcessedDocument]:
        """根据ID查找处理后文档"""
        result = await self.session.execute(select(ProcessedDocument).where(ProcessedDocument.id == doc_id))
        return result.scalars().first()
    
    async def find_by_file_id(self, file_id: str) -> List[ProcessedDocument]:
        """根据文件ID查找处理后文档"""
        result = await self.session.execute(select(ProcessedDocument).where(ProcessedDocument.file_id == file_id))
        return result.scalars().all()
    
    async def find_all(self) -> List[ProcessedDocument]:
        """查找所有处理后文档"""
        result = await self.session.execute(select(ProcessedDocument).order_by(ProcessedDocument.created_at.desc()))
        return result.scalars().all()
    
    async def delete(self, doc_id: str) -> bool:
        """删除处理后文档"""
        result = await self.session.execute(delete(ProcessedDocument).where(ProcessedDocument.id == doc_id))
        await self.session.commit()
        return result.rowcount > 0


if __name__ == '__main__':
    import asyncio
    import sys
    import os
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlmodel import SQLModel

    # To run this script directly, add the project root to the Python path
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../../'))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

    from app.models.database_models import Provider, Model


    async def main():
        """测试函数"""
        # 使用内存数据库进行测试
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")

        # 创建表
        async with engine.begin() as conn:
            await conn.run_sync(SQLModel.metadata.create_all)

        # 创建 session 工厂
        session_factory = async_sessionmaker(engine, expire_on_commit=False)

        async with session_factory() as session:
            provider_repo = ProviderRepositoryImpl(session)
            model_repo = ModelRepositoryImpl(session)

            print("--- Testing ProviderRepository ---")
            # 1. 添加 Provider
            print("Adding a new provider...")
            new_provider = Provider(
                name="TestProvider",
                type="test",
                endpoint="http://localhost/test",
                api_key="test_key"
            )
            added_provider = await provider_repo.add(new_provider)
            await session.commit()
            await session.refresh(added_provider)
            print(f"Added provider: {added_provider.id}, {added_provider.name}")

            # 2. 列出所有 Provider
            print("\nListing all providers...")
            providers = await provider_repo.list()
            print(f"Found {len(providers)} providers.")
            for p in providers:
                print(f"  - {p.id}, {p.name}")

            # 3. 更新 Provider
            print(f"\nUpdating provider {added_provider.id}...")
            updated_provider = await provider_repo.update(
                added_provider.id,
                {"name": "UpdatedTestProvider"}
            )
            await session.commit()
            if updated_provider:
                print(f"Updated provider name: {updated_provider.name}")

            print("\n--- Testing ModelRepository ---")
            # 4. 添加 Model
            print("Adding a new model...")
            new_model = Model(
                provider_id=added_provider.id,
                name="TestModel",
                model_id="test-model-v1",
                is_active=False
            )
            added_model = await model_repo.add(new_model)
            await session.commit()
            await session.refresh(added_model)
            print(f"Added model: {added_model.id}, {added_model.name} for provider {added_provider.id}")

            # 5. 列出 Provider 下的 Model
            print(f"\nListing models for provider {added_provider.id}...")
            models = await model_repo.list_by_provider(added_provider.id)
            print(f"Found {len(models)} models.")
            for m in models:
                print(f"  - {m.id}, {m.name}, active: {m.is_active}")

            # 6. 激活 Model
            print(f"\nActivating model {added_model.id}...")
            success = await model_repo.activate_model(added_model.id)
            await session.commit()
            print(f"Activation successful: {success}")

            # 7. 获取激活的 Model
            print("\nGetting active model...")
            active_model_info = await model_repo.get_active_model_with_provider()
            if active_model_info:
                print(f"Active model: {active_model_info['name']} from provider {active_model_info['provider_name']}")
            else:
                print("No active model found.")

            # 8. 删除 Model
            print(f"\nDeleting model {added_model.id}...")
            deleted = await model_repo.delete(added_model.id)
            await session.commit()
            print(f"Model deleted: {deleted}")

            # 9. 删除 Provider
            print(f"\nDeleting provider {added_provider.id}...")
            deleted = await provider_repo.delete(added_provider.id)
            await session.commit()
            print(f"Provider deleted: {deleted}")

            print("\nListing all providers after deletion...")
            providers = await provider_repo.list()
            print(f"Found {len(providers)} providers.")


    asyncio.run(main())