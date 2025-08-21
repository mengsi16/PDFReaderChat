# PDFReader 后端 API 文档 v2.1

本文档详细描述了 PDFReader 后端项目的API接口，包括最新的对话转发功能，旨在为前端开发和API消费者提供清晰、准确的参考。

## 基础信息

- **API根路径**: `/api`
- **数据格式**: 所有请求和响应主体均为 `application/json` 格式。
- **命名约定**: API字段（请求和响应）统一使用 **camelCase** 风格，例如 `fileId`。
- **认证**: 当前版本API未设置认证。
- **错误处理**: API错误将返回标准的HTTP状态码（如 `400`, `404`, `500`），响应体中通常包含 `detail` 字段以描述错误信息。

---

## 1. 文件上传与管理 (`/api`)

管理用户上传的原始PDF文件。

### 1.1 上传文件

- **Endpoint**: `POST /api/upload`
- **Content-Type**: `multipart/form-data`
- **描述**: 上传一个PDF文件。服务器会为其生成一个唯一的 `file_id` 并保存文件。
- **请求**:
  - `file`: PDF文件本身。
- **成功响应 (200 OK)**:
  ```json
  {
    "fileId": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
    "filename": "document.pdf",
    "originalTitle": "document",
    "fileSize": 1024000,
    "uploadTime": "2024-01-01T12:00:00.000Z",
    "message": "文件上传成功"
  }
  ```

### 1.2 保存文件处理策略

- **Endpoint**: `POST /api/upload/strategy`
- **描述**: 为指定文件保存一个默认的文档处理策略。
- **请求体**:
  ```json
  {
    "fileId": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
    "strategyName": "vision",
    "config": {
      "dpi": 150
    }
  }
  ```
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "message": "策略配置保存成功",
    "fileId": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
    "strategy": {
      "strategyName": "vision",
      "dpi": 150
    }
  }
  ```

### 1.3 列出所有文件

- **Endpoint**: `GET /api/files`
- **描述**: 获取所有已上传文件的列表。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "files": [
      {
        "fileId": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
        "filename": "document1.pdf",
        "originalTitle": "document1",
        "fileSize": 1024000,
        "uploadTime": "2024-01-01T12:00:00.000Z"
      },
      {
        "fileId": "b2c3d4e5-f6a7-8901-2345-67890abcdef1",
        "filename": "report.pdf",
        "originalTitle": "report",
        "fileSize": 2048000,
        "uploadTime": "2024-01-02T14:30:00.000Z"
      }
    ]
  }
  ```

### 1.4 获取单个文件信息

- **Endpoint**: `GET /api/files/{file_id}`
- **描述**: 根据 `file_id` 获取文件的详细信息。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "file": {
      "fileId": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
      "filename": "document1.pdf",
      "originalTitle": "document1",
      "fileSize": 1024000,
      "uploadTime": "2024-01-01T12:00:00.000Z"
    }
  }
  ```

### 1.5 删除文件

- **Endpoint**: `DELETE /api/files/{file_id}`
- **描述**: 删除一个文件，包括其物理存储和数据库记录。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "message": "文件删除成功",
    "fileId": "a1b2c3d4-e5f6-7890-1234-567890abcdef"
  }
  ```

---

## 2. 文档处理 (`/api/documents`)

将上传的PDF文件转换为可供LLM处理的文本或结构化数据。

### 2.1 处理上传的文档

- **Endpoint**: `POST /api/documents/process`
- **Content-Type**: `multipart/form-data`
- **描述**: 直接上传并处理一个PDF文件。
- **请求**:
  - `file`: PDF文件。
  - `strategy_name`: (form-data) 处理策略，如 `default`, `ocr`, `vision`。
  - `strategy_config`: (form-data) 策略配置的JSON字符串，例如 `'{"dpi": 150}'`。
- **成功响应 (200 OK)**:
  ```json
  {
    "processedDocId": "proc-a1b2c3d4-e5f6-7890-1234-567890abcdef",
    "originalFilename": "document.pdf",
    "characterCount": 15000,
    "processingStrategy": "vision",
    "createdAt": "2024-01-01T12:05:00.000Z",
    "message": "文档处理成功"
  }
  ```

### 2.2 通过路径处理文档

- **Endpoint**: `POST /api/documents/process-by-path`
- **描述**: 处理服务器上已存在的文件。
- **请求体**:
  ```json
  {
    "filePath": "./uploads/a1b2c3d4-e5f6-7890-1234-567890abcdef.pdf",
    "strategyName": "ocr",
    "strategyConfig": { "lang": "eng" }
  }
  ```
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "processedDocId": "proc-b2c3d4e5-f6a7-8901-2345-67890abcdef1",
    "originalFilename": "document.pdf",
    "characterCount": 18000,
    "processingStrategy": "ocr",
    "createdAt": "2024-01-01T12:10:00.000Z",
    "message": "文档处理成功"
  }
  ```

### 2.3 获取所有可用处理策略

- **Endpoint**: `GET /api/documents/strategies`
- **描述**: 返回后端支持的所有文档处理策略。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "strategies": ["default", "pdfplumber", "ocr", "vision"]
  }
  ```

### 2.4 列出所有处理后的文档

- **Endpoint**: `GET /api/documents/processed`
- **描述**: 获取所有已处理文档的元信息列表。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "documents": [
      {
        "id": "proc-a1b2c3d4-e5f6-7890-1234-567890abcdef",
        "fileId": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
        "originalFilename": "document1.pdf",
        "characterCount": 15000,
        "processingStrategy": "vision",
        "createdAt": "2024-01-01T12:05:00.000Z"
      }
    ]
  }
  ```

### 2.5 获取处理后文档的载荷

- **Endpoint**: `GET /api/documents/processed/{doc_id}/payload`
- **描述**: 获取处理后文档的具体内容（通常是纯文本）。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "payload": "这是从PDF中提取的文本内容..."
  }
  ```

---

## 3. PDF 聊天 (端到端) (`/api/pdf-chat`)

提供一个简化的流程，从上传到对话。

### 3.1 上传PDF并保存策略

- **Endpoint**: `POST /api/pdf-chat/upload`
- **Content-Type**: `multipart/form-data`
- **描述**: PDF聊天流程的第一步，上传文件并指定处理策略。
- **请求**:
  - `file`: PDF文件。
  - `strategy_name`: (form-data) 处理策略。
  - `strategy_config`: (form-data, optional) 策略配置的JSON字符串。
- **成功响应 (200 OK)**:
  ```json
  {
    "fileId": "c3d4e5f6-a7b8-9012-3456-7890abcdef12",
    "filename": "annual_report.pdf",
    "originalTitle": "annual_report",
    "fileSize": 3072000,
    "uploadTime": "2024-01-03T10:00:00.000Z",
    "strategySaved": true,
    "message": "PDF文件上传成功，策略已保存"
  }
  ```

### 3.2 开始聊天

- **Endpoint**: `POST /api/pdf-chat`
- **描述**: PDF聊天流程的第二步。后端会自动处理文档（如果需要）并根据用户问题返回流式响应。
- **请求体**:
  ```json
  {
    "fileId": "c3d4e5f6-a7b8-9012-3456-7890abcdef12",
    "message": "请总结一下这份报告的主要发现。",
    "processingStrategy": "vision", // 可选，覆盖已保存的策略
    "sessionId": "session-12345" // 可选，用于保持对话历史
  }
  ```
- **成功响应 (200 OK)**:
  - **Headers**:
    - `Content-Type`: `text/plain`
    - `X-Processed-Doc-Id`: `proc-c3d4e5f6...`
    - `X-File-Id`: `c3d4e5f6...`
    - `X-Strategy`: `vision`
  - **Body**:
    一个文本流，例如: `根据`, `报告`, `，主要`, `发现`, `是...`

### 3.3 获取PDF聊天文件信息

- **Endpoint**: `GET /api/pdf-chat/files/{file_id}/info`
- **描述**: 获取与特定PDF聊天文件相关的所有信息，包括文件详情、保存的策略和所有处理结果。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "file": {
      "fileId": "c3d4e5f6-a7b8-9012-3456-7890abcdef12",
      "filename": "annual_report.pdf",
      "originalTitle": "annual_report",
      "fileSize": 3072000,
      "uploadTime": "2024-01-03T10:00:00.000Z"
    },
    "strategy": {
      "strategy_name": "vision"
    },
    "processedDocuments": [
      {
        "docId": "proc-c3d4e5f6...",
        "strategy": "vision",
        "characterCount": 45000,
        "createdAt": "2024-01-03T10:05:00.000Z"
      }
    ]
  }
  ```

---

## 4. 模型提供商与模型管理 (`/api`)

管理后端连接的LLM服务。

### 4.1 创建提供商

- **Endpoint**: `POST /api/providers`
- **描述**: 添加一个新的LLM提供商（如Ollama, Groq等）。
- **请求体**:
  ```json
  {
    "name": "Ollama Local",
    "type": "openai", // 所有提供商统一为openai兼容类型
    "endpoint": "http://localhost:11434",
    "apiKey": "", // 如果需要的话
    "isDefault": false
  }
  ```
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "provider": {
      "id": "prov-12345",
      "name": "Ollama Local",
      "type": "openai",
      "endpoint": "http://localhost:11434",
      "apiKey": "",
      "isDefault": false,
      "status": "unknown",
      "createdAt": "2024-01-04T11:00:00.000Z",
      "updatedAt": "2024-01-04T11:00:00.000Z"
    },
    "message": "提供商创建成功"
  }
  ```

### 4.2 列出所有提供商

- **Endpoint**: `GET /api/providers`
- **描述**: 获取所有已配置的提供商列表。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "providers": [
      {
        "id": "prov-12345",
        "name": "Ollama Local",
        "type": "openai",
        "endpoint": "http://localhost:11434",
        "apiKey": "",
        "isDefault": false,
        "status": "available",
        "createdAt": "2024-01-04T11:00:00.000Z",
        "updatedAt": "2024-01-04T11:05:00.000Z"
      }
    ]
  }
  ```

### 4.3 创建模型

- **Endpoint**: `POST /api/models`
- **描述**: 在一个提供商下注册一个新模型。
- **请求体**:
  ```json
  {
    "name": "Llama3 8B",
    "modelId": "llama3:8b",
    "providerId": "prov-12345",
    "contextLength": 8192,
    "capabilities": ["chat", "vision"],
    "tags": ["local", "fast"]
  }
  ```
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "model": {
      "id": "model-abcde",
      "name": "Llama3 8B",
      "modelId": "llama3:8b",
      "providerId": "prov-12345",
      "contextLength": 8192,
      "isActive": false,
      "status": "unknown",
      "capabilities": ["chat", "vision"],
      "tags": ["local", "fast"],
      "createdAt": "2024-01-04T11:10:00.000Z"
    },
    "message": "模型创建成功"
  }
  ```

### 4.4 列出所有模型

- **Endpoint**: `GET /api/models`
- **描述**: 获取所有已注册的模型，可通过 `provider_id` 查询参数过滤。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "models": [
      {
        "id": "model-abcde",
        "name": "Llama3 8B",
        "modelId": "llama3:8b",
        "providerId": "prov-12345",
        "contextLength": 8192,
        "isActive": true,
        "status": "available",
        "capabilities": ["chat", "vision"],
        "tags": ["local", "fast"],
        "createdAt": "2024-01-04T11:10:00.000Z",
        "updatedAt": "2024-01-04T11:15:00.000Z"
      }
    ]
  }
  ```

### 4.5 激活模型

- **Endpoint**: `POST /api/models/{model_id}/activate`
- **描述**: 将一个模型设置为当前全局激活的模型。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "message": "模型激活成功",
    "modelId": "model-abcde"
  }
  ```

### 4.6 获取当前激活的模型

- **Endpoint**: `GET /api/active-model`
- **描述**: 获取当前激活的模型及其提供商的详细信息。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "activeModel": {
      "model": {
        "id": "model-abcde",
        "name": "Llama3 8B",
        "modelId": "llama3:8b",
        "providerId": "prov-12345",
        "isActive": true
      },
      "provider": {
        "id": "prov-12345",
        "name": "Ollama Local",
        "endpoint": "http://localhost:11434"
      }
    }
  }
  ```

---

## 5. 对话与摘要 (`/api/chat`)

核心的对话功能。

### 5.1 基于文档的聊天查询

- **Endpoint**: `POST /api/chat/query`
- **描述**: 基于已处理的文档进行提问，返回流式响应。
- **请求体**:
  ```json
  {
    "processedDocId": "proc-a1b2c3d4-e5f6-7890-1234-567890abcdef",
    "question": "关于这份文档，作者的主要观点是什么？",
    "modelConfig": { "temperature": 0.5 }, // 可选
    "sessionId": "session-67890" // 可选
  }
  ```
- **成功响应 (200 OK)**:
  - **Content-Type**: `text/plain`
  - **Body**: 文本流。

### 5.2 获取文档摘要

- **Endpoint**: `GET /api/chat/summary/{processed_doc_id}`
- **描述**: 请求模型为已处理的文档生成一份摘要。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "summary": "这份文档主要讨论了...",
    "docId": "proc-a1b2c3d4-e5f6-7890-1234-567890abcdef"
  }
  ```

---

## 6. 会话管理 (`/api/sessions`)

管理多轮对话的上下文历史。

### 6.1 创建会话

- **Endpoint**: `POST /api/sessions`
- **描述**: 创建一个新的对话会话。
- **请求体**:
  ```json
  {
    "title": "关于项目X的讨论",
    "document": { "fileId": "a1b2c3d4..." },
    "processingStrategy": { "strategyName": "default" }
  }
  ```
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "session": {
      "id": "session-12345",
      "title": "关于项目X的讨论",
      "document": { "fileId": "a1b2c3d4..." },
      "processingStrategy": { "strategyName": "default" },
      "createdAt": "2024-01-05T15:00:00.000Z",
      "updatedAt": "2024-01-05T15:00:00.000Z"
    },
    "message": "会话创建成功"
  }
  ```

### 6.2 列出所有会话

- **Endpoint**: `GET /api/sessions`
- **描述**: 获取所有会话的列表。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "sessions": [
      {
        "id": "session-12345",
        "title": "关于项目X的讨论",
        "document": { "fileId": "a1b2c3d4..." },
        "processingStrategy": { "strategyName": "default" },
        "createdAt": "2024-01-05T15:00:00.000Z",
        "updatedAt": "2024-01-05T15:10:00.000Z"
      }
    ]
  }
  ```

### 6.3 获取会话消息

- **Endpoint**: `GET /api/sessions/{session_id}/messages`
- **描述**: 获取指定会话的所有消息历史。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "sessionId": "session-12345",
    "messages": [
      {
        "id": "msg-1",
        "role": "user",
        "content": "你好",
        "timestamp": "2024-01-05T15:05:00.000Z",
        "seq": 1
      },
      {
        "id": "msg-2",
        "role": "assistant",
        "content": "你好！有什么可以帮助你的吗？",
        "timestamp": "2024-01-05T15:05:05.000Z",
        "seq": 2
      }
    ]
  }
  ```

### 6.4 对话转发

- **Endpoint**: `POST /api/sessions/forward`
- **描述**: 将选中的消息转发到指定会话或新建会话，支持自动摘要。
- **请求体**:
  ```json
  {
    "sourceSessionId": "session-12345",
    "messageIds": ["msg-1", "msg-2", "msg-5"],
    "targetSessionId": "session-67890", // 可选，与newSessionTitle二选一
    "newSessionTitle": "转发的对话", // 可选，与targetSessionId二选一
    "forceSummarize": false // 可选，强制摘要模式
  }
  ```
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "targetSessionId": "session-67890",
    "forwardedCount": 3,
    "mode": "copied" // "copied" | "summarized"
  }
  ```
- **转发规则**:
  - 当消息总Token > 4096 或消息数量 > 50 或 `forceSummarize=true` 时，自动进入摘要模式（Token 估算基于 tiktoken）
  - 摘要模式：生成一条系统消息，包含所有选中消息的摘要
  - 复制模式：原样复制所有选中消息，保留原始内容和角色
  - 所有转发消息都会包含来源信息（`source_info` 字段，JSON），示例：
    ```json
    {
      "source_session_id": "session-12345",
      "source_session_title": "原始会话",
      "mode": "copied",
      "origin_message_id": "msg-1"
    }
    ```

### 6.5 删除会话

- **Endpoint**: `DELETE /api/sessions/{session_id}`
- **描述**: 删除一个会话及其所有消息。
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "message": "会话删除成功",
    "sessionId": "session-12345"
  }
  ```

---

## 7. 日志与健康检查

### 7.1 获取日志

- **Endpoint**: `GET /api/logs`
- **描述**: 从内存中查询结构化日志，支持分页和级别过滤。
- **查询参数**:
  - `since_id`: (integer, optional) 从指定的日志ID之后开始获取。
  - `limit`: (integer, default 100) 返回的日志条数。
  - `level`: (string, optional) 日志级别, e.g., `INFO`, `ERROR`.
- **成功响应 (200 OK)**:
  ```json
  {
    "success": true,
    "logs": [
      {
        "id": 101,
        "timestamp": "2024-01-06T18:00:00.000Z",
        "level": "INFO",
        "module": "app.api.providers",
        "message": "获取提供商列表成功",
        "ctx": { "requestId": "req-xyz" },
        "extra": { "providerCount": 1 }
      }
    ],
    "total": 101,
    "sinceId": null
  }
  ```

### 7.2 应用健康检查

- **Endpoint**: `GET /api/health`
- **描述**: 检查后端应用的基本健康状况。
- **成功响应 (200 OK)**:
  ```json
  {
    "status": "ok",
    "version": "2.0"
  }
  ```

### 7.3 应用信息

- **Endpoint**: `GET /api/info`
- **描述**: 获取应用的版本、能力等元信息。
- **成功响应 (200 OK)**:
  ```json
  {
    "appName": "PDFReader",
    "appVersion": "2.0",
    "debug": true,
    "persistenceBackend": "sqlite",
    "capabilities": {
      "chat": true,
      "vision": true,
      "ocr": true
    }
  }
  ```
