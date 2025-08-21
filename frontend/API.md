# PDFReader 前端 API 文档 v2.1

本文档详细说明了 PDFReader 前端应用与后端服务之间的 API 交互，包括最新的对话转发功能。所有 API 请求都通过 `/api` 路径代理到后端服务 (默认为 `http://localhost:8000`)。

## 基础配置

- **基路径**: `/api`
- **Content-Type**: `application/json` (文件上传除外)
- **命名约定**: 请求与响应字段统一采用 `camelCase`（与后端一致）。

---

## 1. PDF 对话 API (`PdfChatApi`)

负责处理核心的 PDF 上传和对话流程。

### `POST /api/pdf-chat/upload`

**上传PDF文件以进行对话**

此端点用于上传用户选择的 PDF 文件，并指定一个处理策略。后端会保存文件并返回一个唯一的 `fileId` 用于后续的对话。

- **请求体**: `FormData`
  - `file`: (File) 必需，用户选择的 PDF 文件。
  - `strategy_name`: (string) 必需，文档处理策略的名称。
  - `strategy_config`: (string, 可选) JSON 格式的字符串，包含特定策略的配置参数。
- **成功响应**: `200 OK`
  ```json
  {
    "file_id": "unique-file-identifier",
    "filename": "uploaded_document.pdf",
    "original_title": "Original Document Title",
    "file_size": 123456,
    "upload_time": "2023-10-27T10:00:00Z",
    "strategy_saved": true
  }
  ```

### `POST /api/pdf-chat`

**与PDF进行流式对话**

发送用户消息到指定的 `fileId`，与后端建立流式连接以接收大语言模型的实时响应。

- **请求体**:
  ```json
  {
    "file_id": "unique-file-identifier",
    "message": "用户的提问内容",
    "session_id": "optional-session-id",
    "processing_strategy": "optional-strategy-name"
  }
  ```
- **成功响应**: `200 OK`
  - **Content-Type**: `text/plain`
  - 响应体是一个流式文本，包含由模型生成的连续文本块。

---

## 2. 文档处理 API (`DocumentsApi`)

提供辅助性的文档处理功能。

### `POST /api/documents/process`

**处理单个文档**

与 `/pdf-chat/upload` 类似，但主要用于独立的文档处理任务，而不是完整的对话流程。

- **请求体**: `FormData` (同 `/pdf-chat/upload`)
- **成功响应**: `200 OK`
  ```json
  {
    "success": true,
    "processed_doc": {
      "id": "processed-doc-id",
      "file_id": "unique-file-identifier",
      "original_filename": "document.pdf",
      "character_count": 5000,
      "processing_strategy": "default",
      "created_at": "2023-10-27T10:00:00Z"
    }
  }
  ```

### `GET /api/documents/strategies`

**获取可用的文档处理策略**

查询后端可用的所有文档处理策略及其描述。

- **成功响应**: `200 OK`
  ```json
  {
    "success": true,
    "strategies": {
      "default": "默认的PDF处理策略...",
      "pdfplumber": "使用pdfplumber库进行提取...",
      "ocr": "使用OCR技术处理..."
    }
  }
  ```

---

## 3. 提供商管理 API (`ProvidersApi`)

管理大语言模型服务提供商（如 OpenAI, Azure 等）。

### `POST /api/providers`

**创建新的提供商**

- **请求体**: `ProviderCreateDto`
  ```json
  {
    "name": "My Custom Provider",
    "type": "openai",
    "endpoint": "https://api.openai.com/v1",
    "api_key": "sk-...",
    "is_default": false
  }
  ```
- **成功响应**: `200 OK` (返回创建的 `Provider` 对象)

### `PUT /api/providers/{providerId}`

**更新提供商信息**

- **请求体**: `Partial<ProviderCreateDto>`
- **成功响应**: `200 OK` (返回更新后的 `Provider` 对象)

### `DELETE /api/providers/{providerId}`

**删除提供商**

- **成功响应**: `204 No Content`

### `GET /api/providers`

**获取所有提供商列表**

- **成功响应**: `200 OK`
  ```json
  {
    "success": true,
    "providers": [ /* Provider 列表 */ ]
  }
  ```

### `POST /api/providers/{providerId}/test` 或 `POST /api/providers/test`

**测试提供商连接**

可以测试一个已保存的提供商，也可以发送临时配置进行测试。

- **请求体** (当测试临时配置时):
  ```json
  {
    "type": "openai",
    "endpoint": "https://api.openai.com/v1",
    "api_key": "sk-..."
  }
  ```
- **成功响应**: `200 OK`
  ```json
  {
    "success": true,
    "message": "连接成功",
    "latency_ms": 120.5
  }
  ```

---

## 4. 模型管理 API (`ModelsApi`)

管理与提供商关联的具体模型。

### `POST /api/models`

**创建新模型**

- **请求体**: `ModelCreateDto`
  ```json
  {
    "name": "GPT-4 Turbo",
    "model_id": "gpt-4-turbo",
    "provider_id": "provider-id-for-openai",
    "context_length": 128000
  }
  ```
- **成功响应**: `200 OK` (返回创建的 `Model` 对象)

### `PUT /api/models/{modelId}`

**更新模型信息**

- **请求体**: `Partial<ModelCreateDto>`
- **成功响应**: `200 OK` (返回更新后的 `Model` 对象)

### `DELETE /api/models/{modelId}`

**删除模型**

- **成功响应**: `204 No Content`

### `GET /api/models`

**获取模型列表**

- **查询参数**:
  - `provider_id`: (string, 可选) 按提供商ID过滤。
- **成功响应**: `200 OK`
  ```json
  {
    "success": true,
    "models": [ /* Model 列表 */ ]
  }
  ```

### `POST /api/models/{modelId}/activate`

**激活指定模型**

将某个模型设置为当前全局活动模型。

- **成功响应**: `204 No Content`

### `POST /api/models/{modelId}/deactivate`

**停用指定模型**

- **成功响应**: `204 No Content`

### `GET /api/active-model`

**获取当前激活的模型**

- **成功响应**: `200 OK`
  ```json
  {
    "active_model": { /* Model 对象 */ }
  }
  ```

---

## 5. 会话管理 API (`SessionsApi`)

管理历史对话会话。

### `POST /api/sessions`

**创建新会话**

- **请求体**:
  ```json
  {
    "title": "关于XXX的对话",
    "document": { /* 文档信息 */ },
    "processing_strategy": { /* 处理策略信息 */ }
  }
  ```
- **成功响应**: `200 OK` (返回创建的 `Session` 对象)

### `GET /api/sessions`

**获取所有会话列表**

- **成功响应**: `200 OK`
  ```json
  {
    "success": true,
    "sessions": [ /* Session 列表 */ ]
  }
  ```

### `GET /api/sessions/{sessionId}`

**获取单个会话详情**

- **成功响应**: `200 OK` (返回 `Session` 对象)

### `DELETE /api/sessions/{sessionId}`

**删除会话**

- **成功响应**: `204 No Content`

### `GET /api/sessions/{sessionId}/messages`

**获取会话中的消息历史**

- **查询参数**:
  - `limit`: (number, 可选) 限制返回的消息数量。
- **成功响应**: `200 OK`
  ```json
  {
    "success": true,
    "messages": [ /* Message 列表 */ ]
  }
  ```

### `POST /api/sessions/forward`

**对话转发**

将选中的消息转发到指定会话或新建会话，支持自动摘要功能。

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
- **成功响应**: `200 OK`
  ```json
  {
    "success": true,
    "targetSessionId": "session-67890",
    "forwardedCount": 3,
    "mode": "copied" // "copied" | "summarized"
  }
  ```
- **转发规则**:
  - 当消息总Token > 4096 或消息数量 > 50 或 `forceSummarize=true` 时，自动进入摘要模式
  - 摘要模式：生成一条系统消息，包含所有选中消息的摘要
  - 复制模式：原样复制所有选中消息，保留原始内容和角色
  - 所有转发消息都会包含来源信息 (`source_info` JSON) 用于追溯，例如：
    ```json
    {
      "source_session_id": "session-12345",
      "source_session_title": "原始会话",
      "mode": "summarized"
    }
    ```

---

## 6. 日志管理 API (`LogsApi`)

用于查看和管理系统日志。

### `GET /api/logs`

**获取日志列表**

- **查询参数**: `LogQueryParams`
  - `level`: (string, 可选) 日志级别 (e.g., `INFO`, `ERROR`).
  - `module`: (string, 可选) 模块名称。
  - `start_date`, `end_date`: (string, 可选) 日期范围。
  - `limit`, `offset`: (number, 可选) 分页参数。
- **成功响应**: `200 OK`
  ```json
  {
    "success": true,
    "logs": [ /* LogEntry 列表 */ ],
    "total": 100
  }
  ```

### `DELETE /api/logs`

**清空所有日志**

- **成功响应**: `204 No Content`
