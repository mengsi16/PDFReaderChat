# PDFReader · AI 驱动的 PDF 智能对话系统

一个端到端的 PDF 文档理解与对话应用：上传 PDF → 选择处理策略 → 与模型进行流式对话。项目采用前后端分离架构（Backend: FastAPI + SQLite；Frontend: Vue 3 + Vite + Element Plus），内置提供商/模型管理、会话记忆、结构化日志等能力。

## ✨ 功能特性

- 多策略文档处理：default / pdfplumber / ocr / vision，可按文件保存策略配置
- OpenAI 风格的统一 LLM 客户端：支持 OpenAI、Ollama、智谱等，运行时热切换
- PDF 对话与摘要：基于处理结果的单轮问答与一键摘要，文本流式返回
- 会话与记忆：最近 N 轮 + 摘要式记忆管理，持久化到数据库
- 提供商与模型管理：创建/编辑/激活/停用，生成客户端配置快照
- 结构化日志：控制台 + 内存缓冲 + JSONL 文件，内置日志查询接口

## �️ 架构与目录

后端采用分层架构（API → Services → Repositories → Database，配套 Tools），前端通过 Vite 开发服务器代理到后端。

```
PDFReader/
├─ backend/
│  ├─ app/
│  │  ├─ api/                # 控制器：upload/documents/pdf_chat/providers/sessions/logs
│  │  ├─ core/               # 配置、依赖注入、日志
│  │  ├─ database/           # 连接与初始化
│  │  ├─ models/             # SQLModel 表定义
│  │  ├─ repositories/       # Repository 接口与实现
│  │  └─ services/           # 业务服务层
│  ├─ tools/                 # LLM 客户端与 PDF 策略
│  ├─ migrations/            # JSON→SQLite 迁移脚本
│  ├─ data/                  # 数据库/迁移输入等
│  ├─ uploads/               # 上传原始 PDF
│  ├─ processed_documents/   # 处理后的文本/载荷
│  ├─ logs/                  # JSONL 日志
│  ├─ requirements.txt
│  └─ start_backend.py
├─ frontend/
│  ├─ public/
│  ├─ src/                   # Vue 3 + Element Plus + Pinia + Vue Router
│  ├─ package.json
│  └─ vite.config.js         # 开发端口 3000，/api 代理至 http://localhost:8000
└─ README.md
```

## 🧭 可视化图谱

> 以下使用 Mermaid 绘制，VS Code/Chrome/GitHub 均可直接预览。

### 数据流图（端到端）

```mermaid
graph LR
    A[用户] --> B["前端 Web 应用 (Vue 3)"]
    B --> C["/api/* 请求"]
    C --> D["FastAPI 控制器层 (app/api)"]
    D --> E["服务层 Services (app/services)"]
    E --> F["数据访问层 Repositories (app/repositories)"]
    F --> G[("SQLite 数据库")]
    E --> H["LLM 客户端 (OpenAI/Ollama/智谱)"]
    E --> I["PDF 处理策略 (default/pdfplumber/ocr/vision)"]
    I --> J["processed_documents/id.txt"]
    D --> K[结构化日志]
    K --> L["日志文件 logs/app.log.jsonl"]
    B <-. "文本流/事件" .-> D
```

### PDF 聊天时序图（上传→处理→对话/流式）

```mermaid
sequenceDiagram
		participant U as User
		participant FE as Frontend (Vue)
		participant API as Backend (FastAPI)
		participant S as Service
		participant R as Repo/DB
		participant P as PDFProcessor
		participant LLM as LLM Client

		U->>FE: 选择 PDF 文件
		FE->>API: POST /api/pdf-chat/upload (multipart)
		API->>S: 保存文件与策略
		S->>R: insert File + Strategy
		R-->>S: OK (fileId)
		S-->>API: 上传结果 (fileId, meta)
		API-->>FE: 200 JSON

		U->>FE: 输入问题
		FE->>API: POST /api/pdf-chat (text stream)
		API->>S: ensure processedDoc
		S->>P: process(file, strategy)
		P-->>S: processedDocId + payloadPath
		S->>LLM: chat(messages, context from payload)
		loop 生成令牌
				LLM-->>S: token chunk
				S-->>FE: text chunk (stream)
		end
		S->>R: append SessionMessage
```

### 核心数据模型类图

## 🔁 对话转发功能（多消息选择 ➜ 复制/摘要 ➜ 目标会话）

在任意会话中进入“选择模式”，可勾选多条消息并“转发”到已有会话或新建会话：

- 支持非连续多选，末尾拼接到目标会话
- 两种模式：
	- 复制模式 copied（默认）
	- 摘要模式 summarized（自动触发或手动强制）
- 触发摘要的条件（其一满足即可）：
	- 选中消息 Token 总数 > 4096（tiktoken 估算）
	- 选中消息数量 > 50
	- 前端请求 `forceSummarize = true`
- 来源追溯：转发生成的消息写入 `source_info`（JSON），例如：
	`{ "source_session_id": "...", "source_session_title": "原始会话", "mode": "copied|summarized", "origin_message_id": "msg-..." }`

### 时序图（选择消息 ➜ 触发转发 ➜ 写入目标会话）

```mermaid
sequenceDiagram
		participant FE as 前端 (聊天界面)
		participant API as 后端 API (/api/sessions)
		participant SessionSvc as SessionService
		participant ChatSvc as ChatService
		participant Repo as SessionRepository/DB
		participant LLM as 大语言模型

		FE->>FE: 进入选择模式, 勾选多条消息
		FE->>API: POST /api/sessions/forward (sourceSessionId, messageIds, targetSessionId|newSessionTitle, forceSummarize?)
		API->>SessionSvc: forward_messages(dto)
		SessionSvc->>Repo: 校验/加载源会话与目标会话
		SessionSvc->>Repo: 批量读取消息 get_messages_by_ids
		SessionSvc->>ChatSvc: 估算Token estimate_tokens_for_messages
		alt 触发摘要 (Token>阈值 或 数量>阈值 或 强制)
				SessionSvc->>ChatSvc: summarize_messages_for_forwarding(messages, sourceTitle)
				ChatSvc->>LLM: 调用模型生成摘要
				LLM-->>ChatSvc: 摘要文本
				SessionSvc->>Repo: 追加一条 system 消息 (content=摘要, source_info=来源)
		else 直接复制
				SessionSvc->>Repo: 批量克隆并插入消息 (为每条填充 source_info)
		end
		Repo-->>SessionSvc: 返回写入结果
		SessionSvc-->>API: { targetSessionId, mode, forwardedCount }
		API-->>FE: 返回成功, 前端刷新目标会话
```

### API 速览（Sessions ➜ Forward）

- 路由：`POST /api/sessions/forward`
- 请求体：
	```json
	{
		"sourceSessionId": "session-12345",
		"messageIds": ["msg-1", "msg-2", "msg-5"],
		"targetSessionId": "session-67890",   
		"newSessionTitle": "转发的对话",       
		"forceSummarize": false                 
	}
	```
- 成功响应：
	```json
	{
		"success": true,
		"targetSessionId": "session-67890",
		"forwardedCount": 3,
		"mode": "copied"  
	}
	```

更多细节见：
- 后端接口详解：`backend/API.md`（Sessions › /api/sessions/forward）
- 前端交互说明：`frontend/README.md` 与 `frontend/API.md`

```mermaid
classDiagram
		class Provider {
			+str id
			+str name
			+str type
			+str endpoint
			+str apiKey
			+bool isDefault
			+str status
			+datetime createdAt
			+datetime updatedAt
		}

		class Model {
			+str id
			+str name
			+str modelId
			+str providerId
			+int contextLength
			+bool isActive
			+str status
			+list capabilities
			+list tags
			+datetime createdAt
			+datetime updatedAt
		}

		class File {
			+str id
			+str filename
			+str originalTitle
			+int fileSize
			+datetime uploadTime
		}

		class Strategy {
			+str fileId
			+json config
			+datetime createdAt
			+datetime updatedAt
		}

		class ProcessedDocument {
			+str id
			+str fileId
			+str originalFilename
			+str processedPath
			+int characterCount
			+str processingStrategy
			+datetime createdAt
		}

		class Session {
			+str id
			+str title
			+json document
			+json processingStrategy
			+datetime createdAt
			+datetime updatedAt
		}

		class SessionMessage {
			+str id
			+str sessionId
			+str role
			+str content
			+datetime timestamp
			+int seq
		}

		Provider "1" --> "many" Model : owns
		File "1" --> "1" Strategy : has
		File "1" --> "many" ProcessedDocument : produces
		Session "1" --> "many" SessionMessage : contains
```

## ✅ 环境要求

- Python 3.8+（推荐 3.10+）
- Node.js 18+（前端）
- SQLite 3.x（内置）
- 可选：Tesseract OCR、Poppler（仅当启用 OCR/vision 策略时）

## 🚀 快速开始（Windows 与跨平台）

后端与前端需分别启动。端口默认：Backend 8000，Frontend 3000（可在 `frontend/vite.config.js` 调整）。

### 1) 启动后端（FastAPI）

- Windows（cmd）：
```bat
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python start_backend.py
```

- macOS/Linux：
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python start_backend.py
```

启动成功后访问：http://localhost:8000/docs

### 2) 启动前端（Vite + Vue 3）

```bash
cd frontend
npm install
npm run dev
```

打开：http://localhost:3000（已通过代理将 /api 转发到 http://localhost:8000）

## 🔧 配置（backend/.env）

创建 `backend/.env`（可选，默认值已内置）：

```env
# 应用
APP_NAME="PDFReader"
APP_VERSION="2.0"
DEBUG=true
PERSISTENCE_BACKEND=sqlite

# CORS（需包含前端开发端口）
CORS_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000","http://localhost:5173","http://127.0.0.1:5173"]

# 数据库
DATABASE_URL=sqlite+aiosqlite:///./backend/data/pdfreader.db

# 目录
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

说明：模型提供商与模型本身通过前端页面或 API 管理，无需在 .env 中硬编码密钥；如需使用 OpenAI 等，可在“提供商与模型”页面配置。

## 📦 数据迁移（从旧 JSON 升级）

项目可将旧版 JSON 数据迁移至 SQLite。首次启动时若检测到数据库为空，也会尝试自动迁移。

- Windows（在 backend 目录）：
```bat
python -m migrations.json_to_sqlite --backup --data-dir .\data
python -m migrations.json_to_sqlite --data-dir .\data
```

- macOS/Linux：
```bash
python -m migrations.json_to_sqlite --backup --data-dir ./data
python -m migrations.json_to_sqlite --data-dir ./data
```

## 🧭 使用指南（核心流程）

1) 在“提供商与模型”中创建提供商并添加模型，激活要使用的模型
2) 在“PDF 对话”上传 PDF（会同时保存策略：default/pdfplumber/ocr/vision）
3) 发送问题，前端以文本流显示模型响应
4) 可在“系统日志”查看实时结构化日志，便于排障

更多接口细节与前端交互请见：
- 后端 API 文档：`backend/API.md`（或在线 Swagger：/docs）
- 前端 API 文档：`frontend/API.md`

## 🔍 常见问题排查

- 前端访问 3000 端口但接口 404/跨域：确认后端 8000 正常、`vite.config.js` 代理 `/api` 存在、`.env` 的 CORS_ORIGINS 覆盖 3000/5173
- OCR 报错或识别为空：安装 Tesseract 与语言包，并在策略配置中指定语言；vision 策略需 Poppler 或合适的图像依赖
- 数据库文件未生成/为空：检查 `DATABASE_URL`、运行目录（建议在 backend 目录下启动）、查看 `backend/logs/app.log.jsonl`
- 端口占用：修改 `frontend/vite.config.js` 的 `server.port` 或后端启动端口

## 🤝 贡献

欢迎 PR 与 Issue。建议：
- 保持分层边界清晰（API/Service/Repo/DB）
- 变更公共行为时更新相应文档与最小化测试
- 遵循现有代码风格与依赖管理（requirements.txt / package.json）

## 📜 许可证

本项目以 MIT 许可证开源。详情参见仓库中的 LICENSE 文件。

---

PDFReader · 现代化的 PDF 文档处理与 AI 对话系统