/**
 * 文档处理API（辅助链路）
 */

import { HttpClient } from '../http/HttpClient'
import { ProcessedDoc } from './types'

export class DocumentsApi {
  constructor(private http: HttpClient) {}

  /**
   * 处理文档
   */
  async process(file: File, strategyName: string, strategyConfig?: Record<string, any>): Promise<ProcessedDoc> {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('strategy_name', strategyName)
    
    if (strategyConfig) {
      formData.append('strategy_config', JSON.stringify(strategyConfig))
    }

    const response = await this.http.post<{ success: boolean; processedDoc: ProcessedDoc }>(
      '/documents/process', 
      formData,
      { headers: {} } // 让浏览器自动设置multipart headers
    )
    
    return response.processedDoc
  }

  /**
   * 获取可用的处理策略
   */
  async listStrategies(): Promise<Record<string, string>> {
    try {
      const response = await this.http.get<{ success: boolean; strategies: Record<string, string> }>('/documents/strategies')
      return response.strategies
    } catch (error) {
      console.warn('获取处理策略失败，使用默认策略:', error)
      // 返回默认策略作为fallback
      return {
        'default': '默认的PDF处理策略，使用PyPDF2提取文本内容',
        'pdfplumber': '使用pdfplumber库进行PDF文本提取，支持表格和复杂布局',
        'ocr': '使用OCR技术处理图像PDF和扫描文档',
        'vision': '将PDF转换为图像，供视觉AI模型处理'
      }
    }
  }
}