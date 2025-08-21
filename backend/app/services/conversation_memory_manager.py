"""
会话记忆管理器
实现"最近N轮+摘要"的会话记忆策略
"""

from typing import List, Dict, Any, Optional
from app.repositories.interfaces import ISessionRepository
from app.models.database_models import SessionMessage
import uuid
from datetime import datetime


class ConversationMemoryManager:
    """会话记忆管理器"""
    
    def __init__(self, session_repo: ISessionRepository):
        self.session_repo = session_repo
        self.default_memory_limit = 10  # 默认保留最近10轮对话
        self.summary_trigger_threshold = 20  # 当消息数超过20时触发摘要
    
    async def build_context(
        self, 
        session_id: str, 
        new_user_message: str,
        limit_tokens: Optional[int] = None,
        memory_limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        构建对话上下文
        
        Args:
            session_id: 会话ID
            new_user_message: 新的用户消息
            limit_tokens: token限制
            memory_limit: 记忆条数限制
        
        Returns:
            OpenAI格式的消息列表
        """
        memory_limit = memory_limit or self.default_memory_limit
        
        # 获取会话消息
        messages = await self.session_repo.get_messages(session_id)
        
        # 构建消息上下文
        context_messages = []
        
        # 1. 检查是否有摘要消息
        summary_messages = [msg for msg in messages if msg.role == "system" and "摘要" in msg.content]
        if summary_messages:
            # 取最新的摘要
            latest_summary = max(summary_messages, key=lambda x: x.timestamp)
            context_messages.append({
                "role": "system",
                "content": latest_summary.content
            })
        
        # 2. 添加最近N轮对话
        recent_messages = [msg for msg in messages if msg.role != "system" or "摘要" not in msg.content]
        recent_messages = sorted(recent_messages, key=lambda x: x.seq)[-memory_limit*2:]  # *2因为一轮包含user和assistant
        
        for msg in recent_messages:
            context_messages.append({
                "role": msg.role,
                "content": msg.content
            })
        
        # 3. 添加新的用户消息
        context_messages.append({
            "role": "user", 
            "content": new_user_message
        })
        
        # 4. 如果有token限制，进行裁剪
        if limit_tokens:
            context_messages = self._trim_by_tokens(context_messages, limit_tokens)
        
        return context_messages
    
    async def append_message(
        self, 
        session_id: str, 
        role: str, 
        content: str
    ) -> SessionMessage:
        """
        向会话添加消息
        
        Args:
            session_id: 会话ID
            role: 消息角色
            content: 消息内容
        
        Returns:
            添加的消息对象
        """
        message = SessionMessage(
            session_id=session_id,
            role=role,
            content=content,
            timestamp=datetime.utcnow(),
            seq=0  # 将在repository中设置正确的序号
        )
        
        # 添加消息到会话
        await self.session_repo.append_message(session_id, message)
        
        # 检查是否需要生成摘要
        await self._check_and_create_summary(session_id)
        
        return message
    
    async def _check_and_create_summary(self, session_id: str) -> None:
        """
        检查并创建摘要
        
        Args:
            session_id: 会话ID
        """
        messages = await self.session_repo.get_messages(session_id)
        
        # 过滤掉摘要消息
        non_summary_messages = [msg for msg in messages if not (msg.role == "system" and "摘要" in msg.content)]
        
        if len(non_summary_messages) >= self.summary_trigger_threshold:
            # 需要创建摘要
            summary_content = await self._generate_summary(non_summary_messages)
            
            # 添加摘要消息
            summary_message = SessionMessage(
                session_id=session_id,
                role="system",
                content=f"对话摘要: {summary_content}",
                timestamp=datetime.utcnow(),
                seq=0
            )
            
            await self.session_repo.append_message(session_id, summary_message)
    
    async def _generate_summary(self, messages: List[SessionMessage]) -> str:
        """
        生成对话摘要
        
        Args:
            messages: 消息列表
        
        Returns:
            摘要文本
        """
        # 简单的摘要策略：提取关键信息
        # 在实际应用中，可以使用LLM来生成摘要
        
        user_messages = [msg for msg in messages if msg.role == "user"]
        assistant_messages = [msg for msg in messages if msg.role == "assistant"]
        
        summary_parts = []
        
        if user_messages:
            # 提取用户的主要问题
            first_question = user_messages[0].content[:100] + "..." if len(user_messages[0].content) > 100 else user_messages[0].content
            summary_parts.append(f"用户最初询问: {first_question}")
            
            if len(user_messages) > 1:
                last_question = user_messages[-1].content[:100] + "..." if len(user_messages[-1].content) > 100 else user_messages[-1].content
                summary_parts.append(f"最近询问: {last_question}")
        
        summary_parts.append(f"对话轮数: {len(user_messages)}")
        summary_parts.append(f"生成时间: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return " | ".join(summary_parts)
    
    def _trim_by_tokens(self, messages: List[Dict[str, Any]], max_tokens: int) -> List[Dict[str, Any]]:
        """
        根据token数量裁剪消息
        
        Args:
            messages: 消息列表
            max_tokens: 最大token数
        
        Returns:
            裁剪后的消息列表
        """
        # 简单的token估算：中文字符*2 + 英文单词*1.3
        def estimate_tokens(text: str) -> int:
            chinese_chars = len([c for c in text if '\u4e00' <= c <= '\u9fff'])
            other_chars = len(text) - chinese_chars
            return int(chinese_chars * 2 + other_chars * 1.3)
        
        total_tokens = 0
        result_messages = []
        
        # 从后往前添加消息，保证最新的消息被保留
        for message in reversed(messages):
            message_tokens = estimate_tokens(message["content"])
            if total_tokens + message_tokens <= max_tokens:
                result_messages.insert(0, message)
                total_tokens += message_tokens
            else:
                break
        
        return result_messages
    
    async def clear_session_memory(self, session_id: str) -> bool:
        """
        清空会话记忆
        
        Args:
            session_id: 会话ID
        
        Returns:
            是否成功清空
        """
        return await self.session_repo.clear_messages(session_id)
    
    async def get_memory_stats(self, session_id: str) -> Dict[str, Any]:
        """
        获取会话记忆统计信息
        
        Args:
            session_id: 会话ID
        
        Returns:
            统计信息
        """
        messages = await self.session_repo.get_messages(session_id)
        
        user_count = len([msg for msg in messages if msg.role == "user"])
        assistant_count = len([msg for msg in messages if msg.role == "assistant"])
        system_count = len([msg for msg in messages if msg.role == "system"])
        summary_count = len([msg for msg in messages if msg.role == "system" and "摘要" in msg.content])
        
        total_chars = sum(len(msg.content) for msg in messages)
        
        return {
            "total_messages": len(messages),
            "user_messages": user_count,
            "assistant_messages": assistant_count,
            "system_messages": system_count,
            "summary_messages": summary_count,
            "total_characters": total_chars,
            "conversation_turns": user_count
        }