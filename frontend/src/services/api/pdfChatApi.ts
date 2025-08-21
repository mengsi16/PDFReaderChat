/**
 * PDF聊天API（主链路）- 端到端处理
 */

import { HttpClient } from '../http/HttpClient'
import { UploadedPdfInfo, PdfChatRequest } from './types'

export class PdfChatApi {
  constructor(private http: HttpClient) {}

  /**
   * 上传PDF文件（端到端）
   */
  async upload(file: File, strategyName: string, strategyConfig?: Record<string, any>): Promise<UploadedPdfInfo> {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('strategy_name', strategyName)
    
    if (strategyConfig) {
      formData.append('strategy_config', JSON.stringify(strategyConfig))
    }

    const response = await this.http.post<UploadedPdfInfo>(
      '/pdf-chat/upload', 
      formData,
      { 
        headers: {}, // 让浏览器自动设置multipart headers
        timeout: 60000 // 上传可能需要更长时间
      }
    )
    
    return response
  }

  /**
   * 流式PDF聊天
   */
  async chatStream(args: {
    fileId: string
    message: string
    sessionId?: string
    processingStrategy?: string
    timeout?: number  // 可选的超时时间，单位：毫秒
  }): Promise<ReadableStreamDefaultReader<Uint8Array>> {
    const requestBody: PdfChatRequest = {
      fileId: args.fileId,
      message: args.message,
      sessionId: args.sessionId,
      processingStrategy: args.processingStrategy
    }

    // 为流式聊天设置更长的超时时间（默认5分钟）
    const chatTimeout = args.timeout || 300000  // 5分钟

    return await this.http.postStream('/pdf-chat', requestBody, {
      'Accept': 'text/plain'
    }, {
      timeout: chatTimeout
    })
  }
}