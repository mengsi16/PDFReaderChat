"""
日志管理API - 支持轮询获取日志
"""

from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from app.api.schemas import (
    LogQueryRequest, LogsResponse, LogStatusResponse, 
    SuccessResponse, CamelModel
)
from app.core.logging import LoggingConfigurator
import logging

router = APIRouter()

# 获取日志logger
logger = logging.getLogger(__name__)


@router.get("/logs", response_model=LogsResponse)
async def get_logs(
    since_id: Optional[int] = Query(None, description="起始日志ID（用于增量获取）"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量限制"),
    level: Optional[str] = Query(None, description="日志级别过滤")
):
    """
    获取日志列表（轮询方式）
    
    Args:
        since_id: 起始日志ID，用于增量获取新日志
        limit: 返回数量限制
        level: 日志级别过滤（DEBUG, INFO, WARNING, ERROR, CRITICAL）
    
    Returns:
        日志列表和总数
    """
    try:
        db_handler = LoggingConfigurator.get_db_handler()
        if not db_handler:
            raise HTTPException(status_code=503, detail="日志服务未初始化")
        
        # 获取日志
        logs = db_handler.get_logs(since_id=since_id, limit=limit, level=level)
        total = db_handler.get_count()
        
        logger.info(f"获取日志列表成功", extra={
            'extra': {
                'since_id': since_id,
                'limit': limit,
                'level': level,
                'returned_count': len(logs),
                'total_count': total
            }
        })
        
        return LogsResponse(
            success=True,
            logs=logs,
            total=total,
            since_id=since_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取日志失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取日志失败: {str(e)}")


@router.get("/logs/status", response_model=LogStatusResponse)
async def get_logs_status():
    """
    获取日志状态信息
    
    Returns:
        日志存储状态
    """
    try:
        db_handler = LoggingConfigurator.get_db_handler()
        if not db_handler:
            raise HTTPException(status_code=503, detail="日志服务未初始化")
        
        count = db_handler.get_count()
        
        logger.debug(f"获取日志状态", extra={'extra': {'stored_count': count}})
        
        return LogStatusResponse(
            success=True,
            stored_logs_count=count
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取日志状态失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取日志状态失败: {str(e)}")


@router.delete("/logs", response_model=SuccessResponse)
async def clear_logs():
    """
    清空所有日志
    
    Returns:
        清空结果
    """
    try:
        db_handler = LoggingConfigurator.get_db_handler()
        if not db_handler:
            raise HTTPException(status_code=503, detail="日志服务未初始化")
        
        old_count = db_handler.get_count()
        db_handler.clear()
        
        logger.info(f"清空日志成功", extra={
            'extra': {
                'cleared_count': old_count,
                'operation': 'clear_all_logs'
            }
        })
        
        return SuccessResponse(
            success=True,
            message=f"已清空 {old_count} 条日志"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"清空日志失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"清空日志失败: {str(e)}")


# 为未来SSE支持预留的端点
@router.get("/logs/stream/{task_id}")
async def stream_logs(task_id: str):
    """
    SSE实时日志流（预留接口）
    
    Args:
        task_id: 任务ID
        
    Returns:
        SSE事件流
    """
    # 这个接口暂时返回不支持的提示
    raise HTTPException(
        status_code=501, 
        detail="SSE实时日志流功能将在下一版本中实现，当前请使用轮询接口获取日志"
    )


# 健康检查端点
@router.get("/logs/health")
async def logs_health_check():
    """日志服务健康检查"""
    try:
        db_handler = LoggingConfigurator.get_db_handler()
        if not db_handler:
            return {
                "status": "error",
                "message": "日志服务未初始化",
                "initialized": False
            }
        
        count = db_handler.get_count()
        return {
            "status": "healthy",
            "message": "日志服务运行正常",
            "initialized": True,
            "stored_logs_count": count
        }
        
    except Exception as e:
        logger.error(f"日志健康检查失败: {str(e)}", exc_info=True)
        return {
            "status": "error", 
            "message": f"健康检查失败: {str(e)}",
            "initialized": False
        }