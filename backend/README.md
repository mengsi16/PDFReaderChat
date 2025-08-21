# PDFReader 后端重构 v2.0

## 🎯 项目简介

PDFReader后端项目经过全面重构，以"文档处理策略 + OpenAI风格多模态对话 + 模型提供商管理 + 会话记忆"为核心，实现了可扩展、可观测、可持久化的现代化架构。

### 核心特性

- 🏗️ **分层架构**: API → Service → Repository → Database，清晰的职责分离
- 🗃️ **SQLite数据库**: 替代JSON文件，提供事务安全和并发控制
- 🤖 **统一LLM接口**: OpenAI风格API，支持OpenAI、Ollama、智谱AI等多种提供商
- 📄 **多种文档策略**: 支持默认、pdfplumber、OCR、视觉AI等处理策略
- 🧠 **会话记忆**: "最近N轮+摘要"的智能记忆管理
- � **对话转发**: 在会话中勾选多条消息，转发到已有或新建会话；当Token超阈值或数量过多自动生成摘要，并将来源信息写入消息以便追溯。
- �🔄 **数据迁移**: 从旧版JSON格式无缝迁移到新数据库

---

## 🏛️ 架构设计

### 整体架构

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Frontend      │───▶│   FastAPI        │───▶│   Services      │
│   (Vue.js)      │    │   Controllers    │    │   Layer         │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                                        │
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Tools         │◀───│   Repositories   │◀───│   Database      │
│   (LLM/PDF)     │    │   Layer          │    │   (SQLite)      │
└─────────────────┘    └──────────────────┘    └─────────────────┘
```

### 目录结构

```
backend/
├── app/
│   ├── api/                     # API控制器层
│   │   ├── upload.py           # 文件上传与文件信息管理
│   │   ├── documents.py        # 文档处理与载荷查询
│   │   ├── chat.py             # 文档上下文聊天（流式）
│   │   ├── pdf_chat.py         # PDF 端到端：上传→处理→对话
│   │   ├── providers.py        # 模型提供商与模型管理（OpenAI兼容）
│   │   ├── sessions.py         # 会话与消息管理
│   │   └── logs.py             # 日志查询与清理
│   ├── core/                    # 核心配置与基础设施
│   │   ├── config.py           # 应用配置（Pydantic Settings）
│   │   ├── dependencies.py     # 依赖注入（Repositories/Services）
│   │   └── logging.py          # 结构化日志、文件与内存存储、中间件
│   ├── database/                # 数据库层
│   │   └── connection.py       # SQLModel/SQLAlchemy 引擎与初始化/迁移
│   ├── models/                  # 数据模型
│   │   └── database_models.py  # SQLModel 表定义
│   ├── repositories/            # 数据访问层
│   │   ├── interfaces.py       # Repository 接口
│   │   └── sqlite_impl.py      # SQLite 实现
│   ├── services/                # 业务逻辑层
│   │   ├── document_processor_service.py
│   │   ├── chat_service.py
│   │   ├── provider_service.py
│   │   ├── session_service.py
│   │   ├── strategy_manager.py
│   │   └── conversation_memory_manager.py
│   └── main.py                  # FastAPI 应用入口（健康检查/CORS/静态托管）
├── tools/                       # 工具层
│   ├── llm/                    # LLM 客户端
│   │   ├── base_client.py
│   │   ├── openai_client.py
│   │   ├── ollama_client.py
│   │   ├── zhipu_client.py
│   │   └── client_factory.py
│   └── pdf/                    # PDF 处理
│       ├── processor.py        # 策略调度器
│       └── strategies/         # 处理策略实现
│           ├── base_strategy.py
│           ├── default_strategy.py
│           ├── pdfplumber_strategy.py
│           ├── ocr_strategy.py
│           └── vision_strategy.py
├── migrations/                  # 数据迁移
│   └── json_to_sqlite.py       # JSON → SQLite 迁移
├── data/                       # 数据目录（数据库/迁移输入）
├── uploads/                    # 上传文件
├── processed_documents/        # 处理后文档载荷（txt/json）
├── logs/                       # 结构化 JSONL 文件
├── requirements.txt            # 依赖列表
└── start_backend.py            # 启动脚本
```

---

## 🚀 快速开始

### 环境要求

- Python 3.8+
- SQLite 3.x
- Tesseract OCR (可选，用于OCR策略)
- Poppler (可选，用于PDF转图像)

### 安装步骤

1. **克隆项目**
   ```bash
   cd PDFReader/backend
   ```

2. **创建虚拟环境**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/macOS  
   source venv/bin/activate
   ```

3. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

4. **配置环境变量**
   
   创建 `.env` 文件（可选）:
   ```env
   # 应用配置
   APP_NAME="PDFReader"
   APP_VERSION="2.0"
   DEBUG=true
   PERSISTENCE_BACKEND=sqlite

   # CORS（示例）
   CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173","http://localhost:3000","http://127.0.0.1:3000"]

   # 数据库配置
   DATABASE_URL=sqlite+aiosqlite:///./backend/data/pdfreader.db

   # 文件与日志目录
   UPLOAD_DIR=./uploads
   PROCESSED_DOCUMENTS_DIR=./processed_documents
   SESSIONS_DIR=./backend/data/sessions
   LOGS_DIR=./backend/logs

   # 日志
   LOG_LEVEL=INFO
   LOG_MAX_ENTRIES=10000
   LOG_RETENTION_DAYS=7

   # 模型默认参数（可选）
   DEFAULT_TEMPERATURE=0.7
   DEFAULT_MAX_TOKENS=2000
   ```

5. **启动应用**
   ```bash
   python start_backend.py
   ```

   Windows/cmd 快速启动示例：
   ```bat
   cd e:\PycharmProject\PDFReader\backend
   pip install -r requirements.txt
   python -m app.main
   ```

6. **访问API文档**
   
   打开浏览器访问: http://localhost:8000/docs

   健康检查与应用信息：
   - GET `/api/health` → {"status":"ok","version":"2.0"}
   - GET `/api/info` → 基本能力开关与版本信息

---

## 🔄 数据迁移

如果你从旧版本升级，需要迁移JSON数据到SQLite数据库：

### 迁移步骤

1. **备份现有数据**
   ```bash
   python -m migrations.json_to_sqlite --backup --data-dir ./data
   ```

2. **执行迁移**
   ```bash
   python -m migrations.json_to_sqlite --data-dir ./data
   ```

3. **验证迁移结果**
   ```bash
   # 启动应用后检查
   curl http://localhost:8000/api/providers
   curl http://localhost:8000/api/models
   ```

### 迁移内容与自动迁移

- ✅ **提供商数据**: `data/providers.json` → `providers` 表
- ✅ **模型数据**: `data/models.json` → `models` 表  
- ✅ **会话数据**: `data/sessions/*.json` → `sessions` + `session_messages` 表
- ✅ **文件策略**: 自动迁移到 `strategies` 表

应用启动时会自动检测数据库是否为空（见 `app/database/connection.py` 的 `_run_migration_if_needed`），若为空，会从 `backend/data/` 目录自动迁移 JSON 数据到 SQLite。

---

## 📊 数据库设计

### 核心表结构

```sql
-- 提供商表
providers (id, name, type, endpoint, api_key, is_default, status, created_at, updated_at)

-- 模型表  
models (id, name, model_id, provider_id, context_length, is_active, status, capabilities, tags, created_at, updated_at)

-- 文件表
files (id, filename, original_title, file_size, upload_time)

-- 策略配置表
strategies (file_id, config, created_at, updated_at)

-- 处理后文档表
processed_documents (id, file_id, original_filename, processed_path, character_count, processing_strategy, created_at)

-- 会话表
sessions (id, title, document, processing_strategy, created_at, updated_at)

-- 会话消息表
session_messages (id, session_id, role, content, timestamp, seq)
-- v2.1 起新增：
-- session_messages.source_info (JSON, NULLABLE) — 记录转发来源，例如：
-- {"source_session_id":"uuid","source_session_title":"原始会话","mode":"copied|summarized","origin_message_id":"msg-..."}

-- 日志表（内存存储/文件日志，预留数据库表）
-- logs (id, timestamp, level, module, message, ctx, extra)
```

---

## 🔗 API 接口

### 文件上传

```http
POST /api/upload
Content-Type: multipart/form-data

# 响应
{
  "file_id": "uuid",
  "filename": "document.pdf", 
  "file_size": 1024000,
  "upload_time": "2024-01-01T00:00:00Z"
}
```

其他文件管理：
- GET `/api/files` → 列出文件
- GET `/api/files/{file_id}` → 文件详情
- DELETE `/api/files/{file_id}` → 删除文件（含物理文件）
- POST `/api/upload/strategy` → 保存文件的处理策略

### 文档处理

```http
POST /api/documents/process
Content-Type: multipart/form-data

# 参数
file: PDF文件
strategy_name: "default" | "pdfplumber" | "ocr" | "vision"
strategy_config: JSON配置
```

- POST `/api/documents/process-by-path` → 通过路径处理
- GET `/api/documents/processed/{doc_id}` → 处理结果元信息
- GET `/api/documents/processed/{doc_id}/payload` → 文档载荷
- DELETE `/api/documents/processed/{doc_id}` → 删除处理结果
- GET `/api/documents/processed` → 列出所有处理结果
- GET `/api/documents/strategies` → 可用策略

### PDF聊天 (端到端)

```http
# 1. 上传PDF
POST /api/pdf-chat/upload
Content-Type: multipart/form-data

# 2. 开始聊天
POST /api/pdf-chat
{
  "file_id": "uuid",
  "message": "请总结这份文档",
  "processing_strategy": "vision",
  "session_id": "session_uuid"
}
```

辅助查询：
- GET `/api/pdf-chat/files` → 列出 PDF-chat 文件
- GET `/api/pdf-chat/files/{file_id}/info` → 文件+策略+处理结果

### 提供商管理

```http
# 创建提供商
POST /api/providers
{
  "name": "Ollama Local",
  "type": "ollama", 
  "endpoint": "http://localhost:11434",
  "api_key": "",
  "is_default": true
}

# 激活模型
POST /api/models/{model_id}/activate
```

更多：
- GET `/api/providers` → 列出
- GET `/api/providers/{provider_id}` → 详情
- PUT `/api/providers/{provider_id}` → 更新
- DELETE `/api/providers/{provider_id}` → 删除
- POST `/api/providers/{provider_id}/test` → 测试连接
- POST `/api/providers/test` → 测试未保存配置
- POST `/api/models` → 创建模型
- GET `/api/models` → 列出模型（可按 provider 过滤）
- POST `/api/models/{model_id}/deactivate` → 停用模型
- GET `/api/active-model` → 当前激活模型
- POST `/api/create-model-client` → 生成当前激活模型客户端配置快照

### 会话管理

```http
# 创建会话
POST /api/sessions
{
  "title": "PDF讨论会话",
  "document": {"file_id": "uuid"},
  "processing_strategy": {"strategy_name": "vision"}
}

# 获取会话记忆
GET /api/sessions/{session_id}/memory?new_user_message=hello
```

更多：
- GET `/api/sessions` → 列出会话
- GET `/api/sessions/{session_id}` → 会话详情
- PUT `/api/sessions/{session_id}` → 更新
- DELETE `/api/sessions/{session_id}` → 删除
- POST `/api/sessions/{session_id}/messages` → 追加消息
- GET `/api/sessions/{session_id}/messages?limit=N` → 获取消息
- DELETE `/api/sessions/{session_id}/messages` → 清空消息
- GET `/api/sessions/{session_id}/stats` → 会话统计

#### 对话转发

```http
POST /api/sessions/forward
Content-Type: application/json

// 请求体
{
   "sourceSessionId": "session-12345",
   "messageIds": ["msg-1","msg-2","msg-5"],
   "targetSessionId": "session-67890",   // 可选，与 newSessionTitle 二选一
   "newSessionTitle": "转发的对话",        // 可选，与 targetSessionId 二选一
   "forceSummarize": false                // 可选，强制摘要
}

// 响应体 (200)
{
   "success": true,
   "targetSessionId": "session-67890",
   "forwardedCount": 3,
   "mode": "copied"  // "copied" | "summarized"
}
```

规则说明：
- 当消息总 Token > 4096、消息数量 > 50，或 `forceSummarize=true` 时，进入摘要模式
- 摘要模式：生成一条 system 消息，包含摘要文本，并在 `source_info` 写入来源
- 复制模式：原样复制所选消息，并在 `source_info` 写入来源（含 `origin_message_id`）

### 聊天与健康检查

- POST `/api/chat/query` → 基于处理文档的流式对话
- GET `/api/chat/summary/{processed_doc_id}` → 文档摘要
- POST `/api/chat/test` → 模型连通性测试
- GET `/api/chat/health` → 聊天服务健康
- GET `/api/health` → 应用健康
- GET `/api/info` → 应用信息

### 日志接口

- GET `/api/logs` → 查询日志（支持 `since_id`,`limit`,`level`）
- GET `/api/logs/status` → 日志存储状态
- DELETE `/api/logs` → 清空日志

---

## 🛠️ 开发指南

### 添加新的LLM提供商

1. **实现客户端**
   ```python
   # tools/llm/custom_client.py
   from .base_client import BaseModelClient
   
   class CustomClient(BaseModelClient):
       async def chat_stream(self, messages, **kwargs):
           # 实现流式对话
           pass
   ```

2. **注册到工厂**
   ```python
   # tools/llm/client_factory.py  
   CLIENT_TYPES = {
       "custom": CustomClient,
       # ...
   }
   ```

### 添加新的PDF处理策略

1. **实现策略类**
   ```python
   # tools/pdf/strategies/custom_strategy.py
   from .base_strategy import ProcessingStrategy
   
   class CustomStrategy(ProcessingStrategy):
       async def process(self, file_path, config=None):
           # 实现文档处理逻辑
           return {
               "success": True,
               "content": "处理结果",
               "metadata": {...}
           }
   ```

2. **注册策略**
   ```python
   # tools/pdf/processor.py
   def _register_strategies(self):
       self._strategies["custom"] = CustomStrategy()
   ```

### 扩展API端点

1. **创建新的控制器**
   ```python
   # app/api/new_feature.py
   from fastapi import APIRouter, Depends
   
   router = APIRouter()
   
   @router.get("/new-endpoint")
   async def new_endpoint():
       return {"message": "Hello"}
   ```

2. **注册路由**
   ```python
   # app/main.py
   from app.api.new_feature import router as new_router
   app.include_router(new_router, prefix="/api", tags=["new"])
   ```

---

## 🔧 配置说明

### 应用配置

```python
# app/core/config.py
class Settings(BaseSettings):
    app_name: str = "PDFReader"
    app_version: str = "2.0"
    debug: bool = True
    persistence_backend: str = "sqlite"
    cors_origins: list[str] = ["http://localhost:5173","http://127.0.0.1:5173","http://localhost:3000","http://127.0.0.1:3000"]
    processed_documents_dir: str = str(BASE_DIR / "processed_documents")
    upload_dir: str = str(BASE_DIR / "uploads")
    sessions_dir: str = str(BASE_DIR / "backend/data/sessions")
    logs_dir: str = str(BASE_DIR / "backend/logs")
    database_url: str = f"sqlite+aiosqlite:///{BASE_DIR / 'backend/data/pdfreader.db'}"
    log_level: str = "INFO"
    log_max_entries: int = 10000
    log_retention_days: int = 7
    default_temperature: float = 0.7
    default_max_tokens: int = 2000
```

### 提供商配置示例

```json
{
  "name": "Ollama Local",
  "type": "openai",
  "endpoint": "http://localhost:11434",
  "api_key": "",
  "is_default": true
}
```

---

## 🚨 故障排除

### 常见问题

1. **数据库初始化失败**
   ```bash
   # 删除数据库文件重新初始化
   rm -f backend/data/pdfreader.db
   python start_backend.py
   ```

2. **导入错误**
   ```bash
   # 确保PYTHONPATH设置正确
   export PYTHONPATH=.
   python start_backend.py
   ```

3. **文件上传失败**
   ```bash
   # 检查目录权限
   mkdir -p uploads processed_documents
   chmod 755 uploads processed_documents
   ```

4. **OCR策略不可用**
   ```bash
   # 安装Tesseract
   # Ubuntu/Debian
   sudo apt-get install tesseract-ocr tesseract-ocr-chi-sim
   
   # macOS
   brew install tesseract tesseract-lang
   
   # Windows
   # 下载并安装 `https://github.com/tesseract-ocr/tesseract`
   ```

### 日志系统与调试

应用在启动时初始化统一的结构化日志系统（见 `app/core/logging.py`）：
- 控制台输出（人类可读）
- 内存缓冲（`StructuredDBHandler`，供 `/api/logs` 轮询查询）
- JSONL 按日滚动文件（`backend/logs/app.log.jsonl`）

在 `main.py` 注入 `LoggingMiddleware`，为每次请求注入 `requestId`，便于链路追踪。

常用接口：
- GET `/api/logs?level=INFO&limit=100`
- GET `/api/logs/status`
- DELETE `/api/logs`

---

## 📈 性能优化

### 建议设置

1. **数据库优化**
   ```sql
   PRAGMA journal_mode = WAL;
   PRAGMA synchronous = NORMAL;
   PRAGMA cache_size = 1000000;
   ```

2. **文件处理优化**
   - 限制PDF页数（vision策略）
   - 设置合理的DPI（OCR/vision策略）  
   - 启用异步处理

3. **内存管理**
   - 配置会话记忆限制
   - 设置文档缓存策略

---

## 🔒 安全考虑

### 部署建议

1. **API安全**
   - 配置CORS白名单
   - 添加API密钥认证
   - 限制文件上传大小

2. **数据安全**
   - 定期备份数据库
   - 加密敏感API密钥
   - 清理临时文件

---

## 🤝 贡献指南

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 更新日志

### v2.0.0 (2024-01-01)

#### 🎉 重大更新
- **完全重构**: 采用分层架构设计
- **数据库升级**: 从JSON迁移到SQLite
- **统一LLM接口**: OpenAI风格多提供商支持
- **会话记忆**: 智能对话上下文管理
- **多模态支持**: 视觉AI处理PDF图像

#### ✨ 新功能
- 提供商和模型管理API
- 端到端PDF聊天接口
- 文档处理策略可配置
- 数据迁移工具
- 完整的API文档

#### 🛠️ 技术改进
- FastAPI + SQLModel + AsyncIO
- Repository模式数据访问
- 依赖注入和服务分离
- 异步流式响应
- 错误处理和日志记录

#### 🔧 配置更新
- 环境变量配置
- 数据库连接池
- 文件存储管理
- 性能参数调优

---

## 📞 技术支持

如有技术问题或建议，请通过以下方式联系：

- 创建 Issue 报告问题
- 查看 API 文档: http://localhost:8000/docs
- 检查日志文件排查问题

---

**PDFReader Backend v2.0 - 现代化的PDF文档处理与AI对话系统** 🚀