"""
数据库连接管理
"""

from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.core.config import get_settings
from app.models.database_models import *  # noqa
import os
from pathlib import Path


settings = get_settings()

# 确保数据目录存在 - 使用更健壮的路径构造方式
if ":///" in settings.database_url:
    db_path_str = settings.database_url.split("///", 1)[1]
    data_dir = Path(db_path_str).parent
else:
    # 默认数据目录
    data_dir = Path(__file__).parent.parent.parent / "data"
data_dir.mkdir(parents=True, exist_ok=True)

# 创建异步引擎
async_engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    future=True
)

# 创建同步引擎（用于创建表等操作）
sync_database_url = settings.database_url.replace("+aiosqlite", "")
sync_engine = create_engine(sync_database_url, echo=settings.debug)

# 异步会话工厂
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False
)


def get_engine():
    """获取同步引擎"""
    return sync_engine


async def get_session() -> AsyncSession:
    """获取异步数据库会话"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


def create_tables():
    """创建所有表"""
    SQLModel.metadata.create_all(sync_engine)


async def init_database():
    """初始化数据库"""
    # 创建表
    create_tables()
    print("数据库表创建完成")
    # 轻量迁移：确保新增列存在
    await _ensure_source_info_column()
    
    # 执行数据迁移（如果需要）
    await _run_migration_if_needed()
    
    # 这里可以添加初始数据的创建逻辑
    await _create_default_data()


async def _create_default_data():
    """创建默认数据"""
    async with AsyncSessionLocal() as session:
        try:
            # 检查是否已有提供商
            from sqlmodel import select
            from app.models.database_models import Provider
            
            result = await session.execute(select(Provider))
            existing_providers = result.scalars().all()
            
            if not existing_providers:
                # 创建默认Ollama提供商
                default_provider = Provider(
                    name="Ollama Local",
                    type="ollama",
                    endpoint="http://localhost:11434",
                    is_default=True,
                    status="inactive"
                )
                session.add(default_provider)
                await session.commit()
                print("创建默认Ollama提供商")
                
        except Exception as e:
            print(f"创建默认数据时出错: {e}")
            await session.rollback()


async def _run_migration_if_needed():
    """运行数据迁移（如果需要）"""
    try:
        from app.migrations.migrator import JsonToSqliteMigrator
        
        # 获取数据目录路径
        migration_data_dir = Path(__file__).parent.parent.parent / "data"
        
        # 创建迁移器并运行
        migrator = JsonToSqliteMigrator(str(migration_data_dir), AsyncSessionLocal)
        
        # 检查是否需要迁移
        if await migrator.is_database_empty():
            print("检测到数据库为空，开始自动迁移...")
            result = await migrator.migrate_all()
            if result.get("errors"):
                print(f"迁移过程中发生错误: {result['errors']}")
            else:
                print(f"数据迁移完成: providers={result['providers']}, models={result['models']}, sessions={result['sessions']}")
        else:
            print("数据库非空，跳过自动迁移")
            
    except Exception as e:
        print(f"数据迁移过程中发生错误: {e}")
        # 迁移失败不应阻止应用启动
        import traceback
        traceback.print_exc()


async def _ensure_source_info_column():
    """确保 session_messages 表包含 source_info 列（JSON）"""
    try:
        from sqlalchemy import text
        async with AsyncSessionLocal() as session:
            # 检查列是否存在
            check_sql = text("PRAGMA table_info('session_messages')")
            result = await session.execute(check_sql)
            cols = [row[1] for row in result.fetchall()]
            if 'source_info' not in cols:
                # SQLite 添加列
                await session.execute(text("ALTER TABLE session_messages ADD COLUMN source_info JSON"))
                await session.commit()
                print("已添加 session_messages.source_info 列")
    except Exception as e:
        # 不阻塞启动
        print(f"检查/添加 source_info 列失败: {e}")