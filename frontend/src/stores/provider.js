// stores/provider.js
import { defineStore } from 'pinia'
import { ref, reactive, computed } from 'vue'
import { providersApi, modelsApi } from '../services/api'

// 定义模型提供商状态管理
export const useProviderStore = defineStore('provider', () => {
  // 状态
  const providers = ref([])
  const selectedProvider = ref(null)
  const models = ref([])
  const selectedModel = ref(null)
  const selectedProviderId = ref(null) // 持久化的提供商ID
  const selectedModelId = ref(null)    // 持久化的模型ID
  const currentProviderConfig = reactive({
    providerId: '',
    endpoint: '',
    apiKey: '',
    modelName: '',
    temperature: 0.7,
    max_tokens: 2000,
    top_p: 0.9
  })
  const loading = ref(false)
  const hasVisionCapability = ref(false) // 缓存的视觉能力状态
  
  // 加载所有提供商列表
  async function loadProviders() {
    loading.value = true
    try {
      const result = await providersApi.listProviders()
      providers.value = result
      
      console.log('🔧 providerStore 加载提供商列表:', result.length, '个')
      
      return result
    } catch (error) {
      console.error('获取模型提供商列表失败:', error)
      throw error
    } finally {
      loading.value = false
    }
  }
  
  // 获取特定提供商的模型列表
  async function fetchModels(providerId) {
    loading.value = true
    try {
      const targetProviderId = providerId || selectedProvider.value?.id
      const result = await modelsApi.listModels({ providerId: targetProviderId })
      models.value = result
      
      console.log('🔧 providerStore 加载模型列表:', result.length, '个，提供商ID:', targetProviderId)
      
      // 更新视觉能力缓存
      updateVisionCapability()
      
      return result
    } catch (error) {
      console.error('获取模型列表失败:', error)
      throw error
    } finally {
      loading.value = false
    }
  }

  // 选择提供商
  function selectProvider(provider) {
    selectedProvider.value = provider
    selectedProviderId.value = provider?.id || null
    
    // 清空之前选择的模型
    selectedModel.value = null
    selectedModelId.value = null
    models.value = []
    
    // 更新当前配置
    if (provider) {
      currentProviderConfig.providerId = provider.id
      currentProviderConfig.endpoint = provider.endpoint
      currentProviderConfig.apiKey = provider.apiKey || ''
    }
    
    console.log('🔧 providerStore 选择提供商:', provider?.name, provider?.id)
  }

  // 选择模型
  function selectModel(model) {
    selectedModel.value = model
    selectedModelId.value = model?.id || null
    
    // 更新当前配置
    if (model) {
      currentProviderConfig.modelName = model.modelId
    }
    
    console.log('🔧 providerStore 选择模型:', model?.name, model?.id)
  }

  // 激活模型
  async function activateModel(modelId) {
    loading.value = true
    try {
      await modelsApi.activateModel(modelId)
      
      // 更新本地状态
      models.value.forEach(model => {
        model.isActive = model.id === modelId
      })
      
      // 设置选中的模型
      const activeModel = models.value.find(m => m.id === modelId)
      if (activeModel) {
        selectModel(activeModel)
      }
      
      // 更新视觉能力缓存
      updateVisionCapability()
      
      console.log('🔧 providerStore 激活模型:', activeModel?.name, modelId)
      
      return true
    } catch (error) {
      console.error('激活模型失败:', error)
      throw error
    } finally {
      loading.value = false
    }
  }

  // 创建提供商
  async function createProvider(providerData) {
    loading.value = true
    try {
      const result = await providersApi.createProvider(providerData)
      await loadProviders() // 重新加载列表
      return result
    } catch (error) {
      console.error('创建提供商失败:', error)
      throw error
    } finally {
      loading.value = false
    }
  }

  // 创建模型
  async function createModel(modelData) {
    loading.value = true
    try {
      const result = await modelsApi.createModel({
        ...modelData,
        providerId: selectedProvider.value?.id
      })
      
      if (selectedProvider.value) {
        await fetchModels(selectedProvider.value.id) // 重新加载模型列表
      }
      
      return result
    } catch (error) {
      console.error('创建模型失败:', error)
      throw error
    } finally {
      loading.value = false
    }
  }
  
  // 测试模型连接
  async function testConnection(config = {}) {
    loading.value = true
    try {
      const testConfig = {
        type: config.type || selectedProvider.value?.type || 'openai',
        endpoint: config.endpoint || currentProviderConfig.endpoint,
        apiKey: config.apiKey || currentProviderConfig.apiKey
      }
      
      return await providersApi.testProvider(testConfig)
    } catch (error) {
      console.error('测试连接失败:', error)
      throw error
    } finally {
      loading.value = false
    }
  }
  
  // 从服务器水合状态（恢复激活模型）
  async function hydrateFromServer() {
    loading.value = true
    try {
      console.log('🔧 providerStore 开始从服务器水合状态...')
      
      // 1. 加载提供商列表
      await loadProviders()
      
      // 2. 获取当前激活的模型
      const activeModel = await modelsApi.getActiveModel()
      if (activeModel) {
        console.log('🔧 providerStore 发现激活模型:', activeModel)
        
        // 3. 找到对应的提供商
        const provider = providers.value.find(p => p.id === activeModel.providerId)
        if (provider) {
          selectProvider(provider)
          
          // 4. 加载该提供商的模型列表
          await fetchModels(provider.id)
          
          // 5. 找到并选择激活的模型
          const model = models.value.find(m => m.id === activeModel.modelId || m.modelId === activeModel.modelId)
          if (model) {
            selectModel(model)
            console.log('🔧 providerStore 水合完成，激活模型:', model.name)
          }
        }
      } else {
        console.log('🔧 providerStore 没有激活的模型')
        
        // 如果有持久化的选择，尝试恢复
        if (selectedProviderId.value) {
          const provider = providers.value.find(p => p.id === selectedProviderId.value)
          if (provider) {
            selectProvider(provider)
            await fetchModels(provider.id)
            
            if (selectedModelId.value) {
              const model = models.value.find(m => m.id === selectedModelId.value)
              if (model) {
                selectModel(model)
              }
            }
          }
        }
      }
      
      return true
    } catch (error) {
      console.error('从服务器水合状态失败:', error)
      return false
    } finally {
      loading.value = false
    }
  }
  
  // 更新提供商配置
  function updateProviderConfig(config) {
    Object.assign(currentProviderConfig, config)
    
    // 如果提供商ID变了，更新selectedProvider
    if (config.providerId && providers.value.length > 0) {
      selectedProvider.value = providers.value.find(p => p.id === config.providerId) || null
    }
  }
  
  // 设置模型列表（用于替代直接修改 models.value）
  function setModels(newModels) {
    models.value = newModels
    
    // 自动设置当前激活的模型为选中模型
    const activeModel = newModels.find(model => model.isActive)
    if (activeModel) {
      selectedModel.value = activeModel
    } else if (selectedModel.value && !newModels.find(m => m.id === selectedModel.value.id)) {
      // 如果当前选中的模型不在新的模型列表中，清空选中状态
      selectedModel.value = null
    }
  }
  
  // 重置状态
  function resetProviderConfig() {
    Object.assign(currentProviderConfig, {
      providerId: '',
      endpoint: '',
      apiKey: '',
      modelName: '',
      temperature: 0.7,
      max_tokens: 2000,
      top_p: 0.9
    })
    selectedProvider.value = null
    selectedModel.value = null
    models.value = []
  }
  
  // 更新视觉能力缓存
  function updateVisionCapability() {
    if (!Array.isArray(models.value) || models.value.length === 0) {
      hasVisionCapability.value = false
      return
    }
    
    const activeVisionModels = models.value.filter(model => {
      if (!model || !model.capabilities) return false
      
      try {
        return model.isActive && model.capabilities.includes('vision')
      } catch (err) {
        console.warn('检查激活模型 capabilities 失败:', err, model)
        return false
      }
    })
    
    // 如果没有激活的视觉模型，检查是否有任何视觉模型
    const allVisionModels = models.value.filter(model => {
      if (!model || !model.capabilities) return false
      
      try {
        return model.capabilities.includes('vision')
      } catch (err) {
        console.warn('检查模型 capabilities 失败:', err, model)
        return false
      }
    })
    
    hasVisionCapability.value = activeVisionModels.length > 0 || allVisionModels.length > 0
    
    console.log('🔧 providerStore 更新视觉能力缓存:', {
      modelsCount: models.value.length,
      activeVisionModelsCount: activeVisionModels.length,
      allVisionModelsCount: allVisionModels.length,
      hasVisionCapability: hasVisionCapability.value
    })
  }

  // 新增：获取已激活的视觉模型列表
  const activeVisionModels = computed(() => {
    if (!Array.isArray(models.value) || models.value.length === 0) {
      return []
    }
    
    const activeVisionModelsList = models.value.filter(model => {
      if (!model || !model.capabilities) return false
      
      try {
        return model.isActive && model.capabilities.includes('vision')
      } catch (err) {
        console.warn('检查激活视觉模型 capabilities 失败:', err, model)
        return false
      }
    })
    
    console.log('🔧 providerStore activeVisionModels 计算:', {
      totalModels: models.value.length,
      activeVisionModelsCount: activeVisionModelsList.length,
      activeVisionModels: activeVisionModelsList.map(m => ({
        id: m.id,
        name: m.name,
        modelId: m.modelId,
        capabilities: Array.isArray(m.capabilities) ? [...m.capabilities] : m.capabilities,
        isActive: m.isActive
      }))
    })
    
    return activeVisionModelsList
  })
  
  return {
    // 状态
    providers,
    selectedProvider,
    selectedModel,
    models,
    selectedProviderId,
    selectedModelId,
    currentProviderConfig,
    loading,
    
    // 计算属性
    hasVisionCapability,
    activeVisionModels,
    
    // 操作
    loadProviders,
    fetchModels,
    selectProvider,
    selectModel,
    activateModel,
    createProvider,
    createModel,
    testConnection,
    updateProviderConfig,
    resetProviderConfig,
    setModels,
    hydrateFromServer,
    updateVisionCapability
  }
}, {
  persist: {
    key: 'provider-store',
    storage: localStorage,
    paths: ['selectedProviderId', 'selectedModelId', 'models']
  }
})