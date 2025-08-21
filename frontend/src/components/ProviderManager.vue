<template>
  <div class="provider-manager">
    <el-card class="manager-card">
      <template #header>
        <div class="card-header">
          <el-icon><Connection /></el-icon>
          <span>模型提供商管理</span>
          <el-button 
            type="primary" 
            size="small" 
            @click="showAddDialog = true"
            class="add-btn"
          >
            <el-icon><Plus /></el-icon>
            添加提供商
          </el-button>
        </div>
      </template>

      <div class="providers-grid">
        <!-- 默认提供商 -->
        <div 
          v-for="provider in providers" 
          :key="provider.id"
          :class="['provider-card', { 'active': provider.id === selectedProviderId }]"
          @click="selectProvider(provider)"
        >
          <div class="provider-header">
            <div class="provider-icon">
              <el-icon><component :is="getProviderIcon(provider.type)" /></el-icon>
            </div>
            <div class="provider-actions" @click.stop>
              <el-dropdown>
                <el-button link size="small">
                  <el-icon><MoreFilled /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item @click="editProvider(provider)">
                      <el-icon><Edit /></el-icon>
                      编辑
                    </el-dropdown-item>
                    <el-dropdown-item 
                      @click="deleteProvider(provider.id)"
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
          
          <div class="provider-name">{{ provider.name }}</div>
          <div class="provider-endpoint">{{ formatEndpoint(provider.endpoint) }}</div>
          <div class="provider-status">
            <el-tag 
              :type="provider.status === 'active' ? 'success' : 'info'" 
              size="small"
            >
              {{ provider.status === 'active' ? '已连接' : '未连接' }}
            </el-tag>
          </div>
        </div>
      </div>
      
      <!-- 无提供商状态 -->
      <div v-if="providers.length === 0" class="empty-state">
        <el-empty description="还没有配置任何提供商">
          <el-button type="primary" @click="showAddDialog = true">
            添加第一个提供商
          </el-button>
        </el-empty>
      </div>
    </el-card>

    <!-- 提供商配置弹窗 -->
    <ProviderConfigDialog
      v-model="showConfigDialog"
      :provider="currentEditProvider"
      @save="handleSaveProvider"
      @test="handleTestProvider"
    />

    <!-- 添加提供商弹窗 -->
    <ProviderConfigDialog
      v-model="showAddDialog"
      :provider="null"
      @save="handleAddProvider"
      @test="handleTestProvider"
    />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { 
  Connection, 
  Plus, 
  MoreFilled, 
  Edit, 
  Delete,
  Monitor,
  Cpu,
  Platform,
  Setting
} from '@element-plus/icons-vue'
import ProviderConfigDialog from './ProviderConfigDialog.vue'
import { providersApi } from '../services/api'

const emit = defineEmits(['provider-selected', 'providers-updated', 'provider-deleted'])

// 响应式数据
const providers = ref([])
const selectedProviderId = ref(null)
const showConfigDialog = ref(false)
const showAddDialog = ref(false)
const currentEditProvider = ref(null)
const loading = ref(false)

// 获取提供商图标
const getProviderIcon = (type) => {
  const iconMap = {
    'ollama': 'Monitor',
    'openai': 'Platform', 
    'zhipu': 'Cpu',
    'moonshot': 'Platform',
    'custom': 'Setting'
  }
  return iconMap[type] || 'Setting'
}

// 格式化端点显示
const formatEndpoint = (endpoint) => {
  if (!endpoint) return '未配置'
  try {
    const url = new URL(endpoint)
    return `${url.hostname}${url.port ? ':' + url.port : ''}`
  } catch {
    return endpoint.length > 30 ? endpoint.substring(0, 30) + '...' : endpoint
  }
}

// 选择提供商
const selectProvider = (provider) => {
  selectedProviderId.value = provider.id
  emit('provider-selected', provider)
}

// 编辑提供商
const editProvider = (provider) => {
  currentEditProvider.value = { ...provider }
  showConfigDialog.value = true
}

// 删除提供商
const deleteProvider = async (providerId) => {
  try {
    await ElMessageBox.confirm('确定要删除这个提供商吗？', '确认删除', {
      type: 'warning'
    })
    
    await providersApi.deleteProvider(providerId)
    await loadProviders()
    
    // 如果删除的是当前选中的，清空选择
    if (selectedProviderId.value === providerId) {
      selectedProviderId.value = null
      emit('provider-selected', null)
    }
    
    emit('provider-deleted', providerId) // 通知父组件
    ElMessage.success('提供商删除成功')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(`删除失败: ${error.message}`)
    }
  }
}

// 保存提供商
const handleSaveProvider = async (providerData) => {
  try {
    await providersApi.updateProvider(currentEditProvider.value.id, providerData)
    await loadProviders()
    showConfigDialog.value = false
    ElMessage.success('提供商更新成功')
  } catch (error) {
    ElMessage.error(`更新失败: ${error.message}`)
  }
}

// 添加提供商
const handleAddProvider = async (providerData) => {
  try {
    const newProvider = await providersApi.createProvider(providerData)
    await loadProviders()
    showAddDialog.value = false
    
    // 自动选择新添加的提供商
    selectProvider(newProvider)
    
    ElMessage.success('提供商添加成功')
  } catch (error) {
    ElMessage.error(`添加失败: ${error.message}`)
  }
}

// 测试提供商连接
const handleTestProvider = async (providerData) => {
  try {
    const result = await providersApi.testProvider(providerData)
    ElMessage.success(`连接测试成功: ${result.message}`)
    return result
  } catch (error) {
    ElMessage.error(`连接测试失败: ${error.message}`)
    throw error
  }
}

// 加载提供商列表
const loadProviders = async () => {
  loading.value = true
  try {
    const result = await providersApi.listProviders()
    providers.value = result
    
    // 如果没有选中的提供商且有可用提供商，选择第一个
    if (!selectedProviderId.value && result.length > 0) {
      selectProvider(result[0])
    }
    
    emit('providers-updated', result)
  } catch (error) {
    console.error('加载提供商列表失败:', error)
    // 使用默认提供商作为fallback
    providers.value = getDefaultProviders()
  } finally {
    loading.value = false
  }
}

// 获取默认提供商列表
const getDefaultProviders = () => {
  return [
    {
      id: 'ollama-default',
      name: 'Ollama (本地)',
      type: 'ollama',
      endpoint: 'http://localhost:11434/api',
      apiKey: '',
      status: 'inactive',
      isDefault: true
    },
    {
      id: 'openai-default', 
      name: 'OpenAI',
      type: 'openai',
      endpoint: 'https://api.openai.com/v1/',
      apiKey: '',
      status: 'inactive',
      isDefault: true
    },
    {
      id: 'zhipu-default',
      name: '智谱AI',
      type: 'zhipu', 
      endpoint: 'https://open.bigmodel.cn/api/paas/v4',
      apiKey: '',
      status: 'inactive',
      isDefault: true
    }
  ]
}

// 生命周期
onMounted(() => {
  loadProviders()
})

// 暴露方法给父组件
defineExpose({
  loadProviders,
  selectProvider,
  getSelectedProvider: () => providers.value.find(p => p.id === selectedProviderId.value)
})
</script>

<style scoped>
.provider-manager {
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

.add-btn {
  margin-left: auto;
}

.providers-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
  padding: 8px 0;
}

.provider-card {
  border: 2px solid #e4e7ed;
  border-radius: 12px;
  padding: 16px;
  cursor: pointer;
  transition: all 0.3s ease;
  background: white;
}

.provider-card:hover {
  border-color: #409eff;
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.15);
}

.provider-card.active {
  border-color: #409eff;
  background: linear-gradient(135deg, #f0f7ff 0%, #e6f4ff 100%);
}

.provider-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.provider-icon {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 16px;
}

.provider-actions .el-button {
  color: #909399;
}

.provider-name {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.provider-endpoint {
  font-size: 12px;
  color: #909399;
  margin-bottom: 12px;
  font-family: 'Consolas', 'Monaco', monospace;
}

.provider-status {
  display: flex;
  justify-content: flex-end;
}

.empty-state {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .providers-grid {
    grid-template-columns: 1fr;
    gap: 12px;
  }
  
  .provider-card {
    padding: 12px;
  }
}
</style>