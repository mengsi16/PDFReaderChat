"""
模型提供商服务
"""

from typing import List, Optional, Dict, Any
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from app.repositories.interfaces import IProviderRepository, IModelRepository
from app.models.database_models import Provider
from tools.llm.client_factory import LLMClientFactory
import logging

logger = logging.getLogger(__name__)


class ProviderService:
    """模型提供商服务"""
    
    def __init__(
        self,
        provider_repo: IProviderRepository,
        model_repo: IModelRepository,
        session_factory: async_sessionmaker
    ):
        self.provider_repo = provider_repo
        self.model_repo = model_repo
        self.session_factory = session_factory
        # 将 session_factory 赋给 repo，以便它们可以创建自己的 session
        self.provider_repo.session_factory = self.session_factory
        self.model_repo.session_factory = self.session_factory
    
    async def _execute_with_session(self, coro):
        """使用独立的session执行协程"""
        async with self.session_factory() as session:
            # 为 repo 设置当前 session
            self.provider_repo.set_session(session)
            self.model_repo.set_session(session)
            return await coro

    async def create_provider(self, name: str, type: str, endpoint: str, api_key: str = "", is_default: bool = False) -> Provider:
        async with self.session_factory() as session:
            self.provider_repo.set_session(session)
            self.model_repo.set_session(session)

            # 如果设置了 is_default，则取消其他默认提供商
            if is_default:
                await self.provider_repo.unset_all_defaults()

            provider = Provider(
                name=name,
                type=type,
                endpoint=endpoint,
                api_key=api_key,
                is_default=is_default,
                status="unknown"
            )
            
            created_provider = await self.provider_repo.add(provider)
            await session.commit()
            await session.refresh(created_provider)
            return created_provider

    async def list_providers(self) -> List[Provider]:
        async with self.session_factory() as session:
            self.provider_repo.set_session(session)
            return await self.provider_repo.list()

    async def update_provider_statuses(self) -> List[Dict[str, Any]]:
        """列出所有提供商，并异步更新其状态"""
        providers = await self.list_providers()
        
        # 为每个提供商创建一个新的 ProviderService 实例来执行测试
        tasks = [
            self._create_service_and_test(p.id) for p in providers
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)

        updated_providers_map = {}
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Error updating provider status: {result}", exc_info=True)
                continue
            
            if result and result.get("success"):
                updated_providers_map[result["provider_id"]] = result["status"]

        # 更新数据库中的状态
        async with self.session_factory() as session:
            self.provider_repo.set_session(session)
            for provider_id, status in updated_providers_map.items():
                await self.provider_repo.update_status(provider_id, status)
            await session.commit()

        # 重新获取最新的提供商列表
        latest_providers = await self.list_providers()
        return [p.to_dict() for p in latest_providers]

    async def _create_service_and_test(self, provider_id: str) -> Dict[str, Any]:
        """创建一个新的服务实例来测试提供商连接"""
        from app.repositories.sqlite_impl import ProviderRepositoryImpl, ModelRepositoryImpl
        
        provider_repo = ProviderRepositoryImpl()
        model_repo = ModelRepositoryImpl()
        
        service_instance = ProviderService(provider_repo, model_repo, self.session_factory)
        return await service_instance.test_provider_connection(provider_id)
        
    async def get_provider(self, provider_id: str) -> Optional[Provider]:
        async with self.session_factory() as session:
            self.provider_repo.set_session(session)
            return await self.provider_repo.find_by_id(provider_id)

    async def update_provider(self, provider_id: str, **kwargs) -> Optional[Provider]:
        async with self.session_factory() as session:
            self.provider_repo.set_session(session)

            # 过滤掉值为None的字段
            update_data = {k: v for k, v in kwargs.items() if v is not None}

            # 如果 is_default 设置为 True，则取消其他所有提供商的默认设置
            if update_data.get("is_default"):
                await self.provider_repo.unset_all_defaults(exclude_id=provider_id)
            
            provider = await self.provider_repo.update(provider_id, update_data)
            if provider:
                await session.commit()
                await session.refresh(provider)
            return provider

    async def delete_provider(self, provider_id: str) -> bool:
        async with self.session_factory() as session:
            self.provider_repo.set_session(session)
            self.model_repo.set_session(session)
            
            # 检查是否有模型关联到此提供商
            models = await self.model_repo.list_by_provider(provider_id)
            if models:
                raise ValueError("无法删除提供商，因为它已关联了模型。请先删除所有相关模型。")

            success = await self.provider_repo.delete(provider_id)
            if success:
                await session.commit()
            return success

    async def activate_model(self, model_id: str) -> bool:
        async with self.session_factory() as session:
            self.model_repo.set_session(session)
            
            # 先停用所有模型
            await self.model_repo.deactivate_all_models()
            
            # 激活指定模型
            success = await self.model_repo.activate_model(model_id)
            if success:
                await session.commit()
            return success

    async def get_active_model_with_provider(self) -> Optional[Dict[str, Any]]:
        async with self.session_factory() as session:
            self.model_repo.set_session(session)
            return await self.model_repo.get_active_model_with_provider()

    async def test_provider_connection(self, provider_id: str) -> Dict[str, Any]:
        """测试指定提供商的连接状态"""
        async with self.session_factory() as session:
            self.provider_repo.set_session(session)
            provider = await self.provider_repo.find_by_id(provider_id)

            if not provider:
                return {
                    "success": False,
                    "status": "not_found",
                    "message": "提供商不存在",
                    "provider_id": provider_id
                }

            factory = LLMClientFactory()
            client_config = {
                "type": provider.type,
                "endpoint": provider.endpoint,
                "api_key": provider.api_key,
                "model_id": "test"
            }

            try:
                if not factory.validate_config(client_config):
                    raise ValueError("客户端配置无效")
                
                client = factory.create_client(client_config)
                health = await client.health_check()
                
                status = "active" if health else "error"
                message = "连接成功" if health else "连接失败"

                await self.provider_repo.update_status(provider_id, status)
                await session.commit()

                return {
                    "success": health,
                    "status": status,
                    "message": message,
                    "provider_id": provider_id
                }
            except Exception as e:
                logger.error(f"测试提供商 {provider.name} ({provider_id}) 连接失败: {e}", exc_info=True)
                
                await self.provider_repo.update_status(provider_id, "error")
                await session.commit()
                
                return {
                    "success": False,
                    "status": "error",
                    "message": "连接测试期间发生错误",
                    "error": str(e),
                    "provider_id": provider_id
                }

    # Model相关方法
    async def create_model(self, name: str, model_id: str, provider_id: str, **kwargs) -> "Model":
        async with self.session_factory() as session:
            self.model_repo.set_session(session)
            from app.models.database_models import Model
            model = Model(
                name=name,
                model_id=model_id,
                provider_id=provider_id,
                **kwargs
            )
            created_model = await self.model_repo.add(model)
            await session.commit()
            await session.refresh(created_model)
            return created_model
    
    async def get_model(self, model_id: str) -> Optional[Provider]: # This method was not in the new_code, but should be changed for consistency
        async with self.session_factory() as session:
            self.model_repo.set_session(session)
            return await self.model_repo.find_by_id(model_id)
    
    async def list_models(self, provider_id: Optional[str] = None) -> List["Model"]:
        async with self.session_factory() as session:
            self.model_repo.set_session(session)
            if provider_id:
                return await self.model_repo.list_by_provider(provider_id)
            return await self.model_repo.list()
    
    async def activate_model(self, model_id: str) -> bool:
        async with self.session_factory() as session:
            self.model_repo.set_session(session)
            success = await self.model_repo.activate_model(model_id)
            if success:
                await session.commit()
            return success
    
    async def deactivate_model(self, model_id: str) -> bool:
        async with self.session_factory() as session:
            self.model_repo.set_session(session)
            success = await self.model_repo.deactivate_model(model_id)
            if success:
                await session.commit()
            return success
    
    async def get_active_model(self) -> Optional[Dict[str, Any]]:
        async with self.session_factory() as session:
            self.model_repo.set_session(session)
            self.provider_repo.set_session(session)

            active_model_info = await self.model_repo.get_active_model_with_provider()
            if not active_model_info:
                # 尝试获取默认提供商的第一个模型作为备选
                default_provider = await self.provider_repo.get_default()
                if default_provider:
                    models = await self.model_repo.list_by_provider(default_provider.id)
                    if models:
                        # 激活第一个模型并返回
                        await self.activate_model(models[0].id)
                        return await self.model_repo.get_active_model_with_provider()
                return None
            return active_model_info
    
    async def create_model_client_snapshot(self) -> Optional[Dict[str, Any]]:
        active_info = await self.get_active_model()
        if not active_info:
            return None

        factory = LLMClientFactory()
        client_config = {
            "type": active_info["provider_type"],
            "endpoint": active_info["provider_endpoint"],
            "api_key": active_info["provider_api_key"],
            "model_id": active_info["model_id"],
            "context_length": active_info["context_length"]
        }

        if factory.validate_config(client_config):
            return client_config
        return None