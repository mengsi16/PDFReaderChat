/**
 * HTTP客户端 - 统一的HTTP请求处理
 * 支持超时、错误统一化、流式响应、可注入转换器
 */

import { CaseTransformer } from './CaseTransformer'

export interface HttpConfig {
  timeout?: number
  headers?: Record<string, string>
  baseURL?: string
  transformer?: CaseTransformer
}

export interface RequestConfig extends HttpConfig {
  params?: Record<string, any>
  responseType?: 'json' | 'text' | 'blob' | 'stream'
}

export class HttpClient {
  private baseURL: string
  private timeout: number
  private defaultHeaders: Record<string, string>
  private transformer: CaseTransformer

  constructor(config: HttpConfig = {}) {
    this.baseURL = config.baseURL || '/api'
    this.timeout = config.timeout || 30000
    this.defaultHeaders = config.headers || { 'Content-Type': 'application/json' }
    this.transformer = config.transformer || new CaseTransformer()
  }

  /**
   * GET请求
   */
  async get<T>(url: string, config: RequestConfig = {}): Promise<T> {
    const response = await this.request('GET', url, undefined, config)
    return this.parseResponse<T>(response, config.responseType)
  }

  /**
   * POST请求
   */
  async post<T>(url: string, body?: any, config: RequestConfig = {}): Promise<T> {
    const response = await this.request('POST', url, body, config)
    return this.parseResponse<T>(response, config.responseType)
  }

  /**
   * PUT请求
   */
  async put<T>(url: string, body?: any, config: RequestConfig = {}): Promise<T> {
    const response = await this.request('PUT', url, body, config)
    return this.parseResponse<T>(response, config.responseType)
  }

  /**
   * DELETE请求
   */
  async delete<T>(url: string, config: RequestConfig = {}): Promise<T> {
    const response = await this.request('DELETE', url, undefined, config)
    return this.parseResponse<T>(response, config.responseType)
  }

  /**
   * 流式POST请求
   */
  async postStream(
    url: string, 
    body: any, 
    headers: Record<string, string> = {},
    config: { timeout?: number } = {}
  ): Promise<ReadableStreamDefaultReader<Uint8Array>> {
    const fullUrl = this.buildUrl(url)
    
    // 转换请求体为snake_case
    const transformedBody = this.shouldTransform(body) 
      ? this.transformer.toSnake(body) 
      : body

    // 使用自定义超时时间，默认为实例超时时间
    const timeoutMs = config.timeout || this.timeout

    const response = await fetch(fullUrl, {
      method: 'POST',
      headers: {
        ...this.defaultHeaders,
        ...headers,
        'Accept': 'text/plain'
      },
      body: JSON.stringify(transformedBody),
      signal: AbortSignal.timeout(timeoutMs)
    })

    if (!response.ok) {
      const errorText = await response.text()
      throw new Error(`HTTP ${response.status}: ${response.statusText} - ${errorText}`)
    }

    if (!response.body) {
      throw new Error('Response body is null for stream request')
    }

    return response.body.getReader()
  }

  /**
   * 核心请求方法
   */
  private async request(
    method: string,
    url: string,
    body?: any,
    config: RequestConfig = {}
  ): Promise<Response> {
    const fullUrl = this.buildUrl(url, config.params)
    
    const headers = {
      ...this.defaultHeaders,
      ...config.headers
    }

    // 处理请求体转换
    let requestBody: string | FormData | undefined
    if (body) {
      if (body instanceof FormData) {
        // FormData不做转换，移除Content-Type让浏览器自动设置
        delete headers['Content-Type']
        requestBody = body
      } else if (typeof body === 'object') {
        // JSON对象转换为snake_case
        const transformedBody = this.shouldTransform(body) 
          ? this.transformer.toSnake(body) 
          : body
        requestBody = JSON.stringify(transformedBody)
      } else {
        requestBody = String(body)
      }
    }

    const response = await fetch(fullUrl, {
      method,
      headers,
      body: requestBody,
      signal: AbortSignal.timeout(config.timeout || this.timeout)
    })

    if (!response.ok) {
      await this.handleError(response)
    }

    return response
  }

  /**
   * 解析响应
   */
  private async parseResponse<T>(response: Response, responseType?: string): Promise<T> {
    if (responseType === 'stream') {
      return response as any
    }

    let data: any
    
    if (responseType === 'text') {
      data = await response.text()
    } else if (responseType === 'blob') {
      data = await response.blob()
    } else {
      // 默认JSON解析
      const text = await response.text()
      if (text) {
        data = JSON.parse(text)
      } else {
        data = null
      }
    }

    // 转换响应为camelCase（除非是二进制数据）
    if (data && typeof data === 'object' && responseType !== 'blob') {
      data = this.transformer.toCamel(data)
    }

    return data
  }

  /**
   * 构建完整URL
   */
  private buildUrl(path: string, params?: Record<string, any>): string {
    let fullUrl = path.startsWith('http') ? path : `${this.baseURL}${path}`
    
    if (params) {
      const searchParams = new URLSearchParams()
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          // 参数名转换为snake_case
          const snakeKey = this.transformer.toSnakeCase(key)
          searchParams.append(snakeKey, String(value))
        }
      })
      const paramString = searchParams.toString()
      if (paramString) {
        fullUrl += (fullUrl.includes('?') ? '&' : '?') + paramString
      }
    }

    return fullUrl
  }

  /**
   * 错误处理
   */
  private async handleError(response: Response): Promise<never> {
    let errorMessage: string
    
    try {
      const errorData = await response.json()
      errorMessage = errorData.detail || errorData.message || response.statusText
    } catch {
      errorMessage = response.statusText || 'Request failed'
    }

    throw new Error(`HTTP ${response.status}: ${errorMessage}`)
  }

  /**
   * 判断是否需要转换
   */
  private shouldTransform(data: any): boolean {
    return data && typeof data === 'object' && !(data instanceof FormData) && !(data instanceof Blob)
  }
}

// 默认实例
export const httpClient = new HttpClient()