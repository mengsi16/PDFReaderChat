/**
 * API服务统一入口
 */

import { HttpClient } from '../http/HttpClient'
import { CaseTransformer } from '../http/CaseTransformer'
import { ProvidersApi } from './providersApi'
import { ModelsApi } from './modelsApi'
import { DocumentsApi } from './documentsApi'
import { PdfChatApi } from './pdfChatApi'
import { SessionsApi } from './sessionsApi'
import { LogsApi } from './logsApi'

// 创建默认的HTTP客户端（带转换器）
const httpClient = new HttpClient({
  baseURL: '/api',
  timeout: 30000,
  transformer: new CaseTransformer()
})

// 创建各个API实例
export const providersApi = new ProvidersApi(httpClient)
export const modelsApi = new ModelsApi(httpClient)
export const documentsApi = new DocumentsApi(httpClient)
export const pdfChatApi = new PdfChatApi(httpClient)
export const sessionsApi = new SessionsApi(httpClient)
export const logsApi = new LogsApi(httpClient)

// 导出类型
export * from './types'

// 导出HTTP客户端供特殊用途
export { httpClient }