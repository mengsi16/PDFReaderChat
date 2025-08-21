"""
LLM客户端基础接口 - OpenAI Chat风格
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, AsyncGenerator, Optional
from pydantic import BaseModel


class ChatMessage(BaseModel):
    """聊天消息模型"""
    role: str  # user|assistant|system
    content: str | List[Dict[str, Any]]  # 文本或多模态内容


class ChatCompletionRequest(BaseModel):
    """Chat Completion请求模型"""
    messages: List[ChatMessage]
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = None
    stream: bool = False
    model: Optional[str] = None


class BaseModelClient(ABC):
    """
    LLM客户端基础接口
    统一OpenAI Chat Completion风格，支持文本和视觉多模态
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        初始化客户端
        
        Args:
            config: 配置字典，包含endpoint、api_key、model_id等
        """
        self.config = config
        self.endpoint = config.get("endpoint", "")
        self.api_key = config.get("api_key", "")
        self.model_id = config.get("model_id", "")
        self.timeout = config.get("timeout", 30)
    
    @abstractmethod
    async def chat_stream(
        self, 
        messages: List[Dict[str, Any]], 
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        流式聊天完成
        
        Args:
            messages: OpenAI格式的消息列表
            **kwargs: 其他参数（temperature、max_tokens等）
        
        Yields:
            str: 流式文本片段
        """
        pass
    
    @abstractmethod
    async def chat_completion(
        self, 
        messages: List[Dict[str, Any]], 
        **kwargs
    ) -> Dict[str, Any]:
        """
        一次性聊天完成
        
        Args:
            messages: OpenAI格式的消息列表
            **kwargs: 其他参数
        
        Returns:
            OpenAI格式的响应字典
        """
        pass
    
    @abstractmethod
    def supports_vision(self) -> bool:
        """
        是否支持视觉输入
        
        Returns:
            bool: 是否支持视觉
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """
        健康检查
        
        Returns:
            bool: 客户端是否健康
        """
        pass
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        
        Returns:
            模型信息字典
        """
        return {
            "model_id": self.model_id,
            "endpoint": self.endpoint,
            "supports_vision": self.supports_vision(),
            "config": self.config
        }