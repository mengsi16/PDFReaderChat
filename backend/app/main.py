"""
FastAPI应用主入口
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
from pathlib import Path
import shutil

from app.core.config import get_settings
from app.core.logging import LoggingConfigurator, LoggingMiddleware
from app.database import init_database
from app.api import (
    upload_router,
    documents_router,
    chat_router,
    pdf_chat_router,
    providers_router,
    sessions_router
)
from app.api import logs
import logging

# 获取设置
settings = get_settings()

# 初始化日志系统（在应用创建之前）
LoggingConfigurator.setup()

# 创建FastAPI应用
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug
)

# 添加日志中间件（在CORS之前）
app.add_middleware(LoggingMiddleware)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册API路由
app.include_router(upload_router, prefix="/api", tags=["upload"])
app.include_router(documents_router, prefix="/api", tags=["documents"])
app.include_router(chat_router, prefix="/api", tags=["chat"])
app.include_router(pdf_chat_router, prefix="/api", tags=["pdf-chat"])
app.include_router(providers_router, prefix="/api", tags=["providers"])
app.include_router(sessions_router, prefix="/api", tags=["sessions"])
app.include_router(logs.router, prefix="/api", tags=["logs"])  # 新增日志API

# 挂载静态文件（如果前端存在）
frontend_dist_path = "../frontend/dist"
if os.path.exists(frontend_dist_path):
    app.mount("/", StaticFiles(directory=frontend_dist_path, html=True), name="static")
else:
    print(f"前端构建目录 {frontend_dist_path} 不存在，仅提供API服务")


@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    logger = logging.getLogger("startup")
    
    # 不同级别的日志示例
    logger.debug(f"🔧 开始初始化应用 - {settings.app_name}")
    logger.info(f"🚀 正在启动 {settings.app_name} v{settings.app_version}")
    logger.success(f"✅ 日志系统已激活，当前级别: DEBUG")
    print(f"正在启动 {settings.app_name} v{settings.app_version}")
    
    # 初始化数据库
    try:
        await init_database()
        logger.success("✅ 数据库初始化完成")
        print("数据库初始化完成")
    except Exception as e:
        logger.error(f"❌ 数据库初始化失败: {e}", exc_info=True)
        print(f"数据库初始化失败: {e}")
        raise
    
    # 确保必要目录存在
    directories = [
        settings.upload_dir,
        settings.processed_documents_dir, 
        settings.logs_dir,  # 确保日志目录存在
        settings.sessions_dir
    ]
    
    # 迁移项目根目录下的历史目录到 backend 目录，避免污染根目录
    legacy_dirs = {
        "uploads": str(Path(settings.upload_dir).parent.parent / "uploads"),
        "processed_documents": str(Path(settings.processed_documents_dir).parent.parent / "processed_documents"),
    }

    for name, legacy in legacy_dirs.items():
        try:
            legacy_path = Path(legacy)
            target_path = Path(settings.upload_dir) if name == "uploads" else Path(settings.processed_documents_dir)
            if legacy_path.exists() and legacy_path.is_dir():
                # 将文件移动到新的 backend 目录
                for item in legacy_path.iterdir():
                    dest = target_path / item.name
                    if not target_path.exists():
                        target_path.mkdir(parents=True, exist_ok=True)
                    # 同名文件跳过，避免覆盖
                    if dest.exists():
                        continue
                    try:
                        shutil.move(str(item), str(dest))
                    except Exception:
                        pass
        except Exception:
            # 迁移失败不阻塞启动
            pass

    for directory in directories:
        dir_path = Path(directory)
        if not dir_path.exists():
            dir_path.mkdir(parents=True, exist_ok=True)
            logger.warning(f"⚠️  目录不存在，已自动创建: {directory}")
        else:
            logger.debug(f"📁 目录已就绪: {directory}")
    
    logger.success(f"🎉 {settings.app_name} v{settings.app_version} 启动完成!")
    
    logger.info(f"应用启动完成 - {settings.app_name} v{settings.app_version}")
    print("应用启动完成")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    logger = logging.getLogger("shutdown")
    logger.warning(f"⚠️  应用正在关闭 - {settings.app_name} v{settings.app_version}")
    logger.debug("🔧 清理资源...")
    logger.info("👋 应用已关闭")
    print("应用正在关闭...")


@app.get("/api/health")
async def health_check():
    """健康检查端点"""
    return {
        "status": "ok",
        "version": settings.app_version,
        "app": settings.app_name
    }


@app.get("/api/info")
async def app_info():
    """应用信息端点"""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "debug": settings.debug,
        "persistence_backend": settings.persistence_backend,
        "features": {
            "pdf_processing": True,
            "multi_modal_vision": True,
            "conversation_memory": True,
            "provider_management": True,
            "session_management": True
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )