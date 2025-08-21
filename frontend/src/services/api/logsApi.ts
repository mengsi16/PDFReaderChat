/**
 * 日志管理API
 */

import { HttpClient } from '../http/HttpClient'
import { LogsResponse, LogStatusResponse, LogQueryParams } from './types'

export class LogsApi {
  constructor(private http: HttpClient) {}

  /**
   * 获取日志列表
   */
  async getLogs(params?: LogQueryParams): Promise<LogsResponse> {
    return await this.http.get<LogsResponse>('/logs', { params })
  }

  /**
   * 获取日志状态
   */
  async getStatus(): Promise<LogStatusResponse> {
    return await this.http.get<LogStatusResponse>('/logs/status')
  }

  /**
   * 清空日志
   */
  async clear(): Promise<void> {
    await this.http.delete('/logs')
  }
}