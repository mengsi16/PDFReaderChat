"""
智谱AI API客户端实现
"""

import httpx
from typing import List, Dict, Any, AsyncGenerator
try:
    # This works when imported as part of a package.
    from .base_client import BaseModelClient
except ImportError:
    # This works when the script is run directly.
    from base_client import BaseModelClient
import json
import time


class ZhipuClient(BaseModelClient):
    """智谱AI API客户端"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # 智谱AI默认端点
        if not self.endpoint:
            self.endpoint = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
        
        # 检查是否是视觉模型
        self._supports_vision = any(
            vision_keyword in self.model_id.lower() 
            for vision_keyword in ["vision", "glm-4v"]
        )
    
    def _convert_openai_to_zhipu_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """将OpenAI格式消息转换为智谱格式"""
        zhipu_messages = []
        
        for msg in messages:
            zhipu_msg = {
                "role": msg["role"],
                "content": ""
            }
            
            content = msg.get("content", "")
            
            # 处理多模态内容
            if isinstance(content, list):
                # 智谱支持多模态，保持OpenAI格式
                zhipu_msg["content"] = content
            else:
                zhipu_msg["content"] = str(content)
            
            zhipu_messages.append(zhipu_msg)
        
        return zhipu_messages
    
    async def chat_stream(
        self, 
        messages: List[Dict[str, Any]], 
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式聊天完成"""
        try:
            # 转换消息格式
            zhipu_messages = self._convert_openai_to_zhipu_messages(messages)
            
            # 准备请求数据
            request_data = {
                "model": self.model_id,
                "messages": zhipu_messages,
                "stream": True,
                "temperature": kwargs.get("temperature", 0.7),
            }
            
            # 添加max_tokens
            if "max_tokens" in kwargs and kwargs["max_tokens"]:
                request_data["max_tokens"] = kwargs["max_tokens"]
            
            # 准备请求头
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            
            # 发起流式请求
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream(
                    "POST",
                    self.endpoint,
                    json=request_data,
                    headers=headers
                ) as response:
                    if response.status_code != 200:
                        yield f"错误: HTTP {response.status_code} - {response.text}"
                        return
                    
                    async for line in response.aiter_lines():
                        if line.strip():
                            # 智谱返回的是SSE格式：data: {...}
                            if line.startswith("data: "):
                                data_str = line[6:]  # 去掉"data: "前缀
                                if data_str.strip() == "[DONE]":
                                    break
                                try:
                                    chunk_data = json.loads(data_str)
                                    if "choices" in chunk_data and chunk_data["choices"]:
                                        delta = chunk_data["choices"][0].get("delta", {})
                                        if "content" in delta and delta["content"]:
                                            yield delta["content"]
                                except json.JSONDecodeError:
                                    continue
                                
        except Exception as e:
            yield f"错误: {str(e)}"
    
    async def chat_completion(
        self, 
        messages: List[Dict[str, Any]], 
        **kwargs
    ) -> Dict[str, Any]:
        """一次性聊天完成"""
        try:
            # 转换消息格式
            zhipu_messages = self._convert_openai_to_zhipu_messages(messages)
            
            # 准备请求数据
            request_data = {
                "model": self.model_id,
                "messages": zhipu_messages,
                "temperature": kwargs.get("temperature", 0.7),
            }
            
            # 添加max_tokens
            if "max_tokens" in kwargs and kwargs["max_tokens"]:
                request_data["max_tokens"] = kwargs["max_tokens"]
            
            # 准备请求头
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            
            # 发起请求
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.endpoint,
                    json=request_data,
                    headers=headers
                )
                
                if response.status_code != 200:
                    raise Exception(f"HTTP {response.status_code}: {response.text}")
                
                zhipu_response = response.json()
                
                # 智谱返回格式已经是OpenAI兼容的
                return zhipu_response
                
        except Exception as e:
            raise Exception(f"智谱AI API调用失败: {str(e)}")
    
    def supports_vision(self) -> bool:
        """是否支持视觉输入"""
        return self._supports_vision
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            # 发送简单的测试请求
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            
            test_data = {
                "model": self.model_id,
                "messages": [{"role": "user", "content": "test"}],
                "max_tokens": 1
            }
            
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.post(
                    self.endpoint,
                    json=test_data,
                    headers=headers
                )
                return response.status_code == 200
        except:
            return False