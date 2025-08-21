"""
JsonToSqliteMigrator - 按照重构方案设计的数据迁移器
"""

import os
import json
import asyncio
import uuid
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.database_models import Provider, Model, Session, SessionMessage
from app.repositories.sqlite_impl import (
    ProviderRepositoryImpl,
    ModelRepositoryImpl, 
    SessionRepositoryImpl
)
import logging

logger = logging.getLogger(__name__)


class JsonToSqliteMigrator:
    """JSON到SQLite数据迁移器 - 负责将JSON源迁移至SQLite，保障幂等与一致性"""
    
    def __init__(self, data_dir: str, session_factory: "async_sessionmaker[AsyncSession]") -> None:
        """
        初始化迁移器
        
        Args:
            data_dir: JSON 根目录
            session_factory: 异步会话工厂
        """
        self.data_dir = Path(data_dir)
        self.session_factory = session_factory
        self.logger = logging.getLogger(f"{__name__}.JsonToSqliteMigrator")
        
    async def migrate_all(self) -> dict:
        """
        迁移 providers、models、sessions，返回统计: {providers:int, models:int, sessions:int, messages:int}. 
        任何子步骤失败不影响其它步骤，最终汇总错误。
        """
        stats = {
            "providers": 0,
            "models": 0, 
            "sessions": 0,
            "messages": 0,
            "errors": []
        }
        
        self.logger.info("开始完整数据迁移")
        
        try:
            # 检查是否需要迁移
            if not await self.is_database_empty():
                self.logger.info("数据库非空，跳过自动迁移")
                return stats
                
            # 备份源文件
            await self.backup_sources()
            
            # 分步迁移
            try:
                providers_count = await self.migrate_providers(str(self.data_dir / "providers.json"))
                stats["providers"] = providers_count
                self.logger.info(f"提供商迁移完成: {providers_count}")
            except Exception as e:
                error_msg = f"提供商迁移失败: {e}"
                self.logger.error(error_msg, exc_info=True)
                stats["errors"].append(error_msg)
            
            try:
                models_count = await self.migrate_models(str(self.data_dir / "models.json"))
                stats["models"] = models_count
                self.logger.info(f"模型迁移完成: {models_count}")
            except Exception as e:
                error_msg = f"模型迁移失败: {e}"
                self.logger.error(error_msg, exc_info=True)
                stats["errors"].append(error_msg)
                
            try:
                sessions_stats = await self.migrate_sessions(str(self.data_dir / "sessions"))
                stats["sessions"] = sessions_stats.get("sessions", 0)
                stats["messages"] = sessions_stats.get("messages", 0)
                self.logger.info(f"会话迁移完成: {sessions_stats}")
            except Exception as e:
                error_msg = f"会话迁移失败: {e}"
                self.logger.error(error_msg, exc_info=True)
                stats["errors"].append(error_msg)
                
            # 确保唯一默认提供商
            try:
                default_provider_id = await self.ensure_single_default_provider()
                self.logger.info(f"默认提供商设置完成: {default_provider_id}")
            except Exception as e:
                error_msg = f"默认提供商设置失败: {e}"
                self.logger.error(error_msg, exc_info=True)
                stats["errors"].append(error_msg)
                
        except Exception as e:
            error_msg = f"迁移过程发生意外错误: {e}"
            self.logger.error(error_msg, exc_info=True)
            stats["errors"].append(error_msg)
            
        self.logger.info(f"数据迁移完成，统计: {stats}")
        return stats

    async def migrate_providers(self, providers_path: str) -> int:
        """
        读取 providers.json，完成字段映射与插入/更新，返回迁移数量。处理 apiKey/isDefault 映射。
        """
        providers_file = Path(providers_path)
        if not providers_file.exists():
            self.logger.info(f"providers.json 不存在，跳过提供商迁移: {providers_path}")
            return 0
            
        try:
            with open(providers_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            async with self.session_factory() as session:
                provider_repo = ProviderRepositoryImpl()
                provider_repo.set_session(session)
                migrated_count = 0
                
                # 处理不同的JSON结构
                providers_data = []
                if isinstance(data, dict):
                    if "providers" in data:
                        providers_data = data["providers"]
                    else:
                        # 假设整个字典就是提供商数据 (key-value形式)
                        providers_data = list(data.values()) if all(isinstance(v, dict) for v in data.values()) else [data]
                elif isinstance(data, list):
                    providers_data = data
                
                for provider_data in providers_data:
                    try:
                        # 字段映射：camelCase -> snake_case
                        provider = Provider(
                            id=provider_data.get("id", str(uuid.uuid4())),
                            name=provider_data.get("name", "Unknown Provider"),
                            type=provider_data.get("type", "unknown"),
                            endpoint=provider_data.get("endpoint", ""),
                            api_key=provider_data.get("apiKey", provider_data.get("api_key", "")),  # apiKey -> api_key
                            is_default=provider_data.get("isDefault", provider_data.get("is_default", False)),  # isDefault -> is_default
                            status=provider_data.get("status", "inactive")
                        )
                        
                        # 处理时间字段
                        if "created_at" in provider_data:
                            try:
                                provider.created_at = datetime.fromisoformat(provider_data["created_at"].replace("Z", "+00:00"))
                            except Exception:
                                pass
                        
                        if "updated_at" in provider_data:
                            try:
                                provider.updated_at = datetime.fromisoformat(provider_data["updated_at"].replace("Z", "+00:00"))
                            except Exception:
                                pass
                        
                        # 检查是否已存在
                        existing = await provider_repo.find_by_id(provider.id)
                        if existing:
                            self.logger.info(f"提供商已存在，跳过: {provider.name}")
                            continue
                        
                        await provider_repo.add(provider)
                        migrated_count += 1
                        self.logger.info(f"迁移提供商: {provider.name}")
                        
                    except Exception as e:
                        self.logger.error(f"迁移提供商失败: {e}")
                        continue
                
                await session.commit()
                return migrated_count
                
        except Exception as e:
            self.logger.error(f"读取providers.json失败: {e}")
            return 0

    async def migrate_models(self, models_path: str) -> int:
        """
        读取 models.json，按 providerId/providerName 建立外键关系；capabilities/tags 作为 List[str] 存入 JSON 列。
        """
        models_file = Path(models_path)
        if not models_file.exists():
            self.logger.info(f"models.json 不存在，跳过模型迁移: {models_path}")
            return 0
        
        try:
            with open(models_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            async with self.session_factory() as session:
                model_repo = ModelRepositoryImpl()
                model_repo.set_session(session)
                provider_repo = ProviderRepositoryImpl()
                provider_repo.set_session(session)
                migrated_count = 0
                
                # 获取所有提供商，用于关联模型
                providers = await provider_repo.list()
                provider_map = {p.id: p.id for p in providers}  # id -> id 映射
                provider_name_map = {p.name: p.id for p in providers}  # name -> id 映射
                
                # 处理不同的JSON结构
                models_data = []
                if isinstance(data, dict):
                    if "models" in data:
                        models_data = data["models"]
                    else:
                        models_data = list(data.values()) if all(isinstance(v, dict) for v in data.values()) else [data]
                elif isinstance(data, list):
                    models_data = data
                
                for model_data in models_data:
                    try:
                        # 查找对应的提供商 - 字段映射
                        provider_id = None
                        if "providerId" in model_data:  # camelCase
                            provider_id = model_data["providerId"]
                        elif "provider_id" in model_data:  # snake_case
                            provider_id = model_data["provider_id"]
                        elif "provider_name" in model_data:
                            provider_id = provider_name_map.get(model_data["provider_name"])
                        elif "provider" in model_data:
                            provider_id = provider_name_map.get(model_data["provider"])
                        
                        if not provider_id:
                            self.logger.warning(f"跳过模型 {model_data.get('name', 'Unknown')}：无法找到关联提供商")
                            continue
                        
                        # 处理capabilities和tags - 确保为List[str]
                        capabilities = model_data.get("capabilities", [])
                        if not isinstance(capabilities, list):
                            capabilities = []
                        tags = model_data.get("tags", [])
                        if not isinstance(tags, list):
                            tags = []
                        
                        # 字段映射：camelCase -> snake_case
                        model = Model(
                            id=model_data.get("id", str(uuid.uuid4())),
                            name=model_data.get("name", "Unknown Model"),
                            model_id=model_data.get("modelId", model_data.get("model_id", model_data.get("name", "unknown"))),  # modelId -> model_id
                            provider_id=provider_id,
                            context_length=model_data.get("contextLength", model_data.get("context_length")),  # contextLength -> context_length
                            is_active=model_data.get("isActive", model_data.get("is_active", False)),  # isActive -> is_active
                            status=model_data.get("status", "available"),
                            capabilities=capabilities,
                            tags=tags
                        )
                        
                        # 处理时间字段
                        if "created_at" in model_data:
                            try:
                                model.created_at = datetime.fromisoformat(model_data["created_at"].replace("Z", "+00:00"))
                            except Exception:
                                pass
                        
                        if "updated_at" in model_data:
                            try:
                                model.updated_at = datetime.fromisoformat(model_data["updated_at"].replace("Z", "+00:00"))
                            except Exception:
                                pass
                        
                        # 检查是否已存在
                        existing = await model_repo.find_by_id(model.id)
                        if existing:
                            self.logger.info(f"模型已存在，跳过: {model.name}")
                            continue
                        
                        await model_repo.add(model)
                        migrated_count += 1
                        self.logger.info(f"迁移模型: {model.name}")
                        
                    except Exception as e:
                        self.logger.error(f"迁移模型失败: {e}")
                        continue
                
                await session.commit()
                return migrated_count
                
        except Exception as e:
            self.logger.error(f"读取models.json失败: {e}")
            return 0

    async def migrate_sessions(self, sessions_dir: str) -> dict:
        """
        迁移 sessions 及其 messages；返回 {sessions:int, messages:int}。若 (session_id, seq) 冲突，自动递增 seq。
        """
        sessions_path = Path(sessions_dir)
        if not sessions_path.exists():
            self.logger.info(f"sessions目录不存在，跳过会话迁移: {sessions_dir}")
            return {"sessions": 0, "messages": 0}
        
        async with self.session_factory() as session:
            session_repo = SessionRepositoryImpl()
            session_repo.set_session(session)
            sessions_count = 0
            messages_count = 0
            
            # 遍历所有会话文件
            for session_file in sessions_path.glob("*.json"):
                try:
                    with open(session_file, 'r', encoding='utf-8') as f:
                        session_data = json.load(f)
                    
                    # 创建Session对象
                    session_obj = Session(
                        id=session_data.get("id", str(uuid.uuid4())),
                        title=session_data.get("title", "Untitled Session"),
                        document=session_data.get("document", {}),
                        processing_strategy=session_data.get("processing_strategy")
                    )
                    
                    # 处理时间字段
                    if "created_at" in session_data:
                        try:
                            session_obj.created_at = datetime.fromisoformat(session_data["created_at"].replace("Z", "+00:00"))
                        except Exception:
                            pass
                    
                    if "updated_at" in session_data:
                        try:
                            session_obj.updated_at = datetime.fromisoformat(session_data["updated_at"].replace("Z", "+00:00"))
                        except Exception:
                            pass
                    
                    # 检查是否已存在
                    existing = await session_repo.load(session_obj.id)
                    if existing:
                        self.logger.info(f"会话已存在，跳过: {session_obj.title}")
                        continue
                    
                    # 保存会话
                    await session_repo.save(session_obj)
                    sessions_count += 1
                    
                    # 迁移会话消息
                    messages = session_data.get("messages", [])
                    for i, msg_data in enumerate(messages):
                        try:
                            message = SessionMessage(
                                id=msg_data.get("id", str(uuid.uuid4())),
                                session_id=session_obj.id,
                                role=msg_data.get("role", "user"),
                                content=msg_data.get("content", ""),
                                seq=msg_data.get("seq", i + 1)
                            )
                            
                            # 处理时间字段
                            if "timestamp" in msg_data:
                                try:
                                    message.timestamp = datetime.fromisoformat(msg_data["timestamp"].replace("Z", "+00:00"))
                                except Exception:
                                    pass
                            
                            await session_repo.append_message(session_obj.id, message)
                            messages_count += 1
                            
                        except Exception as e:
                            self.logger.error(f"迁移消息失败: {e}")
                            continue
                    
                    self.logger.info(f"迁移会话: {session_obj.title} (含 {len(messages)} 条消息)")
                    
                except Exception as e:
                    self.logger.error(f"迁移会话文件 {session_file} 失败: {e}")
                    continue
            
            await session.commit()
            return {"sessions": sessions_count, "messages": messages_count}

    async def ensure_single_default_provider(self) -> str:
        """
        保证仅一个默认提供商。返回保留为默认的 provider_id。
        """
        async with self.session_factory() as session:
            provider_repo = ProviderRepositoryImpl()
            provider_repo.set_session(session)
            
            providers = await provider_repo.list()
            default_providers = [p for p in providers if p.is_default]
            
            if len(default_providers) <= 1:
                if default_providers:
                    return default_providers[0].id
                else:
                    # 如果没有默认提供商，将第一个设置为默认
                    if providers:
                        first_provider = providers[0]
                        await provider_repo.update(first_provider.id, {"is_default": True})
                        await session.commit()
                        self.logger.info(f"设置默认提供商: {first_provider.name}")
                        return first_provider.id
                    return ""
            
            # 有多个默认提供商，需要修正
            self.logger.info(f"发现 {len(default_providers)} 个默认提供商，需要修正")
            
            # 优先保留 ollama-default，否则保留第一个
            keep_provider = None
            for p in default_providers:
                if "ollama" in p.name.lower() or "ollama-default" == p.id:
                    keep_provider = p
                    break
            
            if not keep_provider:
                keep_provider = default_providers[0]
            
            # 取消其他默认设置
            for p in default_providers:
                if p.id != keep_provider.id:
                    await provider_repo.update(p.id, {"is_default": False})
                    self.logger.info(f"取消默认设置: {p.name}")
            
            await session.commit()
            self.logger.info(f"保留默认提供商: {keep_provider.name}")
            return keep_provider.id

    async def backup_sources(self) -> None:
        """
        将 JSON 源备份至 backup 目录，包含 providers.json、models.json、sessions/。
        """
        backup_dir = self.data_dir / "backup"
        backup_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 备份JSON文件
        for json_file in ["providers.json", "models.json"]:
            src_file = self.data_dir / json_file
            if src_file.exists():
                backup_file = backup_dir / f"{json_file}.{timestamp}.bak"
                backup_file.write_bytes(src_file.read_bytes())
                self.logger.info(f"备份 {json_file} 到 {backup_file}")
        
        # 备份sessions目录
        sessions_dir = self.data_dir / "sessions"
        if sessions_dir.exists():
            backup_sessions_dir = backup_dir / f"sessions.{timestamp}.bak"
            shutil.copytree(sessions_dir, backup_sessions_dir)
            self.logger.info(f"备份sessions目录到 {backup_sessions_dir}")

    async def is_database_empty(self) -> bool:
        """
        检测 providers/models/sessions 是否皆为空，用于决定是否自动迁移。
        """
        async with self.session_factory() as session:
            provider_repo = ProviderRepositoryImpl()
            provider_repo.set_session(session)
            model_repo = ModelRepositoryImpl()
            model_repo.set_session(session)
            session_repo = SessionRepositoryImpl()
            session_repo.set_session(session)
            
            try:
                providers = await provider_repo.list()
                models = await model_repo.list()
                sessions = await session_repo.list()
                
                is_empty = len(providers) == 0 and len(models) == 0 and len(sessions) == 0
                self.logger.info(f"数据库空检查: providers={len(providers)}, models={len(models)}, sessions={len(sessions)}, empty={is_empty}")
                return is_empty
                
            except Exception as e:
                self.logger.error(f"检查数据库是否为空时出错: {e}")
                return False


async def run_migration(data_dir: str = "./backend/data"):
    """运行迁移的便捷函数"""
    from app.database.connection import AsyncSessionLocal
    
    migrator = JsonToSqliteMigrator(data_dir, AsyncSessionLocal)
    return await migrator.migrate_all()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="JSON到SQLite数据迁移工具")
    parser.add_argument("--data-dir", default="./backend/data", help="数据目录路径")
    parser.add_argument("--backup", action="store_true", help="备份原JSON文件")
    parser.add_argument("--dry-run", action="store_true", help="试运行，不实际迁移")
    
    args = parser.parse_args()
    
    if args.dry_run:
        print("试运行模式，不会实际迁移数据")
        exit(0)
    
    async def main():
        result = await run_migration(args.data_dir)
        print(f"迁移完成: {result}")
    
    asyncio.run(main())