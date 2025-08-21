"""
API数据模型定义 - 统一使用camelCase命名
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """基础模型类，自动支持camelCase字段命名转换"""
    model_config = ConfigDict(
        # 允许通过别名和原始名称填充字段
        populate_by_name=True,
        # 自动生成camelCase别名
        alias_generator=to_camel,
        # 序列化时使用别名
        use_enum_values=True
    )


# ========== Provider 相关数据模型 ==========

class ProviderCreateRequest(CamelModel):
    """创建提供商请求模型"""
    name: str = Field(..., min_length=2, max_length=50, description="提供商名称")
    type: str = Field(default="openai", description="提供商类型，统一为openai兼容")
    endpoint: str = Field(..., description="API端点URL")
    api_key: str = Field(default="", description="API密钥")
    is_default: bool = Field(default=False, description="是否为默认提供商")
    
    # 对内部字段名的映射
    name: str
    type: str  
    endpoint: str
    api_key: str  # 对外显示为apiKey
    is_default: bool  # 对外显示为isDefault


class ProviderUpdateRequest(CamelModel):
    """更新提供商请求模型"""
    name: Optional[str] = Field(None, min_length=2, max_length=50)
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    is_default: Optional[bool] = None


class ProviderResponse(CamelModel):
    """提供商响应模型"""
    id: str
    name: str
    type: str
    endpoint: str
    api_key: str = Field(default="", description="API密钥（敏感信息已脱敏）")
    is_default: bool
    status: str = Field(default="unknown")
    created_at: datetime
    updated_at: datetime


# ========== Model 相关数据模型 ==========

class ModelCreateRequest(CamelModel):
    """创建模型请求模型"""
    name: str = Field(..., min_length=2, max_length=50, description="模型显示名称")
    model_id: str = Field(..., min_length=1, max_length=100, description="模型标识符")
    provider_id: str = Field(..., description="所属提供商ID")
    context_length: Optional[int] = Field(None, ge=512, le=1000000, description="上下文长度")
    capabilities: Optional[List[str]] = Field(default_factory=list, description="模型能力列表")
    tags: Optional[List[str]] = Field(default_factory=list, description="模型标签")
    description: Optional[str] = Field(None, max_length=200, description="模型描述")


class ModelUpdateRequest(CamelModel):
    """更新模型请求模型"""
    name: Optional[str] = Field(None, min_length=2, max_length=50)
    model_id: Optional[str] = Field(None, min_length=1, max_length=100)
    context_length: Optional[int] = Field(None, ge=512, le=1000000)
    capabilities: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    description: Optional[str] = Field(None, max_length=200)


class ModelResponse(CamelModel):
    """模型响应模型"""
    id: str
    name: str
    model_id: str
    provider_id: str
    context_length: Optional[int] = None
    is_active: bool = Field(default=False)
    status: str = Field(default="unknown")
    capabilities: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime


# ========== 测试连接相关模型 ==========

class TestConnectionRequest(CamelModel):
    """测试连接请求模型"""
    type: str = Field(default="openai", description="提供商类型")
    endpoint: str = Field(..., description="API端点")
    api_key: str = Field(default="", description="API密钥")


class TestConnectionResponse(CamelModel):
    """测试连接响应模型"""
    success: bool
    status: str
    message: Optional[str] = None
    error: Optional[str] = None
    provider_id: Optional[str] = None


# ========== 日志相关数据模型 ==========

class LogEntry(CamelModel):
    """日志条目模型"""
    id: Optional[int] = None
    timestamp: datetime
    level: str
    module: str
    message: str
    ctx: Dict[str, Any] = Field(default_factory=dict, description="上下文信息")
    extra: Dict[str, Any] = Field(default_factory=dict, description="额外信息")


class LogQueryRequest(CamelModel):
    """日志查询请求模型"""
    since_id: Optional[int] = Field(None, description="起始日志ID")
    limit: int = Field(default=100, ge=1, le=1000, description="返回数量限制")
    level: Optional[str] = Field(None, description="日志级别过滤")


class LogsResponse(CamelModel):
    """日志列表响应模型"""
    success: bool = True
    logs: List[LogEntry]
    total: int
    since_id: Optional[int] = None


class LogStatusResponse(CamelModel):
    """日志状态响应模型"""
    success: bool = True
    stored_logs_count: int


# ========== 通用响应模型 ==========

class SuccessResponse(CamelModel):
    """通用成功响应模型"""
    success: bool = True
    message: str
    data: Optional[Dict[str, Any]] = None


class ErrorResponse(CamelModel):
    """通用错误响应模型"""
    success: bool = False
    message: str
    error: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class ProviderListResponse(CamelModel):
    """提供商列表响应"""
    success: bool = True
    providers: List[ProviderResponse]


class ModelListResponse(CamelModel):
    """模型列表响应"""
    success: bool = True
    models: List[ModelResponse]


class ActiveModelResponse(CamelModel):
    """激活模型信息响应"""
    success: bool
    active_model: Optional[Dict[str, Any]] = None
    message: Optional[str] = None


# ========== 客户端配置相关模型 ==========

class ClientConfigResponse(CamelModel):
    """客户端配置响应模型"""
    success: bool = True
    client_config: Optional[Dict[str, Any]] = None