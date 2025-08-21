"""
全局结构化日志系统
"""

import json
import logging
import logging.handlers
import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Optional, List
from functools import wraps
import asyncio
import uuid

from app.core.config import get_settings

settings = get_settings()

# 添加自定义SUCCESS日志级别
SUCCESS_LEVEL_NUM = 25  # 介于INFO(20)和WARNING(30)之间
logging.addLevelName(SUCCESS_LEVEL_NUM, "SUCCESS")

def success(self, message, *args, **kwargs):
    """记录SUCCESS级别日志"""
    if self.isEnabledFor(SUCCESS_LEVEL_NUM):
        self._log(SUCCESS_LEVEL_NUM, message, args, **kwargs)

# 为Logger类添加success方法
logging.Logger.success = success


class StructuredFormatter(logging.Formatter):
    """结构化日志格式化器"""
    
    def format(self, record):
        # 优化模块名显示
        module_name = self._optimize_module_name(record.name)
        
        # 基础日志信息
        log_data = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'module': module_name,
            'message': record.getMessage()
        }
        
        # 添加上下文信息
        if hasattr(record, 'ctx') and record.ctx:
            log_data['ctx'] = record.ctx
            
        # 添加额外信息
        if hasattr(record, 'extra') and record.extra:
            log_data['extra'] = record.extra
            
        # 处理异常信息
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
            
        return log_data
    
    def _optimize_module_name(self, module_name: str) -> str:
        """优化模块名显示，缩短常见的第三方库模块名"""
        # SQLAlchemy相关模块名简化
        if module_name.startswith('sqlalchemy.engine'):
            return 'SQLAlchemy'
        elif module_name.startswith('sqlalchemy.pool'):
            return 'SQLPool'
        elif module_name.startswith('sqlalchemy.'):
            return 'SQL'
        
        # Uvicorn相关模块名简化
        elif module_name.startswith('uvicorn.'):
            return 'Uvicorn'
        
        # FastAPI相关模块名简化
        elif module_name.startswith('fastapi.'):
            return 'FastAPI'
        
        # 应用内模块名优化
        elif module_name.startswith('app.'):
            # 移除app前缀，保留核心路径
            parts = module_name.split('.')
            if len(parts) >= 3:
                return f"{parts[1]}.{parts[2]}"  # 如 api.chat, services.pdf
            return module_name[4:]  # 移除 'app.'
        
        # 其他模块名保持原样，但限制长度
        if len(module_name) > 20:
            parts = module_name.split('.')
            if len(parts) > 2:
                return f"{parts[0]}...{parts[-1]}"
            return module_name[:15] + "..."
        
        return module_name


class StructuredDBHandler(logging.Handler):
    """结构化数据库日志处理器"""
    
    def __init__(self):
        super().__init__()
        self.formatter = StructuredFormatter()
        self.log_entries = []  # 临时存储，实际应写入数据库
        
    def emit(self, record):
        try:
            log_data = self.formatter.format(record)
            
            # 脱敏处理
            sanitized_data = self._sanitize_log_data(log_data)
            
            # 这里应该写入数据库，目前先存储在内存中
            self.log_entries.append(sanitized_data)
            
            # 保持最新1万条记录
            if len(self.log_entries) > settings.log_max_entries:
                self.log_entries = self.log_entries[-settings.log_max_entries:]
                
        except Exception:
            self.handleError(record)
    
    def _sanitize_log_data(self, log_data: Dict[str, Any]) -> Dict[str, Any]:
        """脱敏处理日志数据"""
        sanitized = log_data.copy()
        
        # 脱敏消息内容
        if 'message' in sanitized:
            sanitized['message'] = self._sanitize_text(sanitized['message'])
            
        # 脱敏额外信息
        if 'extra' in sanitized and isinstance(sanitized['extra'], dict):
            for key, value in sanitized['extra'].items():
                if isinstance(value, str):
                    sanitized['extra'][key] = self._sanitize_text(value, max_length=256)
                    
        return sanitized
    
    def _sanitize_text(self, text: str, max_length: int = 1000) -> str:
        """文本脱敏和截断"""
        import re
        
        # API Key脱敏
        text = re.sub(r'(sk-[a-zA-Z0-9]{20,})', r'\1***', text)
        text = re.sub(r'(Bearer\s+[a-zA-Z0-9+/=]{20,})', r'\1***', text)
        
        # 邮箱脱敏  
        text = re.sub(r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', r'***@***.***', text)
        
        # 手机号脱敏
        text = re.sub(r'(\d{3})\d{4}(\d{4})', r'\1****\2', text)
        
        # 截断长文本
        if len(text) > max_length:
            text = text[:max_length] + '...(truncated)'
            
        return text
    
    def get_logs(self, since_id: Optional[int] = None, limit: int = 100, level: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取日志记录"""
        logs = self.log_entries.copy()
        
        # 级别过滤
        if level:
            logs = [log for log in logs if log.get('level') == level]
            
        # ID过滤（模拟）
        if since_id is not None:
            # 这里应该根据实际数据库ID进行过滤
            pass
            
        # 限制数量
        logs = logs[-limit:] if limit else logs
        
        return logs
    
    def get_count(self) -> int:
        """获取日志总数"""
        return len(self.log_entries)
    
    def clear(self):
        """清空日志"""
        self.log_entries.clear()


class FileJsonlHandler(logging.handlers.TimedRotatingFileHandler):
    """JSONL文件日志处理器"""
    
    def __init__(self, filename, **kwargs):
        # 确保日志目录存在
        log_path = Path(filename)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 强制使用UTF-8编码以支持emoji和中文字符
        kwargs['encoding'] = 'utf-8'
        super().__init__(filename, when='midnight', interval=1, backupCount=settings.log_retention_days, **kwargs)
        self.formatter = StructuredFormatter()
    
    def emit(self, record):
        try:
            log_data = self.formatter.format(record)
            # 写入JSONL格式
            json_line = json.dumps(log_data, ensure_ascii=False)
            
            # 使用父类的文件写入逻辑
            if self.stream is None:
                self.stream = self._open()
            self.stream.write(json_line + '\n')
            self.flush()
            
        except Exception:
            self.handleError(record)


class LoggingMiddleware:
    """日志中间件 - 为请求生成requestId"""
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            # 生成请求ID
            request_id = str(uuid.uuid4())
            
            # 将requestId存储在scope中，供后续使用
            scope["request_id"] = request_id
            
            # 创建请求级别的logger
            logger = logging.getLogger("request")
            logger = LoggingConfigurator.create_child_logger(logger, {"requestId": request_id})
            scope["logger"] = logger
            
            # 记录请求开始
            logger.info(f"Request started: {scope.get('method')} {scope.get('path')}")
            
        await self.app(scope, receive, send)


class LoggingConfigurator:
    """日志配置器"""
    
    _db_handler: Optional[StructuredDBHandler] = None
    _file_handler: Optional[FileJsonlHandler] = None
    _initialized: bool = False
    
    @classmethod
    def setup(cls) -> None:
        """初始化全局日志配置"""
        if cls._initialized:
            return
            
        # 获取根logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)  # 设置为DEBUG级别以捕获所有日志
        
        # 清除已有的处理器
        root_logger.handlers.clear()
        
        # 1. 控制台处理器（开发友好）
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.DEBUG)  # 控制台也显示DEBUG
        console_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
        
        # 2. 数据库处理器（用于前端显示）
        cls._db_handler = StructuredDBHandler()
        cls._db_handler.setLevel(logging.DEBUG)  # 捕获所有级别的日志
        root_logger.addHandler(cls._db_handler)
        
        # 3. 文件处理器
        log_file = Path(settings.logs_dir) / "app.log.jsonl"
        cls._file_handler = FileJsonlHandler(str(log_file))
        cls._file_handler.setLevel(logging.DEBUG)  # 文件记录所有级别
        root_logger.addHandler(cls._file_handler)
        
        # 特别处理SQLAlchemy日志 - 降低级别避免过多SQL查询日志
        sqlalchemy_logger = logging.getLogger('sqlalchemy.engine')
        sqlalchemy_logger.setLevel(logging.WARNING)  # 只显示WARNING及以上
        
        cls._initialized = True
        
        # 记录初始化完成
        logger = logging.getLogger("logging")
        logger.info("日志系统初始化完成", extra={
            'ctx': {'module': 'LoggingConfigurator'},
            'extra': {
                'log_level': settings.log_level,
                'log_dir': settings.logs_dir,
                'max_entries': settings.log_max_entries
            }
        })
    
    @classmethod
    def create_child_logger(cls, parent_logger: logging.Logger, context: Dict[str, Any]) -> logging.Logger:
        """创建带上下文的子logger"""
        # 创建适配器来自动添加上下文
        return LoggerAdapter(parent_logger, context)
    
    @classmethod
    def get_db_handler(cls) -> Optional[StructuredDBHandler]:
        """获取数据库处理器"""
        return cls._db_handler


class LoggerAdapter(logging.LoggerAdapter):
    """日志适配器 - 自动注入上下文信息"""
    
    def process(self, msg, kwargs):
        # 合并上下文信息
        if 'extra' not in kwargs:
            kwargs['extra'] = {}
            
        # 添加上下文到extra中
        kwargs['extra']['ctx'] = self.extra
        
        return msg, kwargs


def log_calls(level: str = "DEBUG", include_args: bool = True, include_result: bool = False):
    """函数调用日志装饰器"""
    
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            logger = logging.getLogger(func.__module__)
            
            log_data = {
                'function': func.__name__,
                'module': func.__module__
            }
            
            if include_args:
                # 过滤敏感参数和不可序列化的对象
                safe_kwargs = {}
                for k, v in kwargs.items():
                    if k.lower() not in ['password', 'api_key', 'token']:
                        try:
                            # 尝试序列化以检查是否可以安全记录
                            json.dumps(v)
                            safe_kwargs[k] = v
                        except (TypeError, ValueError):
                            # 如果不能序列化，记录对象类型
                            safe_kwargs[k] = f"<{type(v).__name__} object>"
                log_data['args'] = len(args)
                log_data['kwargs'] = safe_kwargs
            
            logger.log(getattr(logging, level), f"调用函数: {func.__name__}", extra={'extra': log_data})
            
            try:
                result = await func(*args, **kwargs)
                
                if include_result:
                    result_data = {'success': True}
                    if hasattr(result, '__dict__'):
                        result_data['type'] = type(result).__name__
                    logger.log(getattr(logging, level), f"函数完成: {func.__name__}", extra={'extra': result_data})
                
                return result
                
            except Exception as e:
                logger.error(f"函数异常: {func.__name__}", extra={
                    'extra': {
                        'function': func.__name__,
                        'error': str(e),
                        'error_type': type(e).__name__
                    }
                }, exc_info=True)
                raise
                
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            logger = logging.getLogger(func.__module__)
            
            log_data = {
                'function': func.__name__,
                'module': func.__module__
            }
            
            if include_args:
                safe_kwargs = {k: v for k, v in kwargs.items() 
                             if k.lower() not in ['password', 'api_key', 'token']}
                log_data['args'] = len(args)
                log_data['kwargs'] = safe_kwargs
            
            logger.log(getattr(logging, level), f"调用函数: {func.__name__}", extra={'extra': log_data})
            
            try:
                result = func(*args, **kwargs)
                
                if include_result:
                    result_data = {'success': True}
                    if hasattr(result, '__dict__'):
                        result_data['type'] = type(result).__name__
                    logger.log(getattr(logging, level), f"函数完成: {func.__name__}", extra={'extra': result_data})
                
                return result
                
            except Exception as e:
                logger.error(f"函数异常: {func.__name__}", extra={
                    'extra': {
                        'function': func.__name__,
                        'error': str(e),
                        'error_type': type(e).__name__
                    }
                }, exc_info=True)
                raise
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    return decorator