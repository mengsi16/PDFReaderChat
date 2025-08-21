"""
从JSON文件迁移数据到SQLite数据库
"""

import os
import json
import asyncio
import uuid
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

from app.database.connection import init_database, AsyncSessionLocal
from app.models.database_models import Provider, Model, Session, SessionMessage
from app.repositories.sqlite_impl import (
    ProviderRepositoryImpl,
    ModelRepositoryImpl, 
    SessionRepositoryImpl
)


class JSONToSQLiteMigrator:
    """JSON到SQLite数据迁移器"""
    
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.session = None
        
    async def __aenter__(self):
        """异步上下文管理器入口"""
        await init_database()
        self.session = AsyncSessionLocal()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        if self.session:
            await self.session.close()
    
    async def migrate_all(self):
        """迁移所有数据"""
        print("开始数据迁移...")
        
        # 迁移提供商和模型
        providers_migrated = await self.migrate_providers()
        models_migrated = await self.migrate_models()
        
        # 迁移会话
        sessions_migrated = await self.migrate_sessions()
        
        print(f"数据迁移完成:")
        print(f"  - 提供商: {providers_migrated}")
        print(f"  - 模型: {models_migrated}")
        print(f"  - 会话: {sessions_migrated}")
    
    async def migrate_providers(self) -> int:
        """迁移提供商数据"""
        providers_file = self.data_dir / "providers.json"
        if not providers_file.exists():
            print("providers.json 不存在，跳过提供商迁移")
            return 0
        
        try:
            with open(providers_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            provider_repo = ProviderRepositoryImpl(self.session)
            migrated_count = 0
            
            # 处理不同的JSON结构
            providers_data = []
            if isinstance(data, dict):
                if "providers" in data:
                    providers_data = data["providers"]
                else:
                    # 假设整个字典就是提供商数据
                    providers_data = list(data.values()) if all(isinstance(v, dict) for v in data.values()) else [data]
            elif isinstance(data, list):
                providers_data = data
            
            for provider_data in providers_data:
                try:
                    # 创建Provider对象 - 处理字段命名映射
                    provider = Provider(
                        id=provider_data.get("id", str(uuid.uuid4())),
                        name=provider_data.get("name", "Unknown Provider"),
                        type=provider_data.get("type", "unknown"),
                        endpoint=provider_data.get("endpoint", ""),
                        api_key=provider_data.get("apiKey", provider_data.get("api_key", "")),  # camelCase兼容
                        is_default=provider_data.get("isDefault", provider_data.get("is_default", False)),  # camelCase兼容
                        status=provider_data.get("status", "inactive")
                    )
                    
                    # 处理时间字段
                    if "created_at" in provider_data:
                        try:
                            provider.created_at = datetime.fromisoformat(provider_data["created_at"].replace("Z", "+00:00"))
                        except:
                            pass
                    
                    if "updated_at" in provider_data:
                        try:
                            provider.updated_at = datetime.fromisoformat(provider_data["updated_at"].replace("Z", "+00:00"))
                        except:
                            pass
                    
                    await provider_repo.add(provider)
                    migrated_count += 1
                    print(f"迁移提供商: {provider.name}")
                    
                except Exception as e:
                    print(f"迁移提供商失败: {e}")
                    continue
            
            return migrated_count
            
        except Exception as e:
            print(f"读取providers.json失败: {e}")
            return 0
    
    async def migrate_models(self) -> int:
        """迁移模型数据"""
        models_file = self.data_dir / "models.json"
        if not models_file.exists():
            print("models.json 不存在，跳过模型迁移")
            return 0
        
        try:
            with open(models_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            model_repo = ModelRepositoryImpl()
            model_repo.set_session(self.session)
            provider_repo = ProviderRepositoryImpl()
            provider_repo.set_session(self.session)
            migrated_count = 0
            
            # 获取所有提供商，用于关联模型
            providers = await provider_repo.list()
            provider_map = {p.name: p.id for p in providers}
            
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
                    # 查找对应的提供商 - 处理字段命名映射
                    provider_id = None
                    if "providerId" in model_data:  # camelCase
                        provider_id = model_data["providerId"]
                    elif "provider_id" in model_data:  # snake_case
                        provider_id = model_data["provider_id"]
                    elif "provider_name" in model_data:
                        provider_id = provider_map.get(model_data["provider_name"])
                    elif "provider" in model_data:
                        provider_id = provider_map.get(model_data["provider"])
                    
                    if not provider_id and providers:
                        # 如果没有找到提供商，使用第一个提供商
                        provider_id = providers[0].id
                    
                    if not provider_id:
                        print(f"跳过模型 {model_data.get('name', 'Unknown')}：无法找到关联提供商")
                        continue
                    
                    # 创建Model对象 - 处理字段命名映射
                    capabilities = model_data.get("capabilities", [])
                    if isinstance(capabilities, dict):
                        capabilities = []  # 将dict转为list，保持兼容
                    tags = model_data.get("tags", [])
                    if isinstance(tags, dict):
                        tags = []  # 将dict转为list，保持兼容
                        
                    model = Model(
                        id=model_data.get("id", str(uuid.uuid4())),
                        name=model_data.get("name", "Unknown Model"),
                        model_id=model_data.get("modelId", model_data.get("model_id", model_data.get("name", "unknown"))),  # camelCase兼容
                        provider_id=provider_id,
                        context_length=model_data.get("contextLength", model_data.get("context_length")),  # camelCase兼容
                        is_active=model_data.get("isActive", model_data.get("is_active", False)),  # camelCase兼容
                        status=model_data.get("status", "available"),
                        capabilities=capabilities,
                        tags=tags
                    )
                    
                    # 处理时间字段
                    if "created_at" in model_data:
                        try:
                            model.created_at = datetime.fromisoformat(model_data["created_at"].replace("Z", "+00:00"))
                        except:
                            pass
                    
                    if "updated_at" in model_data:
                        try:
                            model.updated_at = datetime.fromisoformat(model_data["updated_at"].replace("Z", "+00:00"))
                        except:
                            pass
                    
                    await model_repo.add(model)
                    migrated_count += 1
                    print(f"迁移模型: {model.name}")
                    
                except Exception as e:
                    print(f"迁移模型失败: {e}")
                    continue
            
            return migrated_count
            
        except Exception as e:
            print(f"读取models.json失败: {e}")
            return 0
    
    async def migrate_sessions(self) -> int:
        """迁移会话数据"""
        sessions_dir = self.data_dir / "sessions"
        if not sessions_dir.exists():
            print("sessions目录不存在，跳过会话迁移")
            return 0
        
        session_repo = SessionRepositoryImpl()
        session_repo.set_session(self.session)
        migrated_count = 0
        
        # 遍历所有会话文件
        for session_file in sessions_dir.glob("*.json"):
            try:
                with open(session_file, 'r', encoding='utf-8') as f:
                    session_data = json.load(f)
                
                # 创建Session对象
                session = Session(
                    id=session_data.get("id", str(uuid.uuid4())),
                    title=session_data.get("title", "Untitled Session"),
                    document=session_data.get("document", {}),
                    processing_strategy=session_data.get("processing_strategy")
                )
                
                # 处理时间字段
                if "created_at" in session_data:
                    try:
                        session.created_at = datetime.fromisoformat(session_data["created_at"].replace("Z", "+00:00"))
                    except:
                        pass
                
                if "updated_at" in session_data:
                    try:
                        session.updated_at = datetime.fromisoformat(session_data["updated_at"].replace("Z", "+00:00"))
                    except:
                        pass
                
                # 保存会话  
                await session_repo.save(session)
                
                # 迁移会话消息
                messages = session_data.get("messages", [])
                for i, msg_data in enumerate(messages):
                    try:
                        message = SessionMessage(
                            id=msg_data.get("id", str(uuid.uuid4())),
                            session_id=session.id,
                            role=msg_data.get("role", "user"),
                            content=msg_data.get("content", ""),
                            seq=msg_data.get("seq", i + 1)
                        )
                        
                        # 处理时间字段
                        if "timestamp" in msg_data:
                            try:
                                message.timestamp = datetime.fromisoformat(msg_data["timestamp"].replace("Z", "+00:00"))
                            except:
                                pass
                        
                        await session_repo.append_message(session.id, message)
                        
                    except Exception as e:
                        print(f"迁移消息失败: {e}")
                        continue
                
                migrated_count += 1
                print(f"迁移会话: {session.title}")
                
            except Exception as e:
                print(f"迁移会话文件 {session_file} 失败: {e}")
                continue
        
        return migrated_count
    
    async def backup_json_files(self):
        """备份原JSON文件"""
        backup_dir = self.data_dir / "backup"
        backup_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 备份文件
        for json_file in ["providers.json", "models.json"]:
            src_file = self.data_dir / json_file
            if src_file.exists():
                backup_file = backup_dir / f"{json_file}.{timestamp}.bak"
                backup_file.write_bytes(src_file.read_bytes())
                print(f"备份 {json_file} 到 {backup_file}")
        
        # 备份sessions目录
        sessions_dir = self.data_dir / "sessions"
        if sessions_dir.exists():
            backup_sessions_dir = backup_dir / f"sessions.{timestamp}.bak"
            import shutil
            shutil.copytree(sessions_dir, backup_sessions_dir)
            print(f"备份sessions目录到 {backup_sessions_dir}")


async def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="JSON到SQLite数据迁移工具")
    parser.add_argument("--data-dir", default="./data", help="数据目录路径")
    parser.add_argument("--backup", action="store_true", help="备份原JSON文件")
    parser.add_argument("--dry-run", action="store_true", help="试运行，不实际迁移")
    
    args = parser.parse_args()
    
    if args.dry_run:
        print("试运行模式，不会实际迁移数据")
        return
    
    async with JSONToSQLiteMigrator(args.data_dir) as migrator:
        if args.backup:
            await migrator.backup_json_files()
        
        await migrator.migrate_all()


if __name__ == "__main__":
    asyncio.run(main())