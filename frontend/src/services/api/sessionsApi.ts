/**
 * 会话管理API
 */

import { HttpClient } from '../http/HttpClient'
import { Session, Message } from './types'

export class SessionsApi {
  constructor(private http: HttpClient) {}

  /**
   * 创建会话
   */
  async createSession(args: {
    title: string
    document: any
    processingStrategy?: any
  }): Promise<Session> {
    const response = await this.http.post<{ success: boolean; session: Session }>('/sessions', {
      title: args.title,
      document: args.document,
      processingStrategy: args.processingStrategy
    })
    return response.session
  }

  /**
   * 获取会话列表
   */
  async listSessions(): Promise<Session[]> {
    const response = await this.http.get<{ success: boolean; sessions: Session[] }>('/sessions')
    return response.sessions
  }

  /**
   * 获取会话详情
   */
  async getSession(sessionId: string): Promise<Session> {
    const response = await this.http.get<{ success: boolean; session: Session }>(`/sessions/${sessionId}`)
    return response.session
  }

  /**
   * 更新会话
   */
  async updateSession(sessionId: string, update: Partial<Session>): Promise<Session> {
    const response = await this.http.put<{ success: boolean; session: Session }>(`/sessions/${sessionId}`, update)
    return response.session
  }

  /**
   * 删除会话
   */
  async deleteSession(sessionId: string): Promise<void> {
    await this.http.delete(`/sessions/${sessionId}`)
  }

  /**
   * 添加消息到会话
   */
  async addMessage(sessionId: string, role: 'user' | 'assistant' | 'system', content: string): Promise<void> {
    await this.http.post(`/sessions/${sessionId}/messages`, {
      role,
      content
    })
  }

  /**
   * 获取会话消息
   */
  async getMessages(sessionId: string, limit?: number): Promise<Message[]> {
    const response = await this.http.get<{ success: boolean; messages: Message[] }>(
      `/sessions/${sessionId}/messages`,
      { params: limit ? { limit } : undefined }
    )
    return response.messages
  }

  /**
   * 清空会话消息
   */
  async clearMessages(sessionId: string): Promise<void> {
    await this.http.delete(`/sessions/${sessionId}/messages`)
  }

  /**
   * 对话转发
   */
  async forwardMessages(args: {
    sourceSessionId: string
    messageIds: string[]
    targetSessionId?: string
    newSessionTitle?: string
    forceSummarize?: boolean
  }): Promise<{ targetSessionId: string; forwardedCount: number; mode: 'copied' | 'summarized' }> {
    const resp = await this.http.post<{ success: boolean; targetSessionId: string; forwardedCount: number; mode: 'copied' | 'summarized' }>(
      '/sessions/forward',
      args
    )
    return { targetSessionId: resp.targetSessionId, forwardedCount: resp.forwardedCount, mode: resp.mode }
  }
}