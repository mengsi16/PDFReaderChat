"""
聊天API
"""

from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.core.dependencies import get_chat_service
from app.services.chat_service import ChatService

router = APIRouter()


class ChatQueryRequest(BaseModel):
    """聊天查询请求模型"""
    processed_doc_id: str
    question: str
    model_config: Optional[Dict[str, Any]] = None
    session_id: Optional[str] = None


class ChatTestRequest(BaseModel):
    """聊天测试请求模型"""
    message: str = "Hello, this is a test message."


@router.post("/chat/query")
async def chat_query(
    request: ChatQueryRequest,
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    基于文档进行聊天查询
    
    Args:
        request: 查询请求
        chat_service: 聊天服务
    
    Returns:
        流式响应
    """
    try:
        # 创建流式响应生成器
        async def generate_response():
            async for chunk in chat_service.query_with_context(
                request.processed_doc_id,
                request.question,
                request.model_config,
                request.session_id
            ):
                yield chunk
        
        return StreamingResponse(
            generate_response(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"  # 禁用nginx缓冲
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"聊天查询失败: {str(e)}")


@router.get("/chat/summary/{processed_doc_id}")
async def get_document_summary(
    processed_doc_id: str,
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    获取文档摘要
    
    Args:
        processed_doc_id: 处理后文档ID
        chat_service: 聊天服务
    
    Returns:
        文档摘要
    """
    try:
        summary = await chat_service.get_document_summary(processed_doc_id)
        
        if summary:
            return {
                "success": True,
                "summary": summary,
                "doc_id": processed_doc_id
            }
        else:
            raise HTTPException(status_code=404, detail="无法生成文档摘要")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取摘要失败: {str(e)}")


@router.post("/chat/test")
async def test_chat(
    request: ChatTestRequest,
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    测试聊天功能
    
    Args:
        request: 测试请求
        chat_service: 聊天服务
    
    Returns:
        测试结果
    """
    try:
        result = await chat_service.test_model_connection()
        
        return {
            "success": result["success"],
            "test_message": request.message,
            "model_info": result.get("model_info"),
            "message": result.get("message"),
            "error": result.get("error")
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"聊天测试失败: {str(e)}")


@router.get("/chat/health")
async def chat_health_check(
    chat_service: ChatService = Depends(get_chat_service)
):
    """
    聊天服务健康检查
    
    Args:
        chat_service: 聊天服务
    
    Returns:
        健康状态
    """
    try:
        result = await chat_service.test_model_connection()
        
        return {
            "status": "healthy" if result["success"] else "unhealthy",
            "model_available": result["success"],
            "details": result
        }
        
    except Exception as e:
        return {
            "status": "unhealthy",
            "model_available": False,
            "error": str(e)
        }