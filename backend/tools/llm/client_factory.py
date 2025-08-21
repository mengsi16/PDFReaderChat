"""
LLM客户端工厂
"""

from typing import Dict, Any
try:
    from .base_client import BaseModelClient
    from .openai_client import OpenAIClient
    from .ollama_client import OllamaClient
    from .zhipu_client import ZhipuClient
except ImportError:
    from base_client import BaseModelClient
    from openai_client import OpenAIClient
    from ollama_client import OllamaClient
    from zhipu_client import ZhipuClient


class LLMClientFactory:
    """LLM客户端工厂类"""
    
    # 客户端类型映射
    CLIENT_TYPES = {
        "openai": OpenAIClient,
        "ollama": OllamaClient, 
        "zhipu": ZhipuClient,
    }
    
    @classmethod
    def create_client(cls, config: Dict[str, Any]) -> BaseModelClient:
        """
        创建LLM客户端
        
        Args:
            config: 客户端配置
                - type: 客户端类型 (openai|ollama|zhipu)
                - endpoint: API端点
                - api_key: API密钥
                - model_id: 模型ID
                - timeout: 超时时间
                - 其他自定义参数
        
        Returns:
            BaseModelClient: 客户端实例
        
        Raises:
            ValueError: 不支持的客户端类型
        """
        client_type = config.get("type", "").lower()
        
        if client_type not in cls.CLIENT_TYPES:
            raise ValueError(
                f"不支持的客户端类型: {client_type}. "
                f"支持的类型: {list(cls.CLIENT_TYPES.keys())}"
            )
        
        client_class = cls.CLIENT_TYPES[client_type]
        return client_class(config)
    
    @classmethod
    def get_supported_types(cls) -> list[str]:
        """
        获取支持的客户端类型列表
        
        Returns:
            list[str]: 支持的类型列表
        """
        return list(cls.CLIENT_TYPES.keys())
    
    @classmethod
    def validate_config(cls, config: Dict[str, Any]) -> bool:
        """
        验证客户端配置
        
        Args:
            config: 客户端配置
        
        Returns:
            bool: 配置是否有效
        """
        required_fields = ["type", "model_id"]
        
        # 检查必需字段
        for field in required_fields:
            if field not in config:
                return False
        
        # 检查客户端类型
        if config["type"].lower() not in cls.CLIENT_TYPES:
            return False
        
        # 不同类型的特殊验证
        client_type = config["type"].lower()
        
        if client_type == "openai":
            # OpenAI需要api_key（除非是本地部署）
            if not config.get("api_key") and not config.get("endpoint"):
                return False
        
        elif client_type == "zhipu":
            # 智谱需要api_key
            if not config.get("api_key"):
                return False
        
        # ollama通常不需要api_key，只需要endpoint
        
        return True

if __name__ == '__main__':
    import asyncio
    import json
    import os
    import sys
    import pprint

    # --- 为了能直接运行此脚本，需要调整Python的模块搜索路径 ---
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    try:
        from pdf.processor import PDFProcessor
    except ImportError as e:
        print(f"无法导入PDFProcessor: {e}")
        PDFProcessor = None

    async def main():
        """交互式测试LLM客户端工厂的主函数"""
        print("--- LLMClientFactory 测试 ---")

        # 1. 准备客户端配置
        default_config = {
            "type": "ollama",
            "model_id": "qwen2.5vl:7b",
            "endpoint": "http://localhost:11434",
            "timeout": 120.0,
        }
        
        print("\n1. 准备客户端配置")
        print("这是一个配置示例 (JSON格式):")
        pprint.pprint(default_config)
        
        config_str = input("\n请输入您的配置，或按Enter键使用默认配置: ").strip()
        
        client_config = {}
        if not config_str:
            client_config = default_config
            print("使用默认配置。")
        else:
            try:
                client_config = json.loads(config_str)
                print("已加载您的自定义配置。")
            except json.JSONDecodeError:
                print("错误: 无效的JSON格式。将使用默认配置。")
                client_config = default_config
        
        # 2. 使用工厂创建客户端
        print(f"\n2. 正在使用工厂创建 '{client_config.get('type')}' 类型的客户端...")
        try:
            client = LLMClientFactory.create_client(client_config)
            print("客户端创建成功。")
        except Exception as e:
            print(f"错误: 客户端创建失败: {e}")
            return
            
        # 3. 健康检查
        print(f"\n3. 检查后端服务状态...")
        if not await client.health_check():
            print(f"错误:无法连接到 '{client_config.get('type')}' 服务。请检查您的配置和网络。")
            return
        print("服务连接正常。")

        # 4. 简单Prompt测试
        print("\n" + "="*50)
        print("4. 执行简单Prompt测试...")
        simple_messages = [{"role": "user", "content": "你好，介绍一下你自己。请用中文回答。"}]
        print(f"发送消息: {simple_messages[0]['content']}")
        print("\n模型回复 (流式):")
        try:
            full_response = ""
            error_occurred = False
            async for chunk in client.chat_stream(simple_messages):
                print(chunk, end="", flush=True)
                full_response += chunk
                # 检查流式响应中是否包含错误信息
                if "错误" in chunk or "Error" in chunk.lower() or "failed" in chunk.lower():
                    error_occurred = True
            
            if error_occurred:
                print("\n\n简单Prompt测试失败，后续测试将中止。")
                return # 中止执行

            if not full_response.strip():
                 print("\n模型没有返回任何内容。")
            print("\n\n简单Prompt测试完成。")
        except Exception as e:
            print(f"\n错误: {e}")
            print("\n\n简单Prompt测试因异常失败，后续测试将中止。")
            return

        # 5. 带PDF上下文的Prompt测试
        print("\n" + "="*50)
        print("5. 执行PDF增强Prompt测试...")
        
        default_pdf_path = r"E:\\PycharmProject\\PDFReader\\uploads\\5d8f3d0f-c6f2-4252-8cf3-aef159a14a20.pdf"
        
        if not PDFProcessor or not os.path.exists(default_pdf_path):
            print("错误：PDFProcessor无法使用或默认PDF文件不存在，跳过此测试。")
            print("\n" + "="*50)
            print("所有测试已完成。")
            return

        processor = PDFProcessor()
        strategy_list = list(processor.get_available_strategies().items())

        while True:
            # 5.1 选择PDF处理策略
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

            # 5.2 处理PDF
            print(f"\n正在使用 '{selected_strategy_name}' 策略处理PDF...")
            pdf_result = await processor.process_pdf(default_pdf_path, {"strategy_name": selected_strategy_name})
            if not pdf_result.get("success"):
                print(f"PDF处理失败: {pdf_result.get('error')}")
                continue
            
            # 5.3 构建Prompt并请求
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
                full_response_pdf = ""
                error_occurred_pdf = False
                async for chunk in client.chat_stream(rag_messages):
                    print(chunk, end="", flush=True)
                    full_response_pdf += chunk
                    if "错误" in chunk or "Error" in chunk.lower() or "failed" in chunk.lower():
                        error_occurred_pdf = True
                
                if error_occurred_pdf:
                    print("\n\nPDF增强Prompt测试失败。")
                else:
                    print("\n\nPDF增强Prompt测试完成。")
            except Exception as e:
                print(f"\n错误: {e}")
        
        print("\n" + "="*50)
        print("所有测试已完成。")

    asyncio.run(main())