<template>
  <div class="model-manager">
    <el-card class="manager-card">
      <template #header>
        <div class="card-header">
          <el-icon><Cpu /></el-icon>
          <span>模型管理</span>
          <div class="header-actions">
            <el-button 
              type="primary" 
              size="small" 
              @click="showAddDialog = true"
              :disabled="!selectedProvider"
              class="add-btn"
            >
              <el-icon><Plus /></el-icon>
              添加模型
            </el-button>
            <el-button 
              v-if="models.length > maxDisplayModels"
              size="small"
              @click="showAllModels = !showAllModels"
              class="view-all-btn"
            >
              {{ showAllModels ? '收起' : `查看全部 (${models.length})` }}
            </el-button>
          </div>
        </div>
      </template>

      <!-- 模型提示信息 -->
      <div v-if="!selectedProvider" class="no-provider-tip">
        <el-alert
          title="请先选择一个模型提供商"
          type="info"
          :closable="false"
          show-icon
        />
      </div>

      <!-- 模型列表 -->
      <div v-else-if="displayedModels.length > 0" class="models-grid">
        <div 
          v-for="model in displayedModels" 
          :key="model.id"
          :class="['model-card', { 'active': model.isActive }]"
        >
          <div class="model-header">
            <div class="model-info">
              <div class="model-name">{{ model.name }}</div>
              <div class="model-id">{{ model.modelId }}</div>
            </div>
            
            <div class="model-actions">
              <!-- 激活开关 -->
              <el-switch
                v-model="model.isActive"
                @change="(newValue) => handleModelToggle(model, newValue)"
                :loading="model.switching"
                active-color="#67c23a"
                inactive-color="#dcdfe6"
                size="small"
              />
              
              <!-- 更多操作 -->
              <el-dropdown @click.stop>
                <el-button link size="small">
                  <el-icon><MoreFilled /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item @click="editModel(model)">
                      <el-icon><Edit /></el-icon>
                      编辑
                    </el-dropdown-item>
                    <el-dropdown-item @click="testModel(model)">
                      <el-icon><Connection /></el-icon>
                      测试
                    </el-dropdown-item>
                    <el-dropdown-item 
                      @click="deleteModel(model.id)"
                      divided
                    >
                      <el-icon><Delete /></el-icon>
                      删除
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </div>
          
          <div class="model-details">
            <div class="model-description">{{ model.description || '暂无描述' }}</div>
            <div class="model-status">
              <el-tag 
                :type="getStatusType(model.status)" 
                size="small"
              >
                {{ getStatusText(model.status) }}
              </el-tag>
              <span v-if="model.isActive" class="active-badge">
                <el-icon><Check /></el-icon>
                当前使用
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- 无模型状态 -->
      <div v-else-if="selectedProvider" class="empty-state">
        <el-empty description="还没有添加任何模型">
          <el-button type="primary" @click="showAddDialog = true">
            添加第一个模型
          </el-button>
        </el-empty>
      </div>
    </el-card>

    <!-- 模型配置弹窗 -->
    <ModelConfigDialog
      v-model="showConfigDialog"
      :model="currentEditModel"
      :provider="selectedProvider"
      @save="handleSaveModel"
      @test="handleTestModel"
    />

    <!-- 添加模型弹窗 -->
    <ModelConfigDialog
      v-model="showAddDialog"
      :model="null"
      :provider="selectedProvider"
      @save="handleAddModel"
      @test="handleTestModel"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Cpu, 
  Plus, 
  MoreFilled, 
  Edit, 
  Delete, 
  Connection,
  Check
} from '@element-plus/icons-vue'
import ModelConfigDialog from './ModelConfigDialog.vue'
import { modelsApi, providersApi } from '../services/api'
import { useProviderStore } from '../stores/provider.js'

const props = defineProps({
  selectedProvider: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['model-selected', 'models-updated'])

// 使用 providerStore
const providerStore = useProviderStore()

// 响应式数据
const models = ref([])
const showConfigDialog = ref(false)
const showAddDialog = ref(false)
const currentEditModel = ref(null)
const loading = ref(false)
const showAllModels = ref(false)
const maxDisplayModels = 6

// 计算属性
const displayedModels = computed(() => {
  if (showAllModels.value || models.value.length <= maxDisplayModels) {
    return models.value
  }
  return models.value.slice(0, maxDisplayModels)
})

const activeModel = computed(() => {
  return models.value.find(model => model.isActive) || null
})

// 状态处理
const getStatusType = (status) => {
  const typeMap = {
    'available': 'success',
    'testing': 'warning', 
    'error': 'danger',
    'unknown': 'info'
  }
  return typeMap[status] || 'info'
}

const getStatusText = (status) => {
  const textMap = {
    'available': '可用',
    'testing': '测试中',
    'error': '错误',
    'unknown': '未知'
  }
  return textMap[status] || '未知'
}

// 模型操作
const handleModelToggle = async (model, newValue) => {
  if (model.switching) {
    // 如果正在切换中，恢复之前的状态
    model.isActive = !newValue
    return
  }

  const targetState = newValue
  const currentState = !newValue // 切换前的状态
  
  console.log(`模型切换: ${model.name} (${model.id}) 从 ${currentState} 到 ${targetState}`)

  // 如果要激活这个模型
  if (targetState) {
    console.log(`尝试激活模型: ${model.name} (${model.id})`)
    
    // 先取消其他模型的激活状态
    const currentActive = models.value.find(m => m.isActive && m.id !== model.id)
    if (currentActive) {
      console.log(`取消当前激活的模型: ${currentActive.name}`)
      currentActive.switching = true
      try {
        await modelsApi.deactivateModel(currentActive.id)
        currentActive.isActive = false
        
        // 同步更新 providerStore
        const updatedModels = providerStore.models.map(storeModel => ({
          ...storeModel,
          isActive: storeModel.id === currentActive.id ? false : storeModel.isActive
        }))
        providerStore.setModels(updatedModels)
        
        console.log(`成功取消激活: ${currentActive.name}`)
      } catch (error) {
        console.error(`取消激活失败:`, error)
        ElMessage.error(`取消激活失败: ${error.message}`)
        model.isActive = false // 回滚开关状态
        return
      } finally {
        currentActive.switching = false
      }
    }

    // 激活当前模型
    model.switching = true
    try {
      await modelsApi.activateModel(model.id)
      model.isActive = true
      emit('model-selected', model)
      
      // **关键修复：同步更新 providerStore 的模型激活状态**
      const updatedModels = providerStore.models.map(storeModel => ({
        ...storeModel,
        isActive: storeModel.id === model.id
      }))
      providerStore.setModels(updatedModels)
      providerStore.selectModel(model)
      
      console.log(`成功激活模型: ${model.name}`)
      // 使用nextTick确保响应式更新完成后再检查
      nextTick(() => {
        console.log('🔧 hasVisionCapability 状态:', providerStore.hasVisionCapability)
        console.log('🔧 当前激活模型的能力:', model.capabilities)
      })
      ElMessage.success(`模型 ${model.name} 已激活`)
    } catch (error) {
      console.error(`激活模型失败:`, error)
      ElMessage.error(`激活失败: ${error.message}`)
      model.isActive = false // 回滚开关状态
      emit('model-selected', null)
      // 安全地设置selectedModel
      providerStore.selectModel(null)
    } finally {
      model.switching = false
    }
  } else {
    // 取消激活
    console.log(`取消激活模型: ${model.name} (${model.id})`)
    model.switching = true
    try {
      await modelsApi.deactivateModel(model.id)
      model.isActive = false
      emit('model-selected', null)
      
      // **关键修复：同步更新 providerStore 的模型激活状态**
      const updatedModels = providerStore.models.map(storeModel => ({
        ...storeModel,
        isActive: storeModel.id === model.id ? false : storeModel.isActive
      }))
      providerStore.setModels(updatedModels)
      providerStore.selectedModel.value = null
      
      console.log(`成功取消激活模型: ${model.name}`)
      console.log('🔧 hasVisionCapability 状态:', providerStore.hasVisionCapability)
      ElMessage.info(`模型 ${model.name} 已取消激活`)
    } catch (error) {
      console.error(`取消激活失败:`, error)
      ElMessage.error(`取消激活失败: ${error.message}`)
      model.isActive = true // 回滚开关状态
    } finally {
      model.switching = false
    }
  }
}

const editModel = (model) => {
  currentEditModel.value = { ...model }
  showConfigDialog.value = true
}

const deleteModel = async (modelId) => {
  try {
    await ElMessageBox.confirm('确定要删除这个模型吗？', '确认删除', {
      type: 'warning'
    })
    
    await modelsApi.deleteModel(modelId)
    await loadModels()
    
    ElMessage.success('模型删除成功')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(`删除失败: ${error.message}`)
    }
  }
}

const testModel = async (model) => {
  try {
    model.status = 'testing'
    // 使用提供商测试API来测试模型
    const result = await providersApi.testProvider(props.selectedProvider.id)
    model.status = 'available'
    ElMessage.success(`模型测试成功: ${result.message}`)
  } catch (error) {
    model.status = 'error'
    ElMessage.error(`模型测试失败: ${error.message}`)
  }
}

// 弹窗处理
const handleSaveModel = async (modelData) => {
  try {
    await modelsApi.updateModel(currentEditModel.value.id, modelData)
    await loadModels()
    showConfigDialog.value = false
    ElMessage.success('模型更新成功')
  } catch (error) {
    ElMessage.error(`更新失败: ${error.message}`)
  }
}

const handleAddModel = async (modelData) => {
  try {
    const newModel = await modelsApi.createModel({
      ...modelData,
      providerId: props.selectedProvider.id
    })
    await loadModels()
    showAddDialog.value = false
    ElMessage.success('模型添加成功')
  } catch (error) {
    ElMessage.error(`添加失败: ${error.message}`)
  }
}

const handleTestModel = async (modelData) => {
  try {
    // 使用 providersApi 测试模型配置
    const result = await providersApi.testProvider({
      type: props.selectedProvider.type,
      endpoint: props.selectedProvider.endpoint,
      apiKey: props.selectedProvider.apiKey
    })
    ElMessage.success(`测试成功: ${result.message}`)
    return result
  } catch (error) {
    ElMessage.error(`测试失败: ${error.message}`)
    throw error
  }
}

// 数据加载
const loadModels = async () => {
  if (!props.selectedProvider) {
    models.value = []
    // 安全地同步清空 providerStore 的模型列表
    if (providerStore.models) {
      providerStore.setModels([])
    }
    return
  }

  loading.value = true
  try {
    const result = await modelsApi.listModels({ providerId: props.selectedProvider.id })
    const processedModels = result.map(model => ({
      ...model,
      switching: false // 添加切换状态标志
    }))
    
    // 更新本地状态
    models.value = processedModels
    
    // **关键修复：安全地同步更新 providerStore 的模型列表**
    if (providerStore.models) {
      providerStore.setModels(processedModels)
    }
    
    emit('models-updated', models.value)
    
    // 通知当前激活的模型
    const active = activeModel.value
    if (active) {
      emit('model-selected', active)
      // 同步设置 providerStore 的选中模型
      providerStore.selectModel(active)
    } else {
      // 如果没有激活的模型，通知父组件当前选择为null
      emit('model-selected', null)
      // 安全地设置providerStore的selectedModel
      providerStore.selectModel(null)
    }
    
    // 如果没有模型，给用户提示
    if (models.value.length === 0) {
      ElMessage.info(`提供商 ${props.selectedProvider.name} 下还没有模型，请添加一个模型`)
    }
    
    const visionModelsDebug = processedModels.filter(m => m.capabilities?.includes('vision'))
    console.log('🔧 模型列表已同步到 providerStore:', {
      modelsCount: processedModels.length,
      allModels: processedModels.map(m => ({ 
        name: m.name, 
        modelId: m.modelId, 
        capabilities: m.capabilities,
        capabilitiesRaw: m.capabilities,
        capabilitiesIncludesVision: m.capabilities?.includes('vision'),
        isActive: m.isActive 
      })),
      hasVisionModels: visionModelsDebug.length,
      visionModelsDetails: visionModelsDebug.map(m => ({
        name: m.name,
        capabilities: m.capabilities,
        hasVision: m.capabilities?.includes('vision')
      })),
      hasVisionCapability: providerStore.hasVisionCapability,
      providerStoreModelsCount: providerStore.models.value?.length
    })
    
  } catch (error) {
    console.error('加载模型列表失败:', error)
    ElMessage.error(`加载模型列表失败: ${error.message}`)
    models.value = []
    // 安全地设置providerStore的models
    if (providerStore.models) {
      providerStore.setModels([])
    }
    emit('model-selected', null)
    // 安全地设置selectedModel
    providerStore.selectModel(null)
  } finally {
    loading.value = false
  }
}

// 监听提供商变化
watch(() => props.selectedProvider, (newProvider, oldProvider) => {
  if (newProvider?.id !== oldProvider?.id) {
    loadModels()
  }
}, { deep: true })

// 生命周期
onMounted(() => {
  if (props.selectedProvider) {
    loadModels()
  }
})

// 暴露方法给父组件
defineExpose({
  loadModels,
  getActiveModel: () => activeModel.value,
  getAllModels: () => models.value
})
</script>

<style scoped>
.model-manager {
  height: 100%;
}

.manager-card {
  height: 100%;
  display: flex;
  flex-direction: column;
}

:deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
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

.no-provider-tip {
  margin: 20px 0;
}

.models-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 16px;
  padding: 8px 0;
}

.model-card {
  border: 2px solid #e4e7ed;
  border-radius: 12px;
  padding: 16px;
  transition: all 0.3s ease;
  background: white;
}

.model-card:hover {
  border-color: #409eff;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.15);
}

.model-card.active {
  border-color: #67c23a;
  background: linear-gradient(135deg, #f0f9f0 0%, #e8f5e8 100%);
}

.model-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.model-info {
  flex: 1;
  min-width: 0;
}

.model-name {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
  word-break: break-word;
}

.model-id {
  font-size: 12px;
  color: #909399;
  font-family: 'Consolas', 'Monaco', monospace;
  word-break: break-all;
}

.model-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.model-details {
  margin-top: 12px;
}

.model-description {
  font-size: 13px;
  color: #606266;
  margin-bottom: 8px;
  line-height: 1.4;
}

.model-status {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.active-badge {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #67c23a;
  font-weight: 500;
}

.empty-state {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .models-grid {
    grid-template-columns: 1fr;
    gap: 12px;
  }
  
  .model-card {
    padding: 12px;
  }
  
  .header-actions {
    flex-direction: column;
    gap: 4px;
  }
}
</style>