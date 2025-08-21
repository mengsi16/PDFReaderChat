"""
策略管理服务
"""

from typing import Dict, Any, Optional
from app.repositories.interfaces import IStrategyRepository


class StrategyManager:
    """策略管理服务"""
    
    def __init__(self, strategy_repo: IStrategyRepository):
        self.strategy_repo = strategy_repo
    
    async def save_file_strategy(
        self, 
        file_id: str, 
        strategy_config: Dict[str, Any]
    ) -> None:
        """
        保存文件的处理策略
        
        Args:
            file_id: 文件ID
            strategy_config: 策略配置
        """
        await self.strategy_repo.save(file_id, strategy_config)
    
    async def get_file_strategy(self, file_id: str) -> Optional[Dict[str, Any]]:
        """
        获取文件的处理策略
        
        Args:
            file_id: 文件ID
        
        Returns:
            策略配置字典或None
        """
        strategy = await self.strategy_repo.get(file_id)
        if strategy:
            return strategy.config
        return None
    
    async def update_file_strategy(
        self, 
        file_id: str, 
        strategy_config: Dict[str, Any]
    ) -> None:
        """
        更新文件的处理策略
        
        Args:
            file_id: 文件ID
            strategy_config: 新的策略配置
        """
        await self.strategy_repo.update(file_id, strategy_config)
    
    async def delete_file_strategy(self, file_id: str) -> bool:
        """
        删除文件的处理策略
        
        Args:
            file_id: 文件ID
        
        Returns:
            是否成功删除
        """
        return await self.strategy_repo.delete(file_id)
    
    def parse_strategy_from_string(self, strategy_string: str) -> Dict[str, Any]:
        """
        从字符串解析策略配置（兼容旧格式）
        
        Args:
            strategy_string: 策略字符串，如 "default" 或 "vision"
        
        Returns:
            标准化的策略配置
        """
        if isinstance(strategy_string, dict):
            # 已经是字典格式，直接返回
            return strategy_string
        
        # 字符串格式，转换为标准配置
        strategy_name = str(strategy_string).strip().lower()
        
        base_config = {
            "strategy_name": strategy_name
        }
        
        # 添加策略特定的默认配置
        if strategy_name == "vision":
            base_config.update({
                "dpi": 200,
                "max_pages": 10,
                "image_format": "PNG"
            })
        elif strategy_name == "ocr":
            base_config.update({
                "dpi": 200,
                "language": "chi_sim+eng"
            })
        elif strategy_name == "pdfplumber":
            base_config.update({
                "extract_tables": True
            })
        
        return base_config
    
    def resolve_strategy_priority(
        self,
        request_strategy: Optional[str],
        file_strategy: Optional[Dict[str, Any]],
        default_strategy: str = "default"
    ) -> Dict[str, Any]:
        """
        解析策略优先级：请求策略 > 文件策略 > 默认策略
        
        Args:
            request_strategy: 请求中指定的策略
            file_strategy: 文件关联的策略
            default_strategy: 默认策略
        
        Returns:
            最终的策略配置
        """
        # 优先级：请求策略 > 文件策略 > 默认策略
        if request_strategy:
            return self.parse_strategy_from_string(request_strategy)
        elif file_strategy:
            return file_strategy
        else:
            return self.parse_strategy_from_string(default_strategy)