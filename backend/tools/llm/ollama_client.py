"""
Ollama客户端实现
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
import asyncio


class OllamaClient(BaseModelClient):
    """Ollama API客户端"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        
        # Ollama默认端点
        if not self.endpoint:
            self.endpoint = "http://localhost:11434"
        
        # 确保 endpoint 以正确的格式结束（不以 /api 结尾）
        if self.endpoint.endswith('/api'):
            self.endpoint = self.endpoint[:-4]
        elif self.endpoint.endswith('/api/'):
            self.endpoint = self.endpoint[:-5]
        
        # 确保没有尾随斜杠
        self.endpoint = self.endpoint.rstrip('/')
        
        # 检查是否是多模态模型
        self._supports_vision = any(
            vision_keyword in self.model_id.lower() 
            for vision_keyword in ["vision", "llava", "bakllava"]
        )
    
    def _convert_openai_to_ollama_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """将OpenAI格式消息转换为Ollama格式"""
        ollama_messages = []
        
        for msg in messages:
            ollama_msg = {
                "role": msg["role"],
                "content": ""
            }
            
            content = msg.get("content", "")
            
            # 处理多模态内容
            if isinstance(content, list):
                text_parts = []
                images = []
                
                for part in content:
                    if part.get("type") == "text":
                        text_parts.append(part.get("text", ""))
                    elif part.get("type") == "image_url":
                        # 提取base64图像数据
                        image_url = part.get("image_url", {}).get("url", "")
                        if image_url.startswith("data:image"):
                            # 去掉data:image/jpeg;base64,前缀
                            base64_data = image_url.split(",", 1)[1] if "," in image_url else image_url
                            images.append(base64_data)
                
                ollama_msg["content"] = " ".join(text_parts)
                if images:
                    ollama_msg["images"] = images
            else:
                ollama_msg["content"] = str(content)
            
            ollama_messages.append(ollama_msg)
        
        return ollama_messages
    
    async def chat_stream(
        self, 
        messages: List[Dict[str, Any]], 
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """流式聊天完成"""
        try:
            # 转换消息格式
            ollama_messages = self._convert_openai_to_ollama_messages(messages)
            
            # 准备请求数据
            request_data = {
                "model": self.model_id,
                "messages": ollama_messages,
                "stream": True,
                "options": {
                    "temperature": kwargs.get("temperature", 0.7),
                }
            }
            
            # 添加num_predict（相当于max_tokens）
            if "max_tokens" in kwargs and kwargs["max_tokens"]:
                request_data["options"]["num_predict"] = kwargs["max_tokens"]
            
            # 发起流式请求
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                async with client.stream(
                    "POST",
                    f"{self.endpoint}/api/chat",
                    json=request_data,
                    headers={"Content-Type": "application/json"}
                ) as response:
                    if response.status_code != 200:
                        yield f"错误: HTTP {response.status_code}"
                        return
                    
                    async for line in response.aiter_lines():
                        if line.strip():
                            try:
                                chunk_data = json.loads(line)
                                if "message" in chunk_data and "content" in chunk_data["message"]:
                                    yield chunk_data["message"]["content"]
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
            ollama_messages = self._convert_openai_to_ollama_messages(messages)
            
            # 准备请求数据
            request_data = {
                "model": self.model_id,
                "messages": ollama_messages,
                "stream": False,
                "options": {
                    "temperature": kwargs.get("temperature", 0.7),
                }
            }
            
            # 添加num_predict（相当于max_tokens）
            if "max_tokens" in kwargs and kwargs["max_tokens"]:
                request_data["options"]["num_predict"] = kwargs["max_tokens"]
            
            # 发起请求
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.endpoint}/api/chat",
                    json=request_data,
                    headers={"Content-Type": "application/json"}
                )
                
                if response.status_code != 200:
                    raise Exception(f"HTTP {response.status_code}: {response.text}")
                
                ollama_response = response.json()
                
                # 转换为OpenAI格式响应
                return {
                    "id": f"ollama-{ollama_response.get('created_at', '')}",
                    "object": "chat.completion",
                    "created": ollama_response.get("created_at", ""),
                    "model": self.model_id,
                    "choices": [
                        {
                            "index": 0,
                            "message": {
                                "role": "assistant",
                                "content": ollama_response.get("message", {}).get("content", "")
                            },
                            "finish_reason": "stop" if ollama_response.get("done") else "length"
                        }
                    ],
                    "usage": {
                        "prompt_tokens": ollama_response.get("prompt_eval_count", 0),
                        "completion_tokens": ollama_response.get("eval_count", 0),
                        "total_tokens": ollama_response.get("prompt_eval_count", 0) + ollama_response.get("eval_count", 0)
                    }
                }
                
        except Exception as e:
            raise Exception(f"Ollama API调用失败: {str(e)}")
    
    def supports_vision(self) -> bool:
        """是否支持视觉输入"""
        return self._supports_vision
    
    async def health_check(self) -> bool:
        """健康检查"""
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                response = await client.get(f"{self.endpoint}/api/tags")
                return response.status_code == 200
        except:
            return False

if __name__ == '__main__':
    import asyncio
    import pprint
    import sys
    import os

    # --- 为了能直接运行此脚本，需要调整Python的模块搜索路径 ---
    # 将 'tools' 目录添加到搜索路径，以便能找到 'pdf' 模块
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    try:
        from pdf.processor import PDFProcessor
    except ImportError as e:
        print(f"无法导入PDFProcessor: {e}")
        PDFProcessor = None

    async def main():
        """交互式测试Ollama客户端的主函数"""

        print("--- OllamaClient 测试 ---")
        
        # 1. 健康检查
        # 使用一个临时的客户端配置进行健康检查
        health_check_client = OllamaClient({"model_id": "dummy"})
        print(f"\n1. 检查Ollama服务状态 ({health_check_client.endpoint})...")
        if not await health_check_client.health_check():
            print("错误:无法连接到Ollama服务。请确保Ollama正在运行。")
            return
        print("Ollama服务连接正常。")

        # 2. 选择模型 (用户必须输入)
        test_model_id = ""
        while not test_model_id:
            test_model_id = input("\n请输入您要测试的Ollama模型名称 (例如: llama3, qwen2, llava): ").strip()
            if not test_model_id:
                print("模型名称不能为空，请重新输入。")
        
        client_config = {
            "model_id": test_model_id,
            "timeout": 120.0,
        }
        client = OllamaClient(client_config)
        print(f"将使用模型: '{client.model_id}'")

        # 默认的PDF文件路径
        default_pdf_path = r"E:\PycharmProject\PDFReader\uploads\5d8f3d0f-c6f2-4252-8cf3-aef159a14a20.pdf"

        # 3. 简单Prompt测试
        print("\n" + "="*50)
        print("3. 执行简单Prompt测试...")
        simple_messages = [{"role": "user", "content": "你好，介绍一下你自己。请用中文回答。"}]
        print(f"发送消息: {simple_messages[0]['content']}")
        print("\n模型回复 (流式):")
        try:
            async for chunk in client.chat_stream(simple_messages):
                print(chunk, end="", flush=True)
            print("\n\n简单Prompt测试完成。")
        except Exception as e:
            print(f"\n错误: {e}")

        # 4. 带PDF上下文的Prompt测试
        print("\n" + "="*50)
        print("4. 执行PDF增强Prompt测试...")
        
        if not PDFProcessor or not os.path.exists(default_pdf_path):
            print("错误：PDFProcessor无法使用或默认PDF文件不存在，跳过此测试。")
            return

        processor = PDFProcessor()
        strategy_list = list(processor.get_available_strategies().items())

        while True:
            # 4.1 选择PDF处理策略
            print("\n" + "-"*40)
            print("请选择一个PDF处理策略:")
            for i, (name, desc) in enumerate(strategy_list):
                print(f"  {i+1}. {name}: {desc}")
            
            choice = input(f"请输入策略编号或名称 (输入 'q' 退出): ").strip()

            if choice.lower() == 'q':
                break

            selected_strategy_name = ""
            if choice.isdigit() and 1 <= int(choice) <= len(strategy_list):
                selected_strategy_name = strategy_list[int(choice) - 1][0]
            elif choice in dict(strategy_list):
                selected_strategy_name = choice
            else:
                print("无效输入，请重新选择。")
                continue

            # 4.2 处理PDF
            print(f"\n正在使用 '{selected_strategy_name}' 策略处理PDF...")
            pdf_result = await processor.process_pdf(default_pdf_path, {"strategy_name": selected_strategy_name})
            if not pdf_result.get("success"):
                print(f"PDF处理失败: {pdf_result.get('error')}")
                continue
            
            # 4.3 构建Prompt并请求
            rag_messages = []
            user_question = ""
            pdf_content = pdf_result.get("content", "")

            if selected_strategy_name == "vision":
                if not client.supports_vision():
                    print(f"警告: 您选择的模型 '{client.model_id}' 可能不支持视觉输入。")
                user_question = "请详细描述这张图片里的内容。"
                # 构建多模态消息 (文本 + 第一页图像)
                message_content = [{"type": "text", "text": user_question}]
                if isinstance(pdf_content, list) and pdf_content:
                    message_content.append(pdf_content[0]) 
                rag_messages = [{"role": "user", "content": message_content}]
            else:
                print(f"PDF处理成功，提取了 {len(pdf_content)} 个字符。")
                user_question = "请根据以上内容，用三句话总结这篇文档的核心思想。"
                context_prompt = (
                    f"这是一份从PDF文档中提取的文本内容：\n--- 开始 ---\n"
                    f"{pdf_content[:4000]}\n--- 结束 ---\n\n"
                    f"问题: {user_question}"
                )
                rag_messages = [{"role": "user", "content": context_prompt}]

            print(f"\n向模型发送带上下文的问题: {user_question}")
            print("\n模型回复 (流式):")
            try:
                async for chunk in client.chat_stream(rag_messages):
                    print(chunk, end="", flush=True)
                print("\n\nPDF增强Prompt测试完成。")
            except Exception as e:
                print(f"\n错误: {e}")
        
        print("\n" + "="*50)
        print("所有测试已完成。")

    # 运行异步主函数
    asyncio.run(main())