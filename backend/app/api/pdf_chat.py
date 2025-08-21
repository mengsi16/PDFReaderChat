"""
PDF聊天API - 端到端PDF处理和对话
"""

import os
import uuid
from typing import Optional, Dict, Any
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from app.core.dependencies import (
    get_document_processor_service,
    get_chat_service,
    get_strategy_manager,
    get_file_repository
)
from app.services.document_processor_service import DocumentProcessorService
from app.services.chat_service import ChatService
from app.services.strategy_manager import StrategyManager
from app.repositories.interfaces import IFileRepository
from app.models.database_models import File as FileModel
from app.core.config import get_settings

router = APIRouter()
settings = get_settings()


class PDFChatUploadResponse(BaseModel):
    """PDF聊天上传响应模型"""
    file_id: str
    filename: str
    original_title: str
    file_size: int
    upload_time: str
    strategy_saved: bool
    message: str


class PDFChatRequest(BaseModel):
    """PDF聊天请求模型"""
    file_id: str
    message: str
    processing_strategy: Optional[str] = None
    strategy_config: Optional[Dict[str, Any]] = None
    session_id: Optional[str] = None


@router.post("/pdf-chat/upload", response_model=PDFChatUploadResponse)
async def upload_pdf_for_chat(
    file: UploadFile = File(...),
    strategy_name: str = "default",
    strategy_config: Optional[str] = None,  # JSON字符串
    file_repo: IFileRepository = Depends(get_file_repository),
    strategy_manager: StrategyManager = Depends(get_strategy_manager)
):
    """
    上传PDF文件并保存处理策略（PDF聊天第一步）
    
    Args:
        file: 上传的PDF文件
        strategy_name: 处理策略名称
        strategy_config: 策略配置（JSON字符串）
        file_repo: 文件Repository
        strategy_manager: 策略管理器
    
    Returns:
        上传结果和文件ID
    """
    try:
        # 验证文件类型
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="仅支持PDF文件")
        
        # 验证文件大小（50MB限制）
        content = await file.read()
        if len(content) > 50 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="文件大小不能超过50MB")
        
        # 生成文件ID和保存路径
        file_id = str(uuid.uuid4())
        file_extension = os.path.splitext(file.filename)[1]
        
        # 确保上传目录存在
        upload_dir = Path(settings.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = upload_dir / f"{file_id}{file_extension}"
        
        # 保存文件
        with open(file_path, "wb") as f:
            f.write(content)
        
        # 创建文件记录
        file_record = FileModel(
            id=file_id,
            filename=file.filename,
            original_title=os.path.splitext(file.filename)[0],
            file_size=len(content)
        )
        
        # 保存到数据库
        saved_file = await file_repo.save(file_record)
        
        # 解析并保存策略配置
        config = {}
        if strategy_config:
            import json
            try:
                config = json.loads(strategy_config)
            except json.JSONDecodeError:
                raise HTTPException(status_code=400, detail="策略配置JSON格式错误")
        
        # 构建完整策略配置
        strategy_config_dict = {
            "strategy_name": strategy_name,
            **config
        }
        
        # 保存策略
        await strategy_manager.save_file_strategy(file_id, strategy_config_dict)
        
        return PDFChatUploadResponse(
            file_id=saved_file.id,
            filename=saved_file.filename,
            original_title=saved_file.original_title,
            file_size=saved_file.file_size,
            upload_time=saved_file.upload_time.isoformat(),
            strategy_saved=True,
            message="PDF文件上传成功，策略已保存"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF上传失败: {str(e)}")


@router.post("/pdf-chat")
async def pdf_chat(
    request: PDFChatRequest,
    doc_service: DocumentProcessorService = Depends(get_document_processor_service),
    chat_service: ChatService = Depends(get_chat_service),
    strategy_manager: StrategyManager = Depends(get_strategy_manager),
    file_repo: IFileRepository = Depends(get_file_repository)
):
    """
    PDF聊天主接口（处理文档并进行对话）
    
    Args:
        request: 聊天请求
        doc_service: 文档处理服务
        chat_service: 聊天服务
        strategy_manager: 策略管理器
        file_repo: 文件Repository
    
    Returns:
        流式聊天响应
    """
    try:
        # 1. 验证文件存在
        file_record = await file_repo.find_by_id(request.file_id)
        if not file_record:
            raise HTTPException(status_code=404, detail="文件不存在")
        
        # 2. 解析策略优先级：请求策略 > 文件策略 > 默认策略
        file_strategy = await strategy_manager.get_file_strategy(request.file_id)
        final_strategy = strategy_manager.resolve_strategy_priority(
            request.processing_strategy,
            file_strategy,
            "default"
        )
        
        # 如果请求中有策略配置，合并到最终策略中
        if request.strategy_config:
            final_strategy.update(request.strategy_config)
        
        # 3. 构建文件路径
        file_extension = os.path.splitext(file_record.filename)[1]
        file_path = os.path.join(settings.upload_dir, f"{request.file_id}{file_extension}")
        
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="文件不存在于存储中")
        
        # 4. 处理文档（如果尚未处理或策略发生变化）
        processed_doc = None
        
        # 查找现有的处理结果
        existing_docs = await doc_service.processed_doc_repo.find_by_file_id(request.file_id)
        strategy_name = final_strategy.get("strategy_name", "default")
        
        # 查找匹配策略的处理结果
        for doc in existing_docs:
            if doc.processing_strategy == strategy_name:
                processed_doc = doc
                break
        
        # 如果没有找到匹配的处理结果，重新处理
        if not processed_doc:
            processed_doc = await doc_service.process_document_by_path(
                file_path,
                strategy_name,
                final_strategy
            )
            # 设置文件ID关联
            processed_doc.file_id = request.file_id
            processed_doc.original_filename = file_record.filename
            processed_doc = await doc_service.processed_doc_repo.save(processed_doc)
        
        # 5. 进行聊天
        async def generate_chat_response():
            async for chunk in chat_service.query_with_context(
                question=request.message,
                processed_doc_id=processed_doc.id,
                session_id=request.session_id
            ):
                yield chunk
        
        return StreamingResponse(
            generate_chat_response(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
                "X-Processed-Doc-Id": processed_doc.id,
                "X-File-Id": request.file_id,
                "X-Strategy": strategy_name
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF聊天失败: {str(e)}")


@router.get("/pdf-chat/files/{file_id}/info")
async def get_pdf_chat_file_info(
    file_id: str,
    file_repo: IFileRepository = Depends(get_file_repository),
    strategy_manager: StrategyManager = Depends(get_strategy_manager),
    doc_service: DocumentProcessorService = Depends(get_document_processor_service)
):
    """
    获取PDF聊天文件的详细信息
    
    Args:
        file_id: 文件ID
        file_repo: 文件Repository
        strategy_manager: 策略管理器
        doc_service: 文档处理服务
    
    Returns:
        文件详细信息
    """
    try:
        # 获取文件信息
        file_record = await file_repo.find_by_id(file_id)
        if not file_record:
            raise HTTPException(status_code=404, detail="文件不存在")
        
        # 获取策略配置
        file_strategy = await strategy_manager.get_file_strategy(file_id)
        
        # 获取处理后的文档
        processed_docs = await doc_service.processed_doc_repo.find_by_file_id(file_id)
        
        return {
            "success": True,
            "file": {
                "file_id": file_record.id,
                "filename": file_record.filename,
                "original_title": file_record.original_title,
                "file_size": file_record.file_size,
                "upload_time": file_record.upload_time.isoformat()
            },
            "strategy": file_strategy,
            "processed_documents": [
                {
                    "doc_id": doc.id,
                    "strategy": doc.processing_strategy,
                    "character_count": doc.character_count,
                    "created_at": doc.created_at.isoformat()
                }
                for doc in processed_docs
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文件信息失败: {str(e)}")


@router.get("/pdf-chat/files")
async def list_pdf_chat_files(
    file_repo: IFileRepository = Depends(get_file_repository)
):
    """
    列出所有PDF聊天文件
    
    Args:
        file_repo: 文件Repository
    
    Returns:
        文件列表
    """
    try:
        files = await file_repo.find_all()
        
        return {
            "success": True,
            "files": [
                {
                    "file_id": f.id,
                    "filename": f.filename,
                    "original_title": f.original_title,
                    "file_size": f.file_size,
                    "upload_time": f.upload_time.isoformat()
                }
                for f in files
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文件列表失败: {str(e)}")


if __name__ == '__main__':
    import requests
    import os
    import time
    import json

    # 假设FastAPI服务器正在此地址运行
    # 如果你的API有前缀（比如/api/v1），请相应地修改
    BASE_URL = "http://127.0.0.1:8000"
    API_PREFIX = "/api/v1"  # 根据你的main.py中的设置，可能需要调整

    def create_dummy_pdf(filename="dummy_test.pdf"):
        """创建一个用于测试的、带.pdf后缀的虚拟文件。"""
        content = "This is a test PDF file for the PDF-Chat API. It contains simple text about Python programming."
        with open(filename, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"创建虚拟文件: {filename}")
        return filename

    def test_pdf_chat_flow():
        """运行PDF聊天流程的端到端测试。"""
        pdf_filename = create_dummy_pdf()
        file_id = None

        try:
            # === 1. 测试文件上传 ===
            print("\n--- 步骤 1: 测试PDF上传 ---")
            # 注意: 这里的URL路径是 /pdf-chat/upload，没有额外的API前缀
            # 如果你在main.py中为这个router加了前缀，就需要加上
            upload_url = f"{BASE_URL}{API_PREFIX}/pdf-chat/upload"
            files = {'file': (pdf_filename, open(pdf_filename, 'rb'), 'application/pdf')}
            # FastAPI从查询参数接收 strategy_name 和 strategy_config
            params = {'strategy_name': 'default'}

            response = requests.post(upload_url, files=files, params=params)

            if response.status_code == 200:
                upload_data = response.json()
                file_id = upload_data.get("file_id")
                print("上传成功!")
                print(f"响应: {json.dumps(upload_data, indent=2)}")
            else:
                print(f"上传失败! 状态码: {response.status_code}, 响应: {response.text}")
                return

            # 等待一会，确保文件处理任务可以启动
            time.sleep(1)

            # === 2. 测试获取文件信息 ===
            print(f"\n--- 步骤 2: 获取文件 (ID: {file_id}) 的信息 ---")
            info_url = f"{BASE_URL}{API_PREFIX}/pdf-chat/files/{file_id}/info"
            response = requests.get(info_url)
            if response.status_code == 200:
                print("获取信息成功!")
                print(f"响应: {json.dumps(response.json(), indent=2)}")
            else:
                print(f"获取信息失败! 状态码: {response.status_code}, 响应: {response.text}")


            # === 3. 测试PDF聊天 ===
            if file_id:
                print("\n--- 步骤 3: 测试PDF聊天 ---")
                chat_url = f"{BASE_URL}{API_PREFIX}/pdf-chat"
                chat_payload = {
                    "file_id": file_id,
                    "message": "What is this document about?"
                }

                # 使用 stream=True 来处理流式响应
                with requests.post(chat_url, json=chat_payload, stream=True) as response:
                    if response.status_code == 200:
                        print("聊天流请求成功!")
                        print("模型回答: ", end="", flush=True)
                        for chunk in response.iter_content(chunk_size=1024, decode_unicode=True):
                            if chunk:
                                print(chunk, end="", flush=True)
                        print("\n聊天流结束。")
                    else:
                        print(f"聊天失败! 状态码: {response.status_code}")
                        print(f"错误响应: {response.text}")

        except requests.exceptions.ConnectionError as e:
            print(f"\n[错误] 连接失败。请确认后端服务正在 {BASE_URL} 运行。")
        except Exception as e:
            print(f"\n测试过程中发生意外错误: {e}")
        finally:
            # === 4. 清理 ===
            if os.path.exists(pdf_filename):
                os.remove(pdf_filename)
                print(f"\n清理虚拟文件: {pdf_filename}")

    # 运行测试
    test_pdf_chat_flow()