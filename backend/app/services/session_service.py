"""
会话服务
"""

from typing import List, Optional, Dict, Any
from app.models.database_models import Session, SessionMessage
from app.repositories.interfaces import ISessionRepository
from app.services.conversation_memory_manager import ConversationMemoryManager
import uuid
from datetime import datetime


class SessionService:
    """会话服务"""
    
    def __init__(self, session_repo: ISessionRepository):
        self.session_repo = session_repo
        self.memory_manager = ConversationMemoryManager(session_repo)
    
    async def create_session(
        self,
        title: str,
        document: Dict[str, Any],
        processing_strategy: Optional[Dict[str, Any]] = None
    ) -> Session:
        """
        创建新会话
        
        Args:
            title: 会话标题
            document: 文档信息
            processing_strategy: 处理策略
        
        Returns:
            创建的会话对象
        """
        session = Session(
            title=title,
            document=document,
            processing_strategy=processing_strategy
        )
        
        return await self.session_repo.save(session)
    
    async def get_session(self, session_id: str) -> Optional[Session]:
        """
        获取会话
        
        Args:
            session_id: 会话ID
        
        Returns:
            会话对象或None
        """
        return await self.session_repo.load(session_id)
    
    async def list_sessions(self) -> List[Session]:
        """
        列出所有会话
        
        Returns:
            会话列表
        """
        return await self.session_repo.list()
    
    async def update_session(
        self,
        session_id: str,
        title: Optional[str] = None,
        document: Optional[Dict[str, Any]] = None,
        processing_strategy: Optional[Dict[str, Any]] = None
    ) -> Optional[Session]:
        """
        更新会话
        
        Args:
            session_id: 会话ID
            title: 新标题
            document: 新文档信息
            processing_strategy: 新处理策略
        
        Returns:
            更新后的会话对象或None
        """
        session = await self.session_repo.load(session_id)
        if not session:
            return None
        
        if title is not None:
            session.title = title
        if document is not None:
            session.document = document
        if processing_strategy is not None:
            session.processing_strategy = processing_strategy
        
        return await self.session_repo.update(session)
    
    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str
    ) -> Optional[Session]:
        """
        向会话添加消息
        
        Args:
            session_id: 会话ID
            role: 消息角色 (user|assistant|system)
            content: 消息内容
        
        Returns:
            更新后的会话对象或None
        """
        # 验证会话存在
        session = await self.session_repo.load(session_id)
        if not session:
            return None
        
        # 验证角色
        if role not in ["user", "assistant", "system"]:
            raise ValueError(f"无效的消息角色: {role}")
        
        # 使用记忆管理器添加消息
        await self.memory_manager.append_message(session_id, role, content)
        
        # 返回更新后的会话
        return await self.session_repo.load(session_id)
    
    async def get_messages(
        self,
        session_id: str,
        limit: Optional[int] = None
    ) -> List[SessionMessage]:
        """
        获取会话消息
        
        Args:
            session_id: 会话ID
            limit: 消息数量限制
        
        Returns:
            消息列表
        """
        return await self.session_repo.get_messages(session_id, limit)
    
    async def clear_messages(self, session_id: str) -> bool:
        """
        清空会话消息
        
        Args:
            session_id: 会话ID
        
        Returns:
            是否成功清空
        """
        return await self.memory_manager.clear_session_memory(session_id)
    
    async def delete_session(self, session_id: str) -> bool:
        """
        删除会话
        
        Args:
            session_id: 会话ID
        
        Returns:
            是否成功删除
        """
        return await self.session_repo.delete(session_id)
    
    async def build_conversation_context(
        self,
        session_id: str,
        new_user_message: str,
        limit_tokens: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        构建对话上下文
        
        Args:
            session_id: 会话ID
            new_user_message: 新的用户消息
            limit_tokens: token限制
        
        Returns:
            OpenAI格式的消息列表
        """
        return await self.memory_manager.build_context(
            session_id, 
            new_user_message, 
            limit_tokens
        )
    
    async def get_session_stats(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        获取会话统计信息
        
        Args:
            session_id: 会话ID
        
        Returns:
            统计信息或None
        """
        session = await self.session_repo.load(session_id)
        if not session:
            return None
        
        memory_stats = await self.memory_manager.get_memory_stats(session_id)
        
        return {
            "session": {
                "id": session.id,
                "title": session.title,
                "created_at": session.created_at.isoformat(),
                "updated_at": session.updated_at.isoformat(),
                "document": session.document,
                "processing_strategy": session.processing_strategy
            },
            "memory": memory_stats
        }