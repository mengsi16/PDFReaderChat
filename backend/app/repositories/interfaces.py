"""
Repository接口定义
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.database_models import (
    Provider, Model, Session, SessionMessage, 
    File, Strategy, ProcessedDocument
)


class IProviderRepository(ABC):
    """提供商Repository接口"""

    @abstractmethod
    def set_session(self, session: AsyncSession):
        """设置数据库会话"""
        pass
    
    @abstractmethod
    async def add(self, provider: Provider) -> Provider:
        """添加提供商"""
        pass
    
    @abstractmethod
    async def list(self) -> List[Provider]:
        """查找所有提供商"""
        pass
    
    @abstractmethod
    async def find_by_id(self, provider_id: str) -> Optional[Provider]:
        """根据ID查找提供商"""
        pass

    @abstractmethod
    async def get_default(self) -> Optional[Provider]:
        """获取默认提供商"""
        pass
    
    @abstractmethod
    async def update(self, provider_id: str, update_data: Dict[str, Any]) -> Optional[Provider]:
        """更新提供商"""
        pass

    @abstractmethod
    async def update_status(self, provider_id: str, status: str):
        """更新提供商状态"""
        pass

    @abstractmethod
    async def unset_all_defaults(self, exclude_id: Optional[str] = None):
        """取消所有提供商的默认设置"""
        pass
    
    @abstractmethod
    async def delete(self, provider_id: str) -> bool:
        """删除提供商"""
        pass


class IModelRepository(ABC):
    """模型Repository接口"""

    @abstractmethod
    def set_session(self, session: AsyncSession):
        """设置数据库会话"""
        pass
    
    @abstractmethod
    async def add(self, model: Model) -> Model:
        """添加模型"""
        pass
    
    @abstractmethod
    async def list_by_provider(self, provider_id: str) -> List[Model]:
        """根据提供商ID查找所有模型"""
        pass

    @abstractmethod
    async def list(self) -> List[Model]:
        """列出所有模型"""
        pass
    
    @abstractmethod
    async def find_by_id(self, model_id: str) -> Optional[Model]:
        """根据ID查找模型"""
        pass
    
    @abstractmethod
    async def activate_model(self, model_id: str) -> bool:
        """激活指定模型"""
        pass

    @abstractmethod
    async def deactivate_model(self, model_id: str) -> bool:
        """停用指定模型"""
        pass

    @abstractmethod
    async def deactivate_all_models(self):
        """停用所有模型"""
        pass
    
    @abstractmethod
    async def get_active_model_with_provider(self) -> Optional[Dict[str, Any]]:
        """查找当前激活的模型及其提供商信息"""
        pass
    
    @abstractmethod
    async def update(self, model_id: str, update_data: Dict[str, Any]) -> Optional[Model]:
        """更新模型"""
        pass
    
    @abstractmethod
    async def delete(self, model_id: str) -> bool:
        """删除模型"""
        pass


class ISessionRepository(ABC):
    """会话Repository接口"""
    
    @abstractmethod
    async def save(self, session: Session) -> Session:
        """保存会话"""
        pass
    
    @abstractmethod
    async def load(self, session_id: str) -> Optional[Session]:
        """根据ID加载会话"""
        pass
    
    @abstractmethod
    async def list(self) -> List[Session]:
        """列出所有会话"""
        pass
    
    @abstractmethod
    async def append_message(self, session_id: str, message: SessionMessage) -> Session:
        """向会话追加消息"""
        pass
    
    @abstractmethod
    async def get_messages(self, session_id: str, limit: Optional[int] = None) -> List[SessionMessage]:
        """获取会话消息"""
        pass
    
    @abstractmethod
    async def clear_messages(self, session_id: str) -> bool:
        """清空会话消息"""
        pass
    
    @abstractmethod
    async def delete(self, session_id: str) -> bool:
        """删除会话"""
        pass
    
    @abstractmethod
    async def update(self, session: Session) -> Session:
        """更新会话"""
        pass

    # ========== 新增：转发所需接口 ==========
    @abstractmethod
    async def get_messages_by_ids(self, message_ids: List[str]) -> List[SessionMessage]:
        """根据ID列表批量获取消息"""
        pass

    @abstractmethod
    async def bulk_create_messages(self, session_id: str, messages: List[SessionMessage]) -> int:
        """批量创建消息，返回创建数量"""
        pass


class IStrategyRepository(ABC):
    """策略Repository接口"""
    
    @abstractmethod
    async def save(self, file_id: str, strategy_config: Dict[str, Any]) -> Strategy:
        """保存策略配置"""
        pass
    
    @abstractmethod
    async def get(self, file_id: str) -> Optional[Strategy]:
        """获取策略配置"""
        pass
    
    @abstractmethod
    async def update(self, file_id: str, strategy_config: Dict[str, Any]) -> Strategy:
        """更新策略配置"""
        pass
    
    @abstractmethod
    async def delete(self, file_id: str) -> bool:
        """删除策略配置"""
        pass


class IFileRepository(ABC):
    """文件Repository接口"""
    
    @abstractmethod
    async def save(self, file: File) -> File:
        """保存文件记录"""
        pass
    
    @abstractmethod
    async def find_by_id(self, file_id: str) -> Optional[File]:
        """根据ID查找文件"""
        pass
    
    @abstractmethod
    async def find_all(self) -> List[File]:
        """查找所有文件"""
        pass
    
    @abstractmethod
    async def delete(self, file_id: str) -> bool:
        """删除文件记录"""
        pass


class IProcessedDocumentRepository(ABC):
    """处理后文档Repository接口"""
    
    @abstractmethod
    async def save(self, doc: ProcessedDocument) -> ProcessedDocument:
        """保存处理后文档"""
        pass
    
    @abstractmethod
    async def find_by_id(self, doc_id: str) -> Optional[ProcessedDocument]:
        """根据ID查找处理后文档"""
        pass
    
    @abstractmethod
    async def find_by_file_id(self, file_id: str) -> List[ProcessedDocument]:
        """根据文件ID查找处理后文档"""
        pass
    
    @abstractmethod
    async def find_all(self) -> List[ProcessedDocument]:
        """查找所有处理后文档"""
        pass
    
    @abstractmethod
    async def delete(self, doc_id: str) -> bool:
        """删除处理后文档"""
        pass