<template>
  <div class="parameter-config-page">
    <div class="page-header">
      <h2>模型参数配置</h2>
      <p>调整AI模型的运行参数和工作流设置</p>
    </div>

    <!-- 当前模型信息 -->
    <div class="current-model-info" v-if="currentProvider && currentModel">
      <el-card shadow="hover">
        <template #header>
          <div class="card-header">
            <el-icon><Cpu /></el-icon>
            <span>当前模型</span>
          </div>
        </template>
        
        <div class="model-info">
          <div class="info-item">
            <div class="label">提供商:</div>
            <div class="value">{{ currentProvider.name }}</div>
          </div>
          <div class="info-item">
            <div class="label">模型:</div>
            <div class="value">{{ currentModel.name }} ({{ currentModel.modelId }})</div>
          </div>
          <div class="info-item">
            <div class="label">端点:</div>
            <div class="value endpoint">{{ currentProvider.endpoint }}</div>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 参数配置区域 -->
    <div class="config-section">
      <div class="config-container">
        <!-- 统一参数配置 -->
        <ModelSelector 
          ref="modelSelectorRef"
          @config-change="handleConfigChange"
          :provider-config="providerConfig"
        />
        
        <!-- 快速配置预设 -->
        <el-card class="preset-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><MagicStick /></el-icon>
              <span>快速配置</span>
            </div>
          </template>
          
          <div class="preset-buttons">
            <el-button 
              v-for="preset in configPresets" 
              :key="preset.name"
              @click="applyPreset(preset)"
              :type="preset.type"
              size="default"
              class="preset-btn"
            >
              <el-icon><component :is="preset.icon" /></el-icon>
              {{ preset.name }}
            </el-button>
          </div>
          
          <div class="preset-tip">
            <el-icon><InfoFilled /></el-icon>
            <span>选择预设配置可以快速设置参数</span>
          </div>
        </el-card>
      </div>
    </div>

    <!-- 配置预览和保存 -->
    <div class="config-summary">
      <el-card shadow="hover">
        <template #header>
          <div class="card-header">
            <el-icon><DocumentCopy /></el-icon>
            <span>配置摘要</span>
            <div class="header-actions">
              <el-button type="primary" @click="saveConfiguration" :loading="saving">
                <el-icon><Check /></el-icon>
                保存配置
              </el-button>
              <el-button @click="resetConfiguration">
                <el-icon><Refresh /></el-icon>
                重置
              </el-button>
            </div>
          </div>
        </template>
        
        <div class="summary-content">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="创造性 (Temperature)">
              {{ allConfig.temperature }} ({{ getTemperatureLabel(allConfig.temperature) }})
            </el-descriptions-item>
            <el-descriptions-item label="最大输出长度">
              {{ allConfig.max_tokens }}
            </el-descriptions-item>
            <el-descriptions-item label="领域关键词">
              {{ allConfig.keyword || '未设置' }}
            </el-descriptions-item>
            <el-descriptions-item label="最大迭代层数">
              {{ allConfig.max_iterations }}
            </el-descriptions-item>
            <el-descriptions-item label="每层论文数量">
              {{ allConfig.max_titles }}
            </el-descriptions-item>
            <el-descriptions-item label="配置状态">
              <el-tag :type="isConfigValid ? 'success' : 'warning'">
                {{ isConfigValid ? '配置完整' : '配置不完整' }}
              </el-tag>
            </el-descriptions-item>
          </el-descriptions>
        </div>
      </el-card>
    </div>

    <!-- 无模型提示 -->
    <div v-if="!currentProvider || !currentModel" class="no-model-warning">
      <el-alert
        title="请先选择模型"
        type="warning"
        :closable="false"
        show-icon
      >
        <template #default>
          <p>在配置参数之前，请先在提供商管理页面选择一个模型。</p>
          <el-button type="primary" @click="goToProviderModel">
            <el-icon><Link /></el-icon>
            前往选择模型
          </el-button>
        </template>
      </el-alert>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElNotification } from 'element-plus'
import { 
  Cpu, 
  Setting, 
  DocumentCopy, 
  Check, 
  Refresh,
  Link,
  MagicStick,
  InfoFilled,
  Star,
  Lightning,
  Operation,
  Edit
} from '@element-plus/icons-vue'
import ModelSelector from '../components/ModelSelector.vue'
import { useProviderStore } from '../stores/provider.js'

const router = useRouter()
const route = useRoute()

// 使用 provider store
const providerStore = useProviderStore()

// 响应式数据
const saving = ref(false)
const modelSelectorRef = ref()

// 从 store 获取当前提供商和模型
const currentProvider = computed(() => providerStore.selectedProvider)
const currentModel = computed(() => providerStore.selectedModel)

// 从 store 获取视觉能力状态
const hasVisionCapability = computed(() => providerStore.hasVisionCapability)

// 统一参数配置
const allConfig = reactive({
  temperature: 0.7,
  max_tokens: 2000,
  top_p: 0.9,
  top_k: 50,
  frequency_penalty: 0.0
})

// 提供商配置（用于传递给ModelSelector）
const providerConfig = reactive({
  endpoint: '',
  modelName: '',
  temperature: 0.7,
  max_tokens: 2000,
  top_p: 0.9,
  top_k: 50,
  frequency_penalty: 0.0
})

// 快速配置预设
const configPresets = [
  {
    name: '保守模式',
    type: 'success',
    icon: 'Star',
    config: {
      temperature: 0.2,
      max_tokens: 1500,
      top_p: 0.8,
      top_k: 30,
      frequency_penalty: 0.2
    }
  },
  {
    name: '平衡模式',
    type: 'primary',
    icon: 'Operation', 
    config: {
      temperature: 0.7,
      max_tokens: 2000,
      top_p: 0.9,
      top_k: 50,
      frequency_penalty: 0.0
    }
  },
  {
    name: '创造模式',
    type: 'warning',
    icon: 'Lightning',
    config: {
      temperature: 0.9,
      max_tokens: 3000,
      top_p: 0.95,
      top_k: 80,
      frequency_penalty: 0.0
    }
  }
]

// 计算属性
const isConfigValid = computed(() => {
  return currentProvider.value && 
         currentModel.value && 
         allConfig.temperature >= 0 && 
         allConfig.max_tokens > 0 &&
         allConfig.top_p >= 0.1 &&
         allConfig.top_k > 0 &&
         allConfig.frequency_penalty >= 0
})

// 方法
const getTemperatureLabel = (temperature) => {
  if (temperature < 0.3) return '保守'
  if (temperature < 0.7) return '平衡'
  return '创造'
}

const handleConfigChange = (config) => {
  // 统一更新所有配置
  Object.assign(allConfig, config)
  
  // 同步更新提供商配置中的模型参数
  providerConfig.temperature = config.temperature || 0.7
  providerConfig.max_tokens = config.max_tokens || 2000
  providerConfig.top_p = config.top_p || 0.9
  providerConfig.top_k = config.top_k || 50
  providerConfig.frequency_penalty = config.frequency_penalty || 0.0
}

const applyPreset = (preset) => {
  // 应用预设配置到allConfig
  Object.assign(allConfig, preset.config)
  
  // 更新ModelSelector组件
  if (modelSelectorRef.value) {
    modelSelectorRef.value.updateForm(preset.config)
  }
  
  // 同步更新提供商配置
  providerConfig.temperature = preset.config.temperature
  providerConfig.max_tokens = preset.config.max_tokens
  providerConfig.top_p = preset.config.top_p
  providerConfig.top_k = preset.config.top_k
  providerConfig.frequency_penalty = preset.config.frequency_penalty
  
  ElMessage.success(`已应用 ${preset.name} 配置`)
}

const saveConfiguration = async () => {
  if (!isConfigValid.value) {
    ElMessage.warning('配置不完整，请检查所有参数')
    return
  }

  saving.value = true
  try {
    // 保存配置到本地存储
    const configData = {
      provider: currentProvider.value,
      model: currentModel.value,
      allParams: allConfig  // 统一使用 allConfig
    }
    
    localStorage.setItem('model_config', JSON.stringify(configData))
    
    ElNotification({
      title: '配置保存成功',
      message: '模型参数配置已保存',
      type: 'success'
    })
  } catch (error) {
    ElMessage.error(`保存失败: ${error.message}`)
  } finally {
    saving.value = false
  }
}

const resetConfiguration = () => {
  Object.assign(allConfig, {
    keyword: '',
    temperature: 0.7,
    max_tokens: 2000,
    max_iterations: 4,
    max_titles: 10
  })
  
  // 更新ModelSelector组件
  if (modelSelectorRef.value) {
    modelSelectorRef.value.updateForm(allConfig)
  }
  
  // 同步更新提供商配置
  providerConfig.temperature = 0.7
  providerConfig.max_tokens = 2000
  
  ElMessage.info('配置已重置为默认值')
}

const goToProviderModel = () => {
  router.push('/providers-models')
}

// 监听 store 中选中模型的变化
watch(() => providerStore.selectedModel, (newModel) => {
  if (newModel && providerStore.selectedProvider) {
    console.log('ParameterConfigPage: 检测到模型变化', {
      model: newModel.name,
      provider: providerStore.selectedProvider.name,
      hasVisionCapability: providerStore.hasVisionCapability
    })
    
    // 更新提供商配置
    Object.assign(providerConfig, {
      endpoint: providerStore.selectedProvider.endpoint,
      modelName: newModel.modelId,
      temperature: allConfig.temperature,
      max_tokens: allConfig.max_tokens,
      top_p: allConfig.top_p,
      top_k: allConfig.top_k,
      frequency_penalty: allConfig.frequency_penalty
    })
  }
}, { immediate: true })

// 从路由参数或存储中加载配置
const loadConfiguration = async () => {
  try {
    // 如果store中没有数据，先加载providers和models
    if (!providerStore.providers.length) {
      await providerStore.loadProviders()
    }
    
    // 从路由查询参数获取提供商和模型ID
    const { providerId, modelId } = route.query
    
    if (providerId && modelId) {
      // 如果store中有该提供商，选择它
      const provider = providerStore.providers.find(p => p.id === providerId)
      if (provider) {
        providerStore.selectProvider(provider)
        
        // 加载该提供商的模型
        await providerStore.fetchModels(providerId)
        
        // 选择指定的模型
        const model = providerStore.models.find(m => m.id === modelId)
        if (model) {
          providerStore.selectModel(model)
        }
      }
    }
    
    // 尝试从本地存储加载配置
    const savedConfig = localStorage.getItem('model_config')
    if (savedConfig) {
      const config = JSON.parse(savedConfig)
      
      // 兼容新的数据结构
      if (config.allParams) {
        Object.assign(allConfig, config.allParams)
      } else {
        // 兼容旧的数据结构
        if (config.modelParams) {
          Object.assign(allConfig, config.modelParams)
        }
      }
      
      // 更新ModelSelector组件
      if (modelSelectorRef.value) {
        modelSelectorRef.value.updateForm(allConfig)
      }
      
      // 同步更新提供商配置
      providerConfig.temperature = allConfig.temperature
      providerConfig.max_tokens = allConfig.max_tokens
      providerConfig.top_p = allConfig.top_p
      providerConfig.top_k = allConfig.top_k
      providerConfig.frequency_penalty = allConfig.frequency_penalty
    }
  } catch (error) {
    console.error('加载配置失败:', error)
  }
}

// 监听路由变化
watch(() => route.query, () => {
  loadConfiguration()
}, { immediate: true })

// 生命周期
onMounted(() => {
  loadConfiguration()
})
</script>

<style scoped>
.parameter-config-page {
  padding: 24px;
  background-color: #f5f7fa;
  min-height: 100vh;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h2 {
  margin: 0 0 8px 0;
  color: #303133;
  font-size: 24px;
  font-weight: 600;
}

.page-header p {
  margin: 0;
  color: #606266;
  font-size: 14px;
}

.current-model-info {
  margin-bottom: 24px;
}

.model-info {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.info-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.label {
  font-weight: 600;
  color: #606266;
  min-width: 80px;
}

.value {
  color: #303133;
}

.value.endpoint {
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 12px;
}

.config-section {
  margin-bottom: 24px;
}

.config-container {
  max-width: 800px;
  margin: 0 auto;
}

.preset-card {
  margin-top: 20px;
}

.preset-buttons {
  display: flex;
  gap: 12px;
  justify-content: center;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.preset-btn {
  min-width: 120px;
  height: 40px;
  font-weight: 500;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.preset-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}



.preset-tip {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  color: #909399;
  font-size: 13px;
  padding: 8px;
  background-color: #f8f9fa;
  border-radius: 6px;
  border-left: 3px solid #409eff;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.header-actions {
  margin-left: auto;
  display: flex;
  gap: 8px;
}

.form-tip {
  color: #909399;
  font-size: 12px;
  margin-top: 4px;
}

.config-summary {
  margin-bottom: 24px;
}

.summary-content {
  padding: 8px 0;
}

.no-model-warning {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 200px;
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .config-container {
    max-width: 100%;
    padding: 0 16px;
  }
}

@media (max-width: 768px) {
  .parameter-config-page {
    padding: 16px;
  }
  
  .config-container {
    padding: 0 8px;
  }
  
  .preset-buttons {
    flex-direction: column;
    align-items: center;
  }
  
  .preset-btn {
    width: 100%;
    max-width: 200px;
  }
  
  .header-actions {
    flex-direction: column;
    gap: 4px;
  }
  
  .info-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
  
  .label {
    min-width: auto;
  }
}
</style>