/**
 * 模型管理API
 */

import { HttpClient } from '../http/HttpClient'
import { Model, ModelCreateDto, ActiveModelResponse, ModelQueryParams } from './types'

export class ModelsApi {
  constructor(private http: HttpClient) {}

  /**
   * 创建模型
   */
  async createModel(dto: ModelCreateDto): Promise<Model> {
    const response = await this.http.post<{ success: boolean; model: Model }>('/models', dto)
    return response.model
  }

  /**
   * 更新模型
   */
  async updateModel(modelId: string, update: Partial<ModelCreateDto>): Promise<Model> {
    const response = await this.http.put<{ success: boolean; model: Model }>(`/models/${modelId}`, update)
    return response.model
  }

  /**
   * 删除模型
   */
  async deleteModel(modelId: string): Promise<void> {
    await this.http.delete(`/models/${modelId}`)
  }

  /**
   * 获取模型列表
   */
  async listModels(params?: ModelQueryParams): Promise<Model[]> {
    const response = await this.http.get<{ success: boolean; models: Model[] }>('/models', {
      params
    })
    return response.models
  }

  /**
   * 激活模型
   */
  async activateModel(modelId: string): Promise<void> {
    await this.http.post(`/models/${modelId}/activate`)
  }

  /**
   * 停用模型
   */
  async deactivateModel(modelId: string): Promise<void> {
    await this.http.post(`/models/${modelId}/deactivate`)
  }

  /**
   * 获取当前激活的模型
   */
  async getActiveModel(): Promise<ActiveModelResponse['activeModel']> {
    const response = await this.http.get<ActiveModelResponse>('/active-model')
    return response.activeModel
  }

  /**
   * 创建模型客户端配置快照
   */
  async createModelClientSnapshot(): Promise<any | null> {
    try {
      const response = await this.http.post<{ success: boolean; clientConfig: any }>('/create-model-client')
      return response.clientConfig
    } catch (error) {
      console.warn('创建模型客户端配置失败:', error)
      return null
    }
  }
}