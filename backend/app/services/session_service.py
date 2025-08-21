"""
会话服务
"""

from typing import List, Optional, Dict, Any, Tuple
from app.models.database_models import Session, SessionMessage
from app.repositories.interfaces import ISessionRepository
from app.services.conversation_memory_manager import ConversationMemoryManager
import uuid
from datetime import datetime
from pydantic import BaseModel


class ForwardMessagesDto(BaseModel):
    source_session_id: str
    message_ids: List[str]
    target_session_id: Optional[str] = None
    new_session_title: Optional[str] = None
    force_summarize: bool = False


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

    # ========== 新增：对话转发 ==========
    async def forward_messages(self, dto: ForwardMessagesDto, chat_service: "ChatService") -> Tuple[Session, str, int]:
        """
        转发消息到目标会话（支持复制或自动摘要）
        返回：(目标会话, 模式 "copied"|"summarized", 写入条数)
        """
        # 1. 验证
        if not dto.source_session_id or not dto.message_ids:
            raise ValueError("source_session_id 和 message_ids 不能为空")

        source_session = await self.session_repo.load(dto.source_session_id)
        if not source_session:
            raise ValueError("源会话不存在")

        # 3. 获取消息并估算 tokens
        messages = await self.session_repo.get_messages_by_ids(dto.message_ids)
        if not messages:
            raise ValueError("未找到要转发的消息")

        total_tokens = chat_service.estimate_tokens_for_messages(messages)
        mode = "copied"
        forwarded_count = 0

        # 强制摘要阈值与数量限制
        HARD_MSG_LIMIT = 50
        TOKEN_THRESHOLD = 4096
        
        target_session: Optional[Session] = None
        new_session_created = False
        
        try:
            # 2. 目标会话处理
            if dto.target_session_id:
                target_session = await self.session_repo.load(dto.target_session_id)
                if not target_session:
                    raise ValueError("目标会话不存在")
            else:
                # 标记为新创建的会话，以便在异常时清理
                new_session_created = True
                new_title = dto.new_session_title or f"来自《{source_session.title}》的转发"
                target_session = await self.session_repo.save(Session(
                    title=new_title, 
                    document=source_session.document, 
                    processing_strategy=source_session.processing_strategy
                ))

            if dto.force_summarize or len(messages) > HARD_MSG_LIMIT or total_tokens > TOKEN_THRESHOLD:
                # 摘要模式
                summary = await chat_service.summarize_messages_for_forwarding(messages, source_session.title)
                summary_prefix = f"来自会话《{source_session.title}》的转发摘要：\n"
                new_msg = SessionMessage(
                    session_id=target_session.id,
                    role="system",
                    content=summary_prefix + (summary or "(无摘要)"),
                    timestamp=datetime.utcnow(),
                    seq=0,
                    source_info={
                        "source_session_id": source_session.id,
                        "source_session_title": source_session.title,
                        "mode": "summarized"
                    }
                )
                await self.session_repo.append_message(target_session.id, new_msg)
                mode = "summarized"
                forwarded_count = 1
            else:
                # 复制模式：克隆消息并设置来源
                clones: List[SessionMessage] = []
                for m in messages:
                    clones.append(SessionMessage(
                        session_id=target_session.id,
                        role=m.role,
                        content=m.content,
                        timestamp=datetime.utcnow(),
                        seq=0,
                        source_info={
                            "source_session_id": source_session.id,
                            "source_session_title": source_session.title,
                            "mode": "copied",
                            "origin_message_id": m.id
                        }
                    ))
                forwarded_count = await self.session_repo.bulk_create_messages(target_session.id, clones)
                mode = "copied"

            # 返回最新目标会话
            refreshed = await self.session_repo.load(target_session.id)
            return refreshed, mode, forwarded_count
            
        except Exception as e:
            # 如果是新创建的会话且转发失败，需要清理孤立会话
            if new_session_created and target_session:
                try:
                    await self.session_repo.delete(target_session.id)
                except:
                    # 清理失败也不应阻止原异常的抛出
                    pass
            raise e