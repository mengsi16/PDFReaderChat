/**
 * API DTO类型定义 - 前端统一使用camelCase
 */

// ========== Provider相关类型 ==========

export interface ProviderCreateDto {
  name: string
  type: string
  endpoint: string
  apiKey?: string
  isDefault?: boolean
}

export interface Provider extends ProviderCreateDto {
  id: string
  status: string
  createdAt: string
  updatedAt: string
}

// ========== Model相关类型 ==========

export interface ModelCreateDto {
  name: string
  modelId: string
  providerId: string
  contextLength?: number
  capabilities?: string[]
  tags?: string[]
  description?: string
}

export interface Model extends ModelCreateDto {
  id: string
  isActive: boolean
  status: string
  createdAt: string
  updatedAt: string
}

// ========== 文档相关类型 ==========

export interface ProcessedDoc {
  id: string
  fileId?: string
  originalFilename: string
  characterCount: number
  processingStrategy: string
  createdAt: string
}

export interface UploadedPdfInfo {
  fileId: string
  filename: string
  originalTitle: string
  fileSize: number
  uploadTime: string
  strategySaved: boolean
}

// ========== 会话相关类型 ==========

export interface Session {
  id: string
  title: string
  document: any
  processingStrategy?: any
  createdAt: string
  updatedAt: string
}

export interface Message {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: string
  seq?: number
}

// ========== 日志相关类型 ==========

export interface LogEntry {
  id?: number
  timestamp: string
  level: string
  module: string
  message: string
  ctx?: Record<string, any>
  extra?: Record<string, any>
}

export interface LogsResponse {
  success: boolean
  logs: LogEntry[]
  total: number
  sinceId?: number
}

export interface LogStatusResponse {
  success: boolean
  storedLogsCount: number
}

// ========== 通用响应类型 ==========

export interface ApiResponse<T = any> {
  success: boolean
  message?: string
  error?: string
  data?: T
}

export interface TestConnectionResponse {
  success: boolean
  status: string
  message?: string
  error?: string
  providerId?: string
}

export interface ActiveModelResponse {
  success: boolean
  activeModel?: {
    providerId: string
    modelId: string
    name: string
    capabilities?: string[]
  } | null
  message?: string
}

// ========== PDF Chat相关类型 ==========

export interface PdfChatRequest {
  fileId: string
  message: string
  sessionId?: string
  processingStrategy?: string
}

export interface DocumentProcessRequest {
  file: File
  strategyName: string
  strategyConfig?: Record<string, any>
}

// ========== 查询参数类型 ==========

export interface LogQueryParams {
  sinceId?: number
  limit?: number
  level?: string
}

export interface ModelQueryParams {
  providerId?: string
}