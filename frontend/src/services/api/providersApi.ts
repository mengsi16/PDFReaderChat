/**
 * 提供商管理API
 */

import { HttpClient } from '../http/HttpClient'
import { Provider, ProviderCreateDto, TestConnectionResponse } from './types'

export class ProvidersApi {
  constructor(private http: HttpClient) {}

  /**
   * 创建提供商
   */
  async createProvider(dto: ProviderCreateDto): Promise<Provider> {
    const response = await this.http.post<{ success: boolean; provider: Provider }>('/providers', dto)
    return response.provider
  }

  /**
   * 更新提供商
   */
  async updateProvider(providerId: string, update: Partial<ProviderCreateDto>): Promise<Provider> {
    const response = await this.http.put<{ success: boolean; provider: Provider }>(`/providers/${providerId}`, update)
    return response.provider
  }

  /**
   * 删除提供商
   */
  async deleteProvider(providerId: string): Promise<void> {
    await this.http.delete(`/providers/${providerId}`)
  }

  /**
   * 获取提供商列表
   */
  async listProviders(forceRefresh = false): Promise<Provider[]> {
    const response = await this.http.get<{ success: boolean; providers: Provider[] }>('/providers', {
      params: forceRefresh ? { _t: Date.now() } : undefined
    })
    return response.providers
  }

  /**
   * 测试提供商连接
   */
  async testProvider(providerIdOrConfig: string | { type: string; endpoint: string; apiKey?: string }): Promise<TestConnectionResponse> {
    if (typeof providerIdOrConfig === 'string') {
      // 测试已存在的提供商
      return await this.http.post<TestConnectionResponse>(`/providers/${providerIdOrConfig}/test`)
    } else {
      // 测试配置
      return await this.http.post<TestConnectionResponse>('/providers/test', {
        type: providerIdOrConfig.type,
        endpoint: providerIdOrConfig.endpoint,
        apiKey: providerIdOrConfig.apiKey || ''
      })
    }
  }
}