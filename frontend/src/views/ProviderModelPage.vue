<template>
  <div class="provider-model-page">
    <div class="page-header">
      <h2>提供商与模型管理</h2>
      <p>管理AI模型提供商配置和模型选择</p>
    </div>
    
    <div class="main-content">
      <el-row :gutter="24">
        <!-- 提供商管理部分 -->
        <el-col :lg="12" :md="24">
          <ProviderManager
            ref="providerManagerRef"
            @provider-selected="handleProviderSelected"
            @providers-updated="handleProvidersUpdated"
            @provider-deleted="handleProviderDeleted"
          />
        </el-col>
        
        <!-- 模型管理部分 -->
        <el-col :lg="12" :md="24">
          <ModelManager
            ref="modelManagerRef"
            :selected-provider="selectedProvider"
            @model-selected="handleModelSelected"
            @models-updated="handleModelsUpdated"
          />
        </el-col>
      </el-row>
    </div>
    
    <!-- 当前选择状态展示 -->
    <div class="selection-status" v-if="selectedProvider || selectedModel">
      <el-card shadow="hover">
        <template #header>
          <div class="card-header">
            <el-icon><InfoFilled /></el-icon>
            <span>当前配置</span>
          </div>
        </template>
        
        <div class="status-content">
          <div class="status-item">
            <div class="label">选择的提供商:</div>
            <div class="value">
              {{ selectedProvider?.name || '未选择' }}
              <el-tag v-if="selectedProvider" type="info" size="small">
                {{ selectedProvider.type }}
              </el-tag>
            </div>
          </div>
          
          <div class="status-item" v-if="selectedProvider">
            <div class="label">API端点:</div>
            <div class="value endpoint">{{ selectedProvider.endpoint }}</div>
          </div>
          
          <div class="status-item">
            <div class="label">激活的模型:</div>
            <div class="value">
              {{ selectedModel?.name || '未选择' }}
              <el-tag v-if="selectedModel" type="success" size="small">
                {{ selectedModel.modelId }}
              </el-tag>
            </div>
          </div>
        </div>
        
        <div class="status-actions" v-if="selectedProvider && selectedModel">
          <el-button type="primary" @click="goToParameterConfig">
            <el-icon><Setting /></el-icon>
            配置模型参数
          </el-button>
          <el-button @click="testCurrentConfig" :loading="testing">
            <el-icon><Connection /></el-icon>
            测试当前配置
          </el-button>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElNotification } from 'element-plus'
import { InfoFilled, Setting, Connection } from '@element-plus/icons-vue'
import ProviderManager from '../components/ProviderManager.vue'
import ModelManager from '../components/ModelManager.vue'
import { useProviderStore } from '../stores/provider.js'
import { providersApi } from '../services/api'

// 路由
const router = useRouter()

// 使用 provider store
const providerStore = useProviderStore()

// 组件引用
const providerManagerRef = ref()
const modelManagerRef = ref()

// 响应式数据 - 从 store 获取
const selectedProvider = computed(() => providerStore.selectedProvider)
const selectedModel = computed(() => providerStore.selectedModel)
const providers = computed(() => providerStore.providers)
const models = computed(() => providerStore.models)
const testing = ref(false)

// 事件处理
const handleProviderSelected = (provider) => {
  console.log('选择了提供商:', provider)
  providerStore.selectProvider(provider)
  
  // 如果有提供商选择，通知模型管理器重新加载
  if (provider && modelManagerRef.value) {
    modelManagerRef.value.loadModels()
  }
}

const handleProvidersUpdated = (updatedProviders) => {
  // 通过 store 刷新提供商列表
  providerStore.loadProviders()
}

const handleModelSelected = (model) => {
  console.log('选择了模型:', model)
  providerStore.selectModel(model)
}

const handleModelsUpdated = (updatedModels) => {
  // 通过 store 刷新模型列表
  if (selectedProvider.value) {
    providerStore.fetchModels(selectedProvider.value.id)
  }
}

const handleProviderDeleted = (deletedProviderId) => {
  if (selectedProvider.value && selectedProvider.value.id === deletedProviderId) {
    providerStore.selectProvider(null)
    providerStore.selectModel(null)
    if (modelManagerRef.value) {
      modelManagerRef.value.clearModels()
    }
  }
}

// 跳转到参数配置页面
const goToParameterConfig = () => {
  if (!selectedProvider.value || !selectedModel.value) {
    ElMessage.warning('请先选择提供商和模型')
    return
  }
  
  // 跳转到参数配置页面，带上当前选择的提供商和模型信息
  router.push({
    path: '/configuration/parameters',
    query: {
      providerId: selectedProvider.value.id,
      modelId: selectedModel.value.id
    }
  })
}

// 测试当前配置
const testCurrentConfig = async () => {
  if (!selectedProvider.value || !selectedModel.value) {
    ElMessage.warning('请先选择提供商和模型')
    return
  }
  
  testing.value = true
  try {
    const result = await providersApi.testProvider(selectedProvider.value.id)
    
    if (result.success) {
      ElNotification({
        title: '测试成功',
        message: `${selectedProvider.value.name} - ${selectedModel.value.name} 连接正常`,
        type: 'success'
      })
    } else {
      ElMessage.error(`测试失败: ${result.message || '未知错误'}`)
    }
  } catch (error) {
    ElMessage.error(`测试失败: ${error.message}`)
  } finally {
    testing.value = false
  }
}

// 生命周期
onMounted(async () => {
  console.log('🔧 ProviderModelPage 页面挂载，开始水合状态')
  
  // 从服务器水合状态
  try {
    await providerStore.hydrateFromServer()
    
    console.log('🔧 ProviderModelPage 水合完成:', {
      provider: selectedProvider.value?.name,
      model: selectedModel.value?.name
    })
  } catch (error) {
    console.error('ProviderModelPage 水合失败:', error)
  }
})
</script>

<style scoped>
.provider-model-page {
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

.main-content {
  margin-bottom: 24px;
}

.selection-status {
  position: sticky;
  bottom: 0;
  z-index: 10;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.status-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 16px;
}

.status-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.label {
  font-weight: 600;
  color: #606266;
  min-width: 100px;
}

.value {
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.value.endpoint {
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 12px;
  word-break: break-all;
}

.status-actions {
  display: flex;
  gap: 12px;
  justify-content: flex-end;
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .main-content .el-row {
    flex-direction: column;
  }
  
  .main-content .el-col {
    margin-bottom: 24px;
  }
}

@media (max-width: 768px) {
  .provider-model-page {
    padding: 16px;
  }
  
  .status-actions {
    flex-direction: column;
  }
  
  .status-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
  
  .label {
    min-width: auto;
  }
}
</style>