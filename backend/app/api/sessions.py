"""
会话管理API
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from pydantic import AliasChoices, Field
from app.core.dependencies import get_session_service
from app.services.session_service import SessionService
from app.core.dependencies import get_chat_service
from app.services.chat_service import ChatService
from pydantic import Field

router = APIRouter()


class CreateSessionRequest(BaseModel):
    """创建会话请求模型"""
    title: str
    document: Dict[str, Any]
    processing_strategy: Optional[Dict[str, Any]] = None


class UpdateSessionRequest(BaseModel):
    """更新会话请求模型"""
    title: Optional[str] = None
    document: Optional[Dict[str, Any]] = None
    processing_strategy: Optional[Dict[str, Any]] = None


class AddMessageRequest(BaseModel):
    """添加消息请求模型"""
    role: str  # user|assistant|system
    content: str


class ForwardMessagesRequest(BaseModel):
    """转发消息请求模型

    说明：前端 HttpClient 会将请求体字段自动转换为 snake_case；
    为兼容历史文档中的 camelCase，这里同时支持两种风格的字段名。
    """
    source_session_id: str = Field(
        ..., description="源会话ID",
        validation_alias=AliasChoices("sourceSessionId", "source_session_id")
    )
    message_ids: list[str] = Field(
        default_factory=list, description="要转发的消息ID列表",
        validation_alias=AliasChoices("messageIds", "message_ids")
    )
    target_session_id: str | None = Field(
        default=None, description="目标会话ID（可选）",
        validation_alias=AliasChoices("targetSessionId", "target_session_id")
    )
    new_session_title: str | None = Field(
        default=None, description="新会话标题（如果不指定目标会话）",
        validation_alias=AliasChoices("newSessionTitle", "new_session_title")
    )
    force_summarize: bool = Field(
        default=False, description="是否强制摘要",
        validation_alias=AliasChoices("forceSummarize", "force_summarize")
    )


class ForwardMessagesResponse(BaseModel):
    success: bool
    targetSessionId: str
    forwardedCount: int
    mode: str  # "copied" | "summarized"


@router.post("/sessions")
async def create_session(
    request: CreateSessionRequest,
    session_service: SessionService = Depends(get_session_service)
):
    """
    创建新会话
    
    Args:
        request: 创建请求
        session_service: 会话服务
    
    Returns:
        创建的会话信息
    """
    try:
        session = await session_service.create_session(
            title=request.title,
            document=request.document,
            processing_strategy=request.processing_strategy
        )
        
        return {
            "success": True,
            "session": {
                "id": session.id,
                "title": session.title,
                "document": session.document,
                "processing_strategy": session.processing_strategy,
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat()
            },
            "message": "会话创建成功"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建会话失败: {str(e)}")


@router.get("/sessions")
async def list_sessions(
    session_service: SessionService = Depends(get_session_service)
):
    """
    列出所有会话
    
    Args:
        session_service: 会话服务
    
    Returns:
        会话列表
    """
    try:
        sessions = await session_service.list_sessions()
        
        return {
            "success": True,
            "sessions": [
                {
                    "id": s.id,
                    "title": s.title,
                    "document": s.document,
                    "processing_strategy": s.processing_strategy,
                    "created_at": s.created_at.isoformat(),
                    "updated_at": s.updated_at.isoformat()
                }
                for s in sessions
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取会话列表失败: {str(e)}")


@router.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    session_service: SessionService = Depends(get_session_service)
):
    """
    获取指定会话信息
    
    Args:
        session_id: 会话ID
        session_service: 会话服务
    
    Returns:
        会话信息
    """
    try:
        session = await session_service.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        return {
            "success": True,
            "session": {
                "id": session.id,
                "title": session.title,
                "document": session.document,
                "processing_strategy": session.processing_strategy,
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取会话失败: {str(e)}")


@router.put("/sessions/{session_id}")
async def update_session(
    session_id: str,
    request: UpdateSessionRequest,
    session_service: SessionService = Depends(get_session_service)
):
    """
    更新会话信息
    
    Args:
        session_id: 会话ID
        request: 更新请求
        session_service: 会话服务
    
    Returns:
        更新后的会话信息
    """
    try:
        session = await session_service.update_session(
            session_id,
            title=request.title,
            document=request.document,
            processing_strategy=request.processing_strategy
        )
        
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        return {
            "success": True,
            "session": {
                "id": session.id,
                "title": session.title,
                "document": session.document,
                "processing_strategy": session.processing_strategy,
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat()
            },
            "message": "会话更新成功"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新会话失败: {str(e)}")


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    session_service: SessionService = Depends(get_session_service)
):
    """
    删除会话
    
    Args:
        session_id: 会话ID
        session_service: 会话服务
    
    Returns:
        删除结果
    """
    try:
        success = await session_service.delete_session(session_id)
        
        if success:
            return {
                "success": True,
                "message": "会话删除成功",
                "session_id": session_id
            }
        else:
            raise HTTPException(status_code=404, detail="会话不存在")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除会话失败: {str(e)}")


@router.post("/sessions/{session_id}/messages")
async def add_message_to_session(
    session_id: str,
    request: AddMessageRequest,
    session_service: SessionService = Depends(get_session_service)
):
    """
    向会话添加消息
    
    Args:
        session_id: 会话ID
        request: 消息请求
        session_service: 会话服务
    
    Returns:
        添加结果
    """
    try:
        session = await session_service.add_message(
            session_id,
            request.role,
            request.content
        )
        
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        return {
            "success": True,
            "message": "消息添加成功",
            "session_id": session_id,
            "updated_at": session.updated_at.isoformat()
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加消息失败: {str(e)}")


@router.post("/sessions/forward", response_model=ForwardMessagesResponse)
async def forward_messages(
    request: ForwardMessagesRequest,
    session_service: SessionService = Depends(get_session_service),
    chat_service: ChatService = Depends(get_chat_service)
):
    """对话转发接口"""
    try:
        from app.services.session_service import ForwardMessagesDto
        dto = ForwardMessagesDto(
            source_session_id=request.source_session_id,
            message_ids=request.message_ids,
            target_session_id=request.target_session_id,
            new_session_title=request.new_session_title,
            force_summarize=request.force_summarize
        )
        target_session, mode, count = await session_service.forward_messages(dto, chat_service)
        return ForwardMessagesResponse(
            success=True,
            targetSessionId=target_session.id,
            forwardedCount=count,
            mode=mode
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"转发失败: {str(e)}")


@router.get("/sessions/{session_id}/messages")
async def get_session_messages(
    session_id: str,
    limit: Optional[int] = None,
    session_service: SessionService = Depends(get_session_service)
):
    """
    获取会话消息
    
    Args:
        session_id: 会话ID
        limit: 消息数量限制
        session_service: 会话服务
    
    Returns:
        消息列表
    """
    try:
        # 验证会话存在
        session = await session_service.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        messages = await session_service.get_messages(session_id, limit)
        
        return {
            "success": True,
            "session_id": session_id,
            "messages": [
                {
                    "id": msg.id,
                    "role": msg.role,
                    "content": msg.content,
                    "timestamp": msg.timestamp.isoformat(),
                    "seq": msg.seq
                }
                for msg in messages
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取会话消息失败: {str(e)}")


@router.delete("/sessions/{session_id}/messages")
async def clear_session_messages(
    session_id: str,
    session_service: SessionService = Depends(get_session_service)
):
    """
    清空会话消息
    
    Args:
        session_id: 会话ID
        session_service: 会话服务
    
    Returns:
        清空结果
    """
    try:
        # 验证会话存在
        session = await session_service.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        success = await session_service.clear_messages(session_id)
        
        if success:
            return {
                "success": True,
                "message": "会话消息清空成功",
                "session_id": session_id
            }
        else:
            raise HTTPException(status_code=500, detail="清空消息失败")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"清空会话消息失败: {str(e)}")


@router.get("/sessions/{session_id}/memory")
async def get_session_memory(
    session_id: str,
    new_user_message: str = "test",
    limit_tokens: Optional[int] = None,
    session_service: SessionService = Depends(get_session_service)
):
    """
    获取会话记忆上下文（用于调试）
    
    Args:
        session_id: 会话ID
        new_user_message: 新用户消息（用于上下文构建）
        limit_tokens: token限制
        session_service: 会话服务
    
    Returns:
        记忆上下文
    """
    try:
        # 验证会话存在
        session = await session_service.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="会话不存在")
        
        # 构建上下文
        context = await session_service.build_conversation_context(
            session_id,
            new_user_message,
            limit_tokens
        )
        
        return {
            "success": True,
            "session_id": session_id,
            "context_messages": context,
            "message_count": len(context)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取会话记忆失败: {str(e)}")


@router.get("/sessions/{session_id}/stats")
async def get_session_stats(
    session_id: str,
    session_service: SessionService = Depends(get_session_service)
):
    """
    获取会话统计信息
    
    Args:
        session_id: 会话ID
        session_service: 会话服务
    
    Returns:
        统计信息
    """
    try:
        stats = await session_service.get_session_stats(session_id)
        
        if stats:
            return {
                "success": True,
                "stats": stats
            }
        else:
            raise HTTPException(status_code=404, detail="会话不存在")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取会话统计失败: {str(e)}")