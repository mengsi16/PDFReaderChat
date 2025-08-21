"""
OpenAI API客户端实现
"""

import httpx
from typing import List, Dict, Any, AsyncGenerator
try:
    # This works when imported as part of a package.
    from .base_client import BaseModelClient
except ImportError:
    # This works when the script is run directly.
    from base_client import BaseModelClient
import tiktoken
import json
import asyncio


class OpenAIClient(BaseModelClient):
    """OpenAI API客户端"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 初始化OpenAI客户端
        self.client = openai.AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.endpoint if self.endpoint else None,
            timeout=self.timeout
        )
        
        # 检查是否是视觉模型
        self._supports_vision = any(
            vision_keyword in self.model_id.lower() 
            for vision_keyword in ["vision", "gpt-4v", "gpt-4-turbo"]
        )
    
    async def chat_stream(
        self, 
        messages: List[Dict[str, Any]], 
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式聊天完成"""
        try:
            # 准备请求参数
            request_params = {
                "model": self.model_id,
                "messages": messages,
                "stream": True,
                "temperature": kwargs.get("temperature", 0.7),
            }
            
            # 添加max_tokens（如果提供）
            if "max_tokens" in kwargs and kwargs["max_tokens"]:
                request_params["max_tokens"] = kwargs["max_tokens"]
            
            # 发起流式请求
            stream = await self.client.chat.completions.create(**request_params)
            
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            yield f"错误: {str(e)}"
    
    async def chat_completion(
        self, 
        messages: List[Dict[str, Any]], 
        **kwargs
    ) -> Dict[str, Any]:
        """一次性聊天完成"""
        try:
            # 准备请求参数
            request_params = {
                "model": self.model_id,
                "messages": messages,
                "temperature": kwargs.get("temperature", 0.7),
            }
            
            # 添加max_tokens（如果提供）
            if "max_tokens" in kwargs and kwargs["max_tokens"]:
                request_params["max_tokens"] = kwargs["max_tokens"]
            
            # 发起请求
            response = await self.client.chat.completions.create(**request_params)
            
            return {
                "id": response.id,
                "object": "chat.completion",
                "created": response.created,
                "model": response.model,
                "choices": [
                    {
                        "index": choice.index,
                        "message": {
                            "role": choice.message.role,
                            "content": choice.message.content
                        },
                        "finish_reason": choice.finish_reason
                    }
                    for choice in response.choices
                ],
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                    "total_tokens": response.usage.total_tokens if response.usage else 0
                }
            }
            
        except Exception as e:
            raise Exception(f"OpenAI API调用失败: {str(e)}")
    
    def supports_vision(self) -> bool:
        """是否支持视觉输入"""
        return self._supports_vision
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            # 发送简单的测试请求
            response = await self.client.chat.completions.create(
                model=self.model_id,
                messages=[{"role": "user", "content": "test"}],
                max_tokens=1
            )
            return response is not None
        except:
            return False