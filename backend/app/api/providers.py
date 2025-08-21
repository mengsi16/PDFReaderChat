"""
模型提供商管理API - 统一使用OpenAI兼容协议
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Depends
import logging

from app.core.dependencies import get_provider_service
from app.services.provider_service import ProviderService
from app.api.schemas import (
    ProviderCreateRequest, ProviderUpdateRequest, ProviderResponse, ProviderListResponse,
    ModelCreateRequest, ModelResponse, ModelListResponse,
    TestConnectionRequest, TestConnectionResponse,
    SuccessResponse, ActiveModelResponse, ClientConfigResponse
)
from app.core.logging import log_calls

router = APIRouter()
logger = logging.getLogger(__name__)


# ========== 提供商管理 ==========

@router.post("/providers", response_model=Dict[str, Any])
@log_calls(level="INFO", include_args=True)
async def create_provider(
    request: ProviderCreateRequest,
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    创建新的模型提供商（统一为OpenAI兼容协议）
    
    Args:
        request: 创建请求（camelCase字段）
        provider_service: 提供商服务
    
    Returns:
        创建的提供商信息（camelCase响应）
    """
    try:
        logger.info("开始创建提供商", extra={
            'extra': {
                'provider_name': request.name,
                'provider_type': request.type,
                'endpoint': request.endpoint,
                'is_default': request.is_default
            }
        })
        
        # 统一类型为OpenAI兼容
        if request.type != "openai":
            logger.warning(f"提供商类型 {request.type} 将被统一为 openai 兼容协议")
            
        provider = await provider_service.create_provider(
            name=request.name,
            type="openai",  # 统一为OpenAI兼容
            endpoint=request.endpoint,
            api_key=request.api_key,
            is_default=request.is_default
        )
        
        # 使用ProviderResponse模型确保camelCase输出
        provider_response = ProviderResponse(
            id=provider.id,
            name=provider.name,
            type=provider.type,
            endpoint=provider.endpoint,
            api_key="",  # 不返回敏感信息
            is_default=provider.is_default,
            status=provider.status,
            created_at=provider.created_at,
            updated_at=provider.updated_at
        )
        
        logger.info("提供商创建成功", extra={
            'extra': {
                'provider_id': provider.id,
                'provider_name': provider.name
            }
        })
        
        return {
            "success": True,
            "provider": provider_response.model_dump(by_alias=True),
            "message": "提供商创建成功"
        }
        
    except ValueError as e:
        logger.error(f"创建提供商参数错误: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"创建提供商失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"创建提供商失败: {str(e)}")


@router.get("/providers", response_model=ProviderListResponse)
@log_calls(level="INFO")
async def list_providers(
    force_refresh: bool = False,
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    列出所有提供商（OpenAI兼容协议）
    
    Args:
        force_refresh: 是否强制刷新提供商状态
        provider_service: 提供商服务
    
    Returns:
        提供商列表（camelCase响应）
    """
    try:
        logger.info("获取提供商列表", extra={
            'extra': {'force_refresh': force_refresh}
        })
        
        if force_refresh:
            providers = await provider_service.update_provider_statuses()
            logger.info("强制刷新提供商状态完成", extra={
                'extra': {'provider_count': len(providers)}
            })
        else:
            providers = await provider_service.list_providers()
            
        # 转换为camelCase响应模型
        provider_responses = []
        for p in providers:
            provider_response = ProviderResponse(
                id=p.id,
                name=p.name,
                type="openai",  # 统一显示为OpenAI兼容
                endpoint=p.endpoint,
                api_key="",  # 不返回敏感信息
                is_default=p.is_default,
                status=p.status,
                created_at=p.created_at,
                updated_at=p.updated_at
            )
            provider_responses.append(provider_response)
        
        logger.info("获取提供商列表成功", extra={
            'extra': {'provider_count': len(provider_responses)}
        })
        
        return ProviderListResponse(
            success=True,
            providers=provider_responses
        )
        
    except Exception as e:
        logger.error(f"获取提供商列表失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取提供商列表失败: {str(e)}")


@router.get("/providers/{provider_id}")
async def get_provider(
    provider_id: str,
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    获取指定提供商信息
    
    Args:
        provider_id: 提供商ID
        provider_service: 提供商服务
    
    Returns:
        提供商信息
    """
    try:
        provider = await provider_service.get_provider(provider_id)
        if not provider:
            raise HTTPException(status_code=404, detail="提供商不存在")
        
        return {
            "success": True,
            "provider": {
                "id": provider.id,
                "name": provider.name,
                "type": provider.type,
                "endpoint": provider.endpoint,
                "is_default": provider.is_default,
                "status": provider.status,
                "created_at": provider.created_at.isoformat(),
                "updated_at": provider.updated_at.isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取提供商失败: {str(e)}")


@router.put("/providers/{provider_id}")
async def update_provider(
    provider_id: str,
    request: ProviderUpdateRequest,
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    更新提供商信息
    
    Args:
        provider_id: 提供商ID
        request: 更新请求
        provider_service: 提供商服务
    
    Returns:
        更新后的提供商信息
    """
    try:
        provider = await provider_service.update_provider(
            provider_id,
            name=request.name,
            endpoint=request.endpoint,
            api_key=request.api_key,
            is_default=request.is_default
        )
        
        if not provider:
            raise HTTPException(status_code=404, detail="提供商不存在")
        
        return {
            "success": True,
            "provider": {
                "id": provider.id,
                "name": provider.name,
                "type": provider.type,
                "endpoint": provider.endpoint,
                "is_default": provider.is_default,
                "status": provider.status,
                "updated_at": provider.updated_at.isoformat()
            },
            "message": "提供商更新成功"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新提供商失败: {str(e)}")


@router.delete("/providers/{provider_id}")
async def delete_provider(
    provider_id: str,
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    删除提供商
    
    Args:
        provider_id: 提供商ID
        provider_service: 提供商服务
    
    Returns:
        删除结果
    """
    try:
        success = await provider_service.delete_provider(provider_id)
        
        if success:
            return {
                "success": True,
                "message": "提供商删除成功",
                "provider_id": provider_id
            }
        else:
            raise HTTPException(status_code=404, detail="提供商不存在")
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除提供商失败: {str(e)}")


@router.post("/providers/{provider_id}/test")
async def test_provider_connection(
    provider_id: str,
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    测试提供商连接
    
    Args:
        provider_id: 提供商ID
        provider_service: 提供商服务
    
    Returns:
        测试结果
    """
    try:
        result = await provider_service.test_provider_connection(provider_id)
        
        return {
            "success": result["success"],
            "provider_id": provider_id,
            "status": result["status"],
            "message": result.get("message"),
            "error": result.get("error")
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"测试提供商连接失败: {str(e)}")


@router.post("/providers/test")
async def test_provider_config(
    request: TestConnectionRequest,
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    测试提供商配置（不需要先保存）
    
    Args:
        request: 测试连接请求
        provider_service: 提供商服务
    
    Returns:
        测试结果
    """
    try:
        from tools.llm.client_factory import LLMClientFactory
        
        # 构建临时客户端配置
        client_config = {
            "type": request.type,
            "endpoint": request.endpoint,
            "api_key": request.api_key,
            "model_id": "test"  # 临时模型ID用于测试
        }
        
        # 验证配置
        factory = LLMClientFactory()
        if not factory.validate_config(client_config):
            return {
                "success": False,
                "status": "error",
                "message": "配置无效"
            }
        
        # 创建客户端并测试
        client = factory.create_client(client_config)
        health = await client.health_check()
        
        return {
            "success": health,
            "status": "success" if health else "error",
            "message": "连接测试成功" if health else "连接测试失败",
            "config": {
                "type": request.type,
                "endpoint": request.endpoint
            }
        }
        
    except Exception as e:
        return {
            "success": False,
            "status": "error",
            "message": f"连接测试失败: {str(e)}"
        }


# ========== 模型管理 ==========

@router.post("/models")
async def create_model(
    request: ModelCreateRequest,
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    创建新模型
    
    Args:
        request: 创建请求
        provider_service: 提供商服务
    
    Returns:
        创建的模型信息
    """
    try:
        model = await provider_service.create_model(
            name=request.name,
            model_id=request.model_id,
            provider_id=request.provider_id,
            context_length=request.context_length,
            capabilities=request.capabilities,
            tags=request.tags
        )
        
        return {
            "success": True,
            "model": {
                "id": model.id,
                "name": model.name,
                "model_id": model.model_id,
                "provider_id": model.provider_id,
                "context_length": model.context_length,
                "is_active": model.is_active,
                "status": model.status,
                "capabilities": model.capabilities,
                "tags": model.tags,
                "created_at": model.created_at.isoformat()
            },
            "message": "模型创建成功"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建模型失败: {str(e)}")


@router.get("/models")
async def list_models(
    provider_id: Optional[str] = None,
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    列出模型
    
    Args:
        provider_id: 可选的提供商ID过滤
        provider_service: 提供商服务
    
    Returns:
        模型列表
    """
    try:
        models = await provider_service.list_models(provider_id)
        
        return {
            "success": True,
            "models": [
                {
                    "id": m.id,
                    "name": m.name,
                    "model_id": m.model_id,
                    "provider_id": m.provider_id,
                    "context_length": m.context_length,
                    "is_active": m.is_active,
                    "status": m.status,
                    "capabilities": m.capabilities,
                    "tags": m.tags,
                    "created_at": m.created_at.isoformat(),
                    "updated_at": m.updated_at.isoformat()
                }
                for m in models
            ]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模型列表失败: {str(e)}")


@router.post("/models/{model_id}/activate")
async def activate_model(
    model_id: str,
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    激活模型
    
    Args:
        model_id: 模型ID
        provider_service: 提供商服务
    
    Returns:
        激活结果
    """
    try:
        success = await provider_service.activate_model(model_id)
        
        if success:
            return {
                "success": True,
                "message": "模型激活成功",
                "model_id": model_id
            }
        else:
            raise HTTPException(status_code=404, detail="模型不存在")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"激活模型失败: {str(e)}")


@router.post("/models/{model_id}/deactivate")
async def deactivate_model(
    model_id: str,
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    停用模型
    
    Args:
        model_id: 模型ID
        provider_service: 提供商服务
    
    Returns:
        停用结果
    """
    try:
        success = await provider_service.deactivate_model(model_id)
        
        if success:
            return {
                "success": True,
                "message": "模型停用成功",
                "model_id": model_id
            }
        else:
            raise HTTPException(status_code=404, detail="模型不存在")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"停用模型失败: {str(e)}")


@router.get("/active-model")
async def get_active_model(
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    获取当前激活的模型
    
    Args:
        provider_service: 提供商服务
    
    Returns:
        激活模型信息
    """
    try:
        active_info = await provider_service.get_active_model()
        
        if active_info:
            return {
                "success": True,
                "active_model": active_info
            }
        else:
            return {
                "success": False,
                "message": "没有激活的模型"
            }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取激活模型失败: {str(e)}")


@router.post("/create-model-client")
async def create_model_client_snapshot(
    provider_service: ProviderService = Depends(get_provider_service)
):
    """
    创建当前激活模型的客户端配置快照
    
    Args:
        provider_service: 提供商服务
    
    Returns:
        客户端配置
    """
    try:
        config = await provider_service.create_model_client_snapshot()
        
        if config:
            return {
                "success": True,
                "client_config": config
            }
        else:
            raise HTTPException(status_code=400, detail="没有可用的激活模型或配置无效")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"创建客户端配置失败: {str(e)}")