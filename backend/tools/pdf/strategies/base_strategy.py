"""
PDF处理策略基础接口
"""

from abc import ABC, abstractmethod
from typing import Dict, Any


class ProcessingStrategy(ABC):
    """PDF处理策略接口"""
    
    def __init__(self):
        self.name = "base"
        self.description = "基础策略接口"
    
    @abstractmethod
    async def process(self, file_path: str, config: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        处理PDF文件
        
        Args:
            file_path: PDF文件路径
            config: 处理配置
        
        Returns:
            处理结果字典:
            {
                "success": bool,
                "content": str | List[Dict],  # 文本或图像列表
                "metadata": Dict[str, Any],
                "error": str  # 可选，错误信息
            }
        """
        pass
    
    def get_info(self) -> Dict[str, str]:
        """获取策略信息"""
        return {
            "name": self.name,
            "description": self.description
        }