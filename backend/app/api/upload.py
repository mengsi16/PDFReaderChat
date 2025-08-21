"""
文件上传API
"""

import os
import uuid
from typing import Dict, Any
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from pydantic import BaseModel
from app.core.dependencies import get_file_repository, get_strategy_manager
from app.repositories.interfaces import IFileRepository
from app.services.strategy_manager import StrategyManager
from app.models.database_models import File as FileModel
from app.core.config import get_settings
from pathlib import Path

router = APIRouter()
settings = get_settings()


class UploadResponse(BaseModel):
    """上传响应模型"""
    file_id: str
    filename: str
    original_title: str
    file_size: int
    upload_time: str
    message: str


class StrategyConfigRequest(BaseModel):
    """策略配置请求模型"""
    file_id: str
    strategy_name: str
    config: Dict[str, Any] = {}


@router.post("/upload", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    file_repo: IFileRepository = Depends(get_file_repository)
):
    """
    上传文件
    
    Args:
        file: 上传的文件
        file_repo: 文件Repository
    
    Returns:
        上传结果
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
        
        return UploadResponse(
            file_id=saved_file.id,
            filename=saved_file.filename,
            original_title=saved_file.original_title,
            file_size=saved_file.file_size,
            upload_time=saved_file.upload_time.isoformat(),
            message="文件上传成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件上传失败: {str(e)}")


@router.post("/upload/strategy")
async def save_file_strategy(
    request: StrategyConfigRequest,
    strategy_manager: StrategyManager = Depends(get_strategy_manager),
    file_repo: IFileRepository = Depends(get_file_repository)
):
    """
    保存文件处理策略
    
    Args:
        request: 策略配置请求
        strategy_manager: 策略管理器
        file_repo: 文件Repository
    
    Returns:
        保存结果
    """
    try:
        # 验证文件存在
        file_record = await file_repo.find_by_id(request.file_id)
        if not file_record:
            raise HTTPException(status_code=404, detail="文件不存在")
        
        # 构建策略配置
        strategy_config = {
            "strategy_name": request.strategy_name,
            **request.config
        }
        
        # 保存策略
        await strategy_manager.save_file_strategy(request.file_id, strategy_config)
        
        return {
            "success": True,
            "message": "策略配置保存成功",
            "file_id": request.file_id,
            "strategy": strategy_config
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"策略保存失败: {str(e)}")


@router.get("/files")
async def list_files(
    file_repo: IFileRepository = Depends(get_file_repository)
):
    """
    列出所有文件
    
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


@router.get("/files/{file_id}")
async def get_file(
    file_id: str,
    file_repo: IFileRepository = Depends(get_file_repository)
):
    """
    获取文件信息
    
    Args:
        file_id: 文件ID
        file_repo: 文件Repository
    
    Returns:
        文件信息
    """
    try:
        file_record = await file_repo.find_by_id(file_id)
        if not file_record:
            raise HTTPException(status_code=404, detail="文件不存在")
        
        return {
            "success": True,
            "file": {
                "file_id": file_record.id,
                "filename": file_record.filename,
                "original_title": file_record.original_title,
                "file_size": file_record.file_size,
                "upload_time": file_record.upload_time.isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文件信息失败: {str(e)}")


@router.delete("/files/{file_id}")
async def delete_file(
    file_id: str,
    file_repo: IFileRepository = Depends(get_file_repository)
):
    """
    删除文件
    
    Args:
        file_id: 文件ID
        file_repo: 文件Repository
    
    Returns:
        删除结果
    """
    try:
        # 获取文件信息
        file_record = await file_repo.find_by_id(file_id)
        if not file_record:
            raise HTTPException(status_code=404, detail="文件不存在")
        
        # 删除物理文件
        file_path = Path(settings.upload_dir) / f"{file_id}.pdf"
        if file_path.exists():
            file_path.unlink()
        
        # 删除数据库记录
        success = await file_repo.delete(file_id)
        
        if success:
            return {
                "success": True,
                "message": "文件删除成功",
                "file_id": file_id
            }
        else:
            raise HTTPException(status_code=500, detail="文件删除失败")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除文件失败: {str(e)}")