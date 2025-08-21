"""
文档处理API
"""

from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from pydantic import BaseModel
from app.core.dependencies import get_document_processor_service
from app.services.document_processor_service import DocumentProcessorService

router = APIRouter()


class ProcessDocumentRequest(BaseModel):
    """文档处理请求模型"""
    file_path: str
    strategy_name: str = "default"
    strategy_config: Optional[Dict[str, Any]] = None


class ProcessDocumentResponse(BaseModel):
    """文档处理响应模型"""
    processed_doc_id: str
    original_filename: str
    character_count: int
    processing_strategy: str
    created_at: str
    message: str


@router.post("/documents/process", response_model=ProcessDocumentResponse)
async def process_document(
    file: UploadFile = File(...),
    strategy_name: str = "default",
    strategy_config: Optional[str] = None,  # JSON字符串
    doc_service: DocumentProcessorService = Depends(get_document_processor_service)
):
    """
    处理上传的文档
    
    Args:
        file: 上传的文件
        strategy_name: 处理策略名称
        strategy_config: 策略配置（JSON字符串）
        doc_service: 文档处理服务
    
    Returns:
        处理结果
    """
    try:
        # 解析策略配置
        config = None
        if strategy_config:
            import json
            try:
                config = json.loads(strategy_config)
            except json.JSONDecodeError:
                raise HTTPException(status_code=400, detail="策略配置JSON格式错误")
        
        # 处理文档
        processed_doc = await doc_service.process_document(
            file, 
            strategy_name, 
            config
        )
        
        return ProcessDocumentResponse(
            processed_doc_id=processed_doc.id,
            original_filename=processed_doc.original_filename,
            character_count=processed_doc.character_count,
            processing_strategy=processed_doc.processing_strategy,
            created_at=processed_doc.created_at.isoformat(),
            message="文档处理成功"
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文档处理失败: {str(e)}")


@router.post("/documents/process-by-path")
async def process_document_by_path(
    request: ProcessDocumentRequest,
    doc_service: DocumentProcessorService = Depends(get_document_processor_service)
):
    """
    通过文件路径处理文档
    
    Args:
        request: 处理请求
        doc_service: 文档处理服务
    
    Returns:
        处理结果
    """
    try:
        processed_doc = await doc_service.process_document_by_path(
            request.file_path,
            request.strategy_name,
            request.strategy_config
        )
        
        return {
            "success": True,
            "processed_doc_id": processed_doc.id,
            "original_filename": processed_doc.original_filename,
            "character_count": processed_doc.character_count,
            "processing_strategy": processed_doc.processing_strategy,
            "created_at": processed_doc.created_at.isoformat(),
            "message": "文档处理成功"
        }
        
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文档处理失败: {str(e)}")


@router.get("/documents/processed/{doc_id}")
async def get_processed_document(
    doc_id: str,
    doc_service: DocumentProcessorService = Depends(get_document_processor_service)
):
    """
    获取处理后的文档信息
    
    Args:
        doc_id: 文档ID
        doc_service: 文档处理服务
    
    Returns:
        文档信息
    """
    try:
        doc = await doc_service.get_processed_document(doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail="文档不存在")
        
        return {
            "success": True,
            "document": {
                "id": doc.id,
                "file_id": doc.file_id,
                "original_filename": doc.original_filename,
                "character_count": doc.character_count,
                "processing_strategy": doc.processing_strategy,
                "created_at": doc.created_at.isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文档失败: {str(e)}")


@router.get("/documents/processed/{doc_id}/payload")
async def get_document_payload(
    doc_id: str,
    doc_service: DocumentProcessorService = Depends(get_document_processor_service)
):
    """
    获取文档内容载荷
    
    Args:
        doc_id: 文档ID
        doc_service: 文档处理服务
    
    Returns:
        文档载荷
    """
    try:
        payload = await doc_service.get_document_payload(doc_id)
        if not payload:
            raise HTTPException(status_code=404, detail="文档不存在或内容无法访问")
        
        return {
            "success": True,
            "payload": payload
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文档载荷失败: {str(e)}")


@router.delete("/documents/processed/{doc_id}")
async def delete_processed_document(
    doc_id: str,
    doc_service: DocumentProcessorService = Depends(get_document_processor_service)
):
    """
    删除处理后的文档
    
    Args:
        doc_id: 文档ID
        doc_service: 文档处理服务
    
    Returns:
        删除结果
    """
    try:
        success = await doc_service.delete_processed_document(doc_id)
        
        if success:
            return {
                "success": True,
                "message": "文档删除成功",
                "doc_id": doc_id
            }
        else:
            raise HTTPException(status_code=404, detail="文档不存在")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除文档失败: {str(e)}")


@router.get("/documents/processed")
async def list_processed_documents(
    doc_service: DocumentProcessorService = Depends(get_document_processor_service)
):
    """
    列出所有处理后的文档
    
    Args:
        doc_service: 文档处理服务
    
    Returns:
        文档列表
    """
    try:
        documents = await doc_service.list_processed_documents()
        
        return {
            "success": True,
            "documents": [
                {
                    "id": doc.id,
                    "file_id": doc.file_id,
                    "original_filename": doc.original_filename,
                    "character_count": doc.character_count,
                    "processing_strategy": doc.processing_strategy,
                    "created_at": doc.created_at.isoformat()
                }
                for doc in documents
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文档列表失败: {str(e)}")


@router.get("/documents/strategies")
async def get_available_strategies(
    doc_service: DocumentProcessorService = Depends(get_document_processor_service)
):
    """
    获取可用的处理策略
    
    Args:
        doc_service: 文档处理服务
    
    Returns:
        策略列表
    """
    try:
        strategies = doc_service.get_available_strategies()
        
        return {
            "success": True,
            "strategies": strategies
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取策略列表失败: {str(e)}")