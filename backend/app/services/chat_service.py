"""
聊天服务
"""

from typing import AsyncGenerator, Dict, Any, Optional, List
from app.services.document_processor_service import DocumentProcessorService
from app.services.provider_service import ProviderService
from app.services.session_service import SessionService
from tools.llm.client_factory import LLMClientFactory
from tools.llm.base_client import BaseModelClient
import tiktoken


class ServiceException(Exception):
    """服务层通用异常"""
    pass


class ChatService:
    """聊天服务"""
    
    def __init__(
        self,
        document_processor_service: DocumentProcessorService,
        provider_service: ProviderService,
        session_service: Optional[SessionService] = None
    ):
        self.document_processor_service = document_processor_service
        self.provider_service = provider_service
        self.session_service = session_service
        self.client_factory = LLMClientFactory()
    
    async def query_with_context(
        self,
        question: str,
        processed_doc_id: Optional[str] = None,
        model_config: Optional[Dict[str, Any]] = None,
        session_id: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        基于文档上下文进行对话查询
        
        Args:
            question: 用户问题
            processed_doc_id: 处理后文档ID (可选)
            model_config: 模型配置（可选，不提供则使用活动模型）
            session_id: 会话ID（可选，用于会话记忆和文档关联）
        
        Yields:
            str: 流式响应文本片段
        
        Raises:
            ValueError: 文档不存在、模型未激活等错误
        """
        try:
            # 1. 确定文档ID
            doc_id = processed_doc_id
            if not doc_id and session_id and self.session_service:
                session = await self.session_service.get_session(session_id)
                if session and session.document and "processed_doc_id" in session.document:
                    doc_id = session.document["processed_doc_id"]

            if not doc_id:
                yield "错误：无法确定要查询的文档。请提供文档ID或有效的会话ID。"
                return

            # 2. 获取文档内容
            doc_payload = await self.document_processor_service.get_document_payload(doc_id)
            if not doc_payload:
                yield "错误：文档不存在或无法访问"
                return
            
            # 3. 获取模型客户端
            if model_config:
                # 使用指定的模型配置
                if not self.client_factory.validate_config(model_config):
                    yield "错误：无效的模型配置"
                    return
                client = self.client_factory.create_client(model_config)
            else:
                # 使用活动模型
                client_config = await self.provider_service.create_model_client_snapshot()
                if not client_config:
                    yield "错误：没有激活的模型"
                    return
                client = self.client_factory.create_client(client_config)
            
            # 4. 构建消息上下文
            messages = await self._build_messages(
                doc_payload, 
                question, 
                session_id
            )
            
            # 5. 调用LLM进行对话
            response_content = ""
            async for chunk in client.chat_stream(messages):
                response_content += chunk
                yield chunk
            
            # 6. 如果有会话ID，保存对话记录
            if session_id and self.session_service:
                await self.session_service.add_message(session_id, "user", question)
                await self.session_service.add_message(session_id, "assistant", response_content)
                
        except Exception as e:
            yield f"错误：{str(e)}"
    
    async def _build_messages(
        self,
        doc_payload: Dict[str, Any],
        question: str,
        session_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        构建对话消息 - 重构版
        
        Args:
            doc_payload: 文档载荷
            question: 用户问题
            session_id: 会话ID（可选）
        
        Returns:
            OpenAI格式的消息列表
        """
        strategy = doc_payload["strategy"]
        content = doc_payload["content"]
        metadata = doc_payload["metadata"]
        
        messages = []
        
        # 1. 系统提示词
        system_prompt = self._build_system_prompt(strategy, metadata)
        messages.append({
            "role": "system",
            "content": system_prompt
        })
        
        # 2. 会话历史（如果有）- 提前处理，放在用户提问之前
        if session_id and self.session_service:
            try:
                # 获取会话上下文，但不包含当前问题
                context_messages = await self.session_service.build_conversation_context(
                    session_id, 
                    question,
                    limit_tokens=4000  # 预留token空间
                )
                
                # 过滤掉最后一条用户消息（就是当前问题）
                if context_messages and context_messages[-1]["role"] == "user":
                    context_messages = context_messages[:-1]
                
                messages.extend(context_messages)
                
            except Exception:
                pass
        
        # 3. 构建当前轮次的用户消息（正确区分vision和text）
        if strategy == "vision":
            # Vision策略: 构建一个包含文本和图像的多部分内容列表
            user_content = [
                {"type": "text", "text": question}
            ]
            if isinstance(content, list):
                # 假设content是符合预期的图像列表
                user_content.extend(content)
            
            messages.append({"role": "user", "content": user_content})
        else:
            # 所有文本策略: 将文档内容和问题合并为单个字符串
            # 这是最健壮、最通用的方式，将上下文和问题清晰地呈现给模型
            context_prompt = (
                f"请基于以下文档内容回答问题。\n\n"
                f"--- 文档（来源：{metadata.get('original_filename', '未知')}）开始 ---\n"
                f"{content}\n"
                f"--- 文档结束 ---\n\n"
                f"问题: {question}"
            )
            messages.append({
                "role": "user",
                "content": context_prompt
            })
            
        return messages

    # ========== 新增：转发辅助能力 ==========
    def estimate_tokens_for_messages(self, messages: List["SessionMessage"], model_name: str = "gpt-3.5-turbo") -> int:
        """
        使用 tiktoken 估算多条消息的总 token 数
        Args:
            messages: SessionMessage 列表
            model_name: 模型名，用于选择编码器
        Returns:
            估算 token 数
        """
        try:
            try:
                encoding = tiktoken.encoding_for_model(model_name)
            except Exception:
                encoding = tiktoken.get_encoding("cl100k_base")

            total = 0
            # 依据 OpenAI chat 标准的简化开销：每条消息约 4 tokens，内容按编码长度计数
            for m in messages:
                content = m.content if hasattr(m, "content") else str(m.get("content", ""))
                total += 4  # per-message overhead
                total += len(encoding.encode(content))
                # role开销极小，忽略不计
            total += 2  # priming
            return total
        except Exception as e:
            # 失败时退化为字符近似
            approx = sum(len((m.content if hasattr(m, "content") else str(m.content if hasattr(m, "content") else ""))) // 3 for m in messages)
            return approx

    async def summarize_messages_for_forwarding(self, messages: List["SessionMessage"], source_session_title: str) -> str:
        """
        使用当前激活模型对多条消息生成可转发的摘要文本
        """
        try:
            # 构造提示
            joined = []
            for m in messages:
                role = m.role if hasattr(m, "role") else m.get("role", "user")
                content = m.content if hasattr(m, "content") else m.get("content", "")
                prefix = "用户" if role == "user" else ("助手" if role == "assistant" else "系统")
                joined.append(f"[{prefix}] {content}")
            history_text = "\n".join(joined)

            system_prompt = (
                "你是一个精炼的对话整理助手。给你一段来自某个会话的对话片段，请：\n"
                "1) 忠实提炼关键问题和结论；2) 去除无效往返；3) 保留必要术语与结论；4) 便于后续继续提问。\n"
                f"来源会话：《{source_session_title}》。输出为一段自然段中文摘要。"
            )
            user_prompt = f"以下是对话片段：\n---\n{history_text}\n---\n请输出摘要。"

            # 获取模型客户端
            client_config = await self.provider_service.create_model_client_snapshot()
            if not client_config:
                raise ServiceException("没有激活的模型")
            client = self.client_factory.create_client(client_config)

            resp = await client.chat_completion([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ])

            choices = resp.get("choices") or []
            if choices:
                return choices[0]["message"]["content"] or ""
            return ""
        except ServiceException:
            raise
        except Exception as e:
            raise ServiceException(f"摘要生成失败: {e}")
    
    def _build_system_prompt(self, strategy: str, metadata: Dict[str, Any]) -> str:
        """
        构建系统提示词
        
        Args:
            strategy: 处理策略
            metadata: 文档元数据
        
        Returns:
            系统提示词
        """
        base_prompt = """你是一个专业的文档分析助手。请基于提供的文档内容回答用户的问题。

                要求：
                1. 答案要准确、详细，基于文档内容
                2. 如果文档中没有相关信息，请明确说明
                3. 保持客观和专业的语气
                4. 可以适当总结和分析文档内容
            """
        
        if strategy == "vision":
            base_prompt += """
                5. 文档以图像形式提供，请仔细分析图像中的文字、图表、结构等内容
                6. 如果图像不清晰或无法识别，请说明
            """
        
        # 添加文档元数据信息
        if metadata:
            doc_info = []
            if "original_filename" in metadata:
                doc_info.append(f"文档名称：{metadata['original_filename']}")
            if "page_count" in metadata:
                doc_info.append(f"页数：{metadata['page_count']}")
            if "character_count" in metadata:
                doc_info.append(f"字符数：{metadata['character_count']}")
            
            if doc_info:
                base_prompt += f"\n\n文档信息：{' | '.join(doc_info)}"
        
        return base_prompt
    
    async def test_model_connection(self) -> Dict[str, Any]:
        """
        测试当前活动模型的连接
        
        Returns:
            测试结果
        """
        try:
            client_config = await self.provider_service.create_model_client_snapshot()
            if not client_config:
                return {
                    "success": False,
                    "error": "没有激活的模型"
                }
            
            client = self.client_factory.create_client(client_config)
            health = await client.health_check()
            
            return {
                "success": health,
                "model_info": client.get_model_info(),
                "message": "连接成功" if health else "连接失败"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

if __name__ == '__main__':
    import asyncio
    import os

    # --- 依赖导入 ---
    # 这一次，我们将使用真实的DocumentProcessorService
    try:
        from document_processor_service import DocumentProcessorService
    except ImportError:
        # 兼容从backend目录运行 -m 的情况
        from app.services.document_processor_service import DocumentProcessorService

    # --- 模拟部分依赖 ---
    # 我们只模拟数据库交互（Repository），以便测试核心服务逻辑而无需真实的数据库连接。
    class MockRepository:
        """一个通用的模拟仓库，用于处理数据库操作的占位符。"""
        def __init__(self, name: str):
            self._name = name
            self._storage = {}
        
        async def save(self, item):
            print(f"[Mock {self._name}] 保存对象 (ID: {item.id})")
            self._storage[item.id] = item
            return item

        async def find_by_id(self, item_id: str):
            print(f"[Mock {self._name}] 查找对象 (ID: {item_id})")
            return self._storage.get(item_id)
            
    class MockProviderService:
        async def create_model_client_snapshot(self) -> Dict[str, Any]:
            print("[Mock] ProviderService: 创建模型客户端快照")
            return {
                "type": "ollama",
                "model_id": "qwen2.5vl:7b",
                "endpoint": "http://localhost:11434",
                "timeout": 120.0
            }

    class MockSessionService:
        def __init__(self):
            self.history = []
        async def build_conversation_context(self, session_id, question, limit_tokens):
            return self.history
        async def add_message(self, session_id, role, content):
            self.history.append({"role": role, "content": content})


    async def main():
        """测试ChatService与DocumentProcessorService集成的主函数"""
        print("--- 服务集成测试 (ChatService + DocumentProcessorService) ---")

        # 1. 初始化服务和模拟依赖
        mock_processed_doc_repo = MockRepository("ProcessedDocRepo")
        mock_file_repo = MockRepository("FileRepo")
        mock_provider_service = MockProviderService()
        mock_session_service = MockSessionService()

        # 使用真实的DocumentProcessorService和模拟的仓库
        real_doc_service = DocumentProcessorService(
            processed_doc_repo=mock_processed_doc_repo,
            file_repo=mock_file_repo
        )
        
        chat_service = ChatService(
            document_processor_service=real_doc_service, # 注入真实的服务
            provider_service=mock_provider_service,
            session_service=mock_session_service
        )
        
        # 2. 准备测试文件
        PDF_PATH = r"E:\PycharmProject\PDFReader\uploads\5d8f3d0f-c6f2-4252-8cf3-aef159a14a20.pdf"
        if not os.path.exists(PDF_PATH):
            print(f"\n错误: 测试PDF文件不存在: {PDF_PATH}")
            return
        
        print(f"\n将使用PDF文件进行测试: {PDF_PATH}")
        
        # 3. 循环测试：选择策略 -> 处理PDF -> 对话
        available_strategies = real_doc_service.get_available_strategies()
        strategy_list = list(available_strategies.items())

        while True:
            print("\n" + "="*60)
            print("请选择一个PDF处理策略来进行端到端测试:")
            for i, (name, desc) in enumerate(strategy_list):
                print(f"  {i+1}. {name}: {desc}")
            
            choice = input(f"请输入策略编号或名称 (输入 'q' 退出): ").strip()

            if choice.lower() == 'q':
                break

            selected_strategy_name = ""
            if choice.isdigit() and 1 <= int(choice) <= len(strategy_list):
                selected_strategy_name = strategy_list[int(choice) - 1][0]
            elif choice in available_strategies:
                selected_strategy_name = choice
            else:
                print("无效输入，请重新选择。")
                continue

            # --- 集成测试核心流程 ---
            processed_doc = None
            cleanup_path = None
            try:
                # 3.1 使用真实服务处理PDF
                print(f"\n--- 步骤1: 使用 '{selected_strategy_name}' 策略处理PDF... ---")
                processed_doc = await real_doc_service.process_document_by_path(
                    PDF_PATH, 
                    strategy_name=selected_strategy_name
                )
                await mock_processed_doc_repo.save(processed_doc)
                cleanup_path = processed_doc.processed_path
                print(f"PDF处理成功! 文档ID: {processed_doc.id}")

                # 3.2 (调试步骤) 检查将要发送的消息内容
                print(f"\n--- 步骤2a (调试): 检查将要发送给模型的最终消息... ---")
                user_question = "请根据你刚刚处理的文档内容，总结一下它的核心内容。"
                debug_payload = await real_doc_service.get_document_payload(processed_doc.id)
                
                if debug_payload and debug_payload.get("content"):
                    # print(f"  - 文档内容预览 (前200字符): {str(debug_payload['content'])[:200]}")
                    # 调用内部方法以检查其输出
                    messages_to_send = await chat_service._build_messages(
                        debug_payload, user_question, "integration-test-session"
                    )
                    # # 打印消息结构，以便我们能看到发送前的完整内容
                    # print("  - 将构建的消息列表结构:")
                    # import pprint
                    # pprint.pprint(messages_to_send)
                else:
                    print("  - 错误: 无法获取用于调试的文档内容！")
                
                # 3.3 使用处理结果进行对话
                print(f"\n--- 步骤2b: 基于处理后的文档内容进行对话... ---")
                print(f"发送问题: {user_question}")
                print("模型回复 (流式):")
                
                full_response = ""
                async for chunk in chat_service.query_with_context(
                    question=user_question,
                    processed_doc_id=processed_doc.id, # 使用真实的ID
                    session_id="integration-test-session"
                ):
                    print(chunk, end="", flush=True)
                    full_response += chunk
                print("\n--- 对话结束 ---\n")

            except Exception as e:
                print(f"\n--- 测试流程失败 ---")
                import traceback
                traceback.print_exc()
            finally:
                # 3.3 清理本次测试生成的文件
                if cleanup_path and os.path.exists(cleanup_path):
                    os.remove(cleanup_path)
                    print(f"已清理临时文件: {cleanup_path}")
        
        print("\n" + "="*60)
        print("所有测试已完成。")

    # 运行异步主函数
    asyncio.run(main())