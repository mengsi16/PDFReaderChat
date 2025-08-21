<template>
  <el-card class="strategy-card">
    <template #header>
      <div class="card-header">
        <el-icon><Setting /></el-icon>
        <span>文档处理策略</span>
      </div>
    </template>

    <div class="strategy-content">
      <!-- 文件类型指示 -->
      <div class="file-type-indicator" v-if="fileType">
        <el-tag :type="getFileTypeTagType(fileType)" size="large">
          <el-icon><Document /></el-icon>
          {{ getFileTypeDisplayName(fileType) }}
        </el-tag>
      </div>

      <!-- PDF处理策略选择 -->
      <div v-if="fileType === 'pdf'" class="strategy-section">
        <el-form label-width="120px">
          <el-form-item label="处理策略">
            <el-radio-group v-model="selectedStrategy" @change="handleStrategyChange" class="strategy-radio-group">
              <div class="strategy-option" :class="{ 'strategy-selected': selectedStrategy === 'default' }">
                <div class="strategy-header-row">
                  <el-radio value="default" class="strategy-radio">
                    <span class="strategy-label">默认文本提取</span>
                  </el-radio>
                  <el-tag size="small" type="success">推荐</el-tag>
                </div>
                <div class="strategy-details">
                  <div class="strategy-description">
                    适用于纯文本PDF，处理速度快，资源消耗低
                  </div>
                  <div class="strategy-note">
                    <el-icon><Warning /></el-icon>
                    无法处理图片和扫描文档
                  </div>
                </div>
              </div>
              
              <div class="strategy-option" :class="{ 'strategy-selected': selectedStrategy === 'vision', 'strategy-disabled': !hasVisionModel }">
                <div class="strategy-header-row">
                  <el-radio 
                    value="vision" 
                    class="strategy-radio"
                    :disabled="!hasVisionModel"
                  >
                    <span class="strategy-label">视觉AI处理</span>
                  </el-radio>
                  <el-tag size="small" type="warning">需要视觉模型</el-tag>
                </div>
                <div class="strategy-details">
                  <div class="strategy-description">
                    使用多模态AI理解图片内容，可处理扫描件、图表和复杂排版
                  </div>
                  <div class="strategy-note">
                    <el-icon><Warning /></el-icon>
                    处理成本较高，需要支持视觉功能的模型
                  </div>
                </div>
              </div>
              
              <div class="strategy-option" :class="{ 'strategy-selected': selectedStrategy === 'pdfplumber' }">
                <div class="strategy-header-row">
                  <el-radio value="pdfplumber" class="strategy-radio">
                    <span class="strategy-label">PDFPlumber处理</span>
                  </el-radio>
                  <el-tag size="small" type="info">表格友好</el-tag>
                </div>
                <div class="strategy-details">
                  <div class="strategy-description">
                    使用pdfplumber库进行PDF文本提取，支持表格和复杂布局
                  </div>
                  <div class="strategy-note">
                    <el-icon><InfoFilled /></el-icon>
                    适合处理包含表格的PDF文档
                  </div>
                </div>
              </div>
              
              <div class="strategy-option" :class="{ 'strategy-selected': selectedStrategy === 'ocr' }">
                <div class="strategy-header-row">
                  <el-radio value="ocr" class="strategy-radio">
                    <span class="strategy-label">OCR文字识别</span>
                  </el-radio>
                  <el-tag size="small" type="warning">图像处理</el-tag>
                </div>
                <div class="strategy-details">
                  <div class="strategy-description">
                    使用OCR技术处理图像PDF和扫描文档
                  </div>
                  <div class="strategy-note">
                    <el-icon><Warning /></el-icon>
                    处理时间较长，适合扫描件
                  </div>
                </div>
              </div>
            </el-radio-group>
          </el-form-item>

          <!-- 策略特定配置 -->
          <div v-if="selectedStrategy === 'vision'" class="strategy-config">
            <el-alert
              v-if="!hasVisionModel"
              title="需要配置视觉模型"
              type="warning"
              :closable="false"
              show-icon
            >
              <template #default>
                <div>
                  请先在<router-link to="/providers-models" class="link">模型管理</router-link>中配置支持视觉功能的模型。
                </div>
              </template>
            </el-alert>
            
            <el-form-item v-if="hasVisionModel" label="视觉模型">
              <el-select v-model="visionModelId" placeholder="选择视觉模型">
                <el-option
                  v-for="model in visionModels"
                  :key="model.id || model.modelId"
                  :label="`${model.name} (${model.modelId})`"
                  :value="model.id || model.modelId"
                />
              </el-select>
            </el-form-item>
          </div>


        </el-form>
      </div>

      <!-- Word文档处理说明 -->
      <div v-else-if="fileType === 'docx'" class="strategy-section">
        <el-alert
          title="Word文档处理"
          type="info"
          :closable="false"
          show-icon
        >
          <template #default>
            <div>
              Word文档将自动转换为Markdown格式。当前版本会忽略文档中的图片内容，仅提取文本和格式。
            </div>
          </template>
        </el-alert>
      </div>

      <!-- 无文件时的提示 -->
      <div v-else class="no-file-selected">
        <el-empty description="请先选择要上传的文件" :image-size="60" />
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Setting, Document, Warning, InfoFilled } from '@element-plus/icons-vue'
import { useProviderStore } from '../stores/provider'
import { documentsApi } from '../services/api'

const props = defineProps({
  fileType: {
    type: String,
    default: null
  },
  availableModels: {
    type: Array,
    default: () => []
  }
})

const emit = defineEmits(['strategy-change'])

// 使用Pinia Store
const providerStore = useProviderStore()

// 响应式数据
const selectedStrategy = ref('default')
const visionModelId = ref(null)
const availableStrategies = ref({})
const strategiesLoaded = ref(false)

// 计算属性
const visionModels = computed(() => {
  return props.availableModels.filter(model => 
    model.capabilities?.includes('vision')
  )
})

// 主要依赖props中传入的模型数据，作为fallback检查providerStore
const hasVisionModel = computed(() => {
  // 优先检查props中传入的模型（容器组件已经从providerStore获取了正确的activeVisionModels）
  const propsHasVision = visionModels.value.length > 0
  
  // 作为fallback，检查providerStore中的全局状态
  const storeHasVision = providerStore.hasVisionCapability
  
  // 调试信息
  console.log('🔍 DocumentProcessingStrategy 视觉能力检测:', {
    'props.availableModels.count': props.availableModels?.length || 0,
    'propsVisionModels.count': visionModels.value.length,
    'propsVisionModels.details': visionModels.value.map(m => ({
      id: m.id || m.modelId,
      name: m.name,
      modelId: m.modelId,
      capabilities: m.capabilities,
      isActive: m.isActive
    })),
    'propsHasVision': propsHasVision,
    'storeHasVision': storeHasVision,
    'finalResult': propsHasVision || storeHasVision
  })
  
  // 优先使用props的数据，fallback到store的状态
  return propsHasVision || storeHasVision
})

// 文件类型相关方法
const getFileTypeTagType = (type) => {
  const typeMap = {
    'pdf': 'danger',
    'docx': 'primary'
  }
  return typeMap[type] || 'info'
}

const getFileTypeDisplayName = (type) => {
  const nameMap = {
    'pdf': 'PDF文档',
    'docx': 'Word文档'
  }
  return nameMap[type] || '未知文件'
}

// 策略配置方法
const handleStrategyChange = () => {
  // 如果选择vision但没有视觉模型，回退到default
  if (selectedStrategy.value === 'vision' && !hasVisionModel.value) {
    ElMessage.warning('没有可用的视觉模型，已切换到默认策略')
    selectedStrategy.value = 'default'
    return
  }

  // 自动选择第一个可用的视觉模型
  if (selectedStrategy.value === 'vision' && !visionModelId.value && visionModels.value.length > 0) {
    visionModelId.value = visionModels.value[0].id
  }

  emitStrategy()
}

// 加载可用策略
const loadStrategies = async () => {
  try {
    availableStrategies.value = await documentsApi.listStrategies()
    strategiesLoaded.value = true
    console.log('🔍 动态加载的处理策略:', availableStrategies.value)
  } catch (error) {
    console.warn('加载处理策略失败，使用默认策略:', error)
    // 使用fallback策略
    availableStrategies.value = {
      'default': '默认的PDF处理策略，使用PyPDF2提取文本内容',
      'pdfplumber': '使用pdfplumber库进行PDF文本提取，支持表格和复杂布局',
      'ocr': '使用OCR技术处理图像PDF和扫描文档',
      'vision': '将PDF转换为图像，供视觉AI模型处理'
    }
    strategiesLoaded.value = true
  }
}

const emitStrategy = () => {
  const strategyConfig = {
    strategy: selectedStrategy.value,
    fileType: props.fileType
  }

  // 添加策略特定配置
  if (selectedStrategy.value === 'vision') {
    strategyConfig.visionModelId = visionModelId.value
  }

  emit('strategy-change', strategyConfig)
}

// 监听文件类型变化
watch(() => props.fileType, (newType) => {
  if (newType === 'docx') {
    // Word文档只有一种处理方式
    selectedStrategy.value = 'default'
  } else if (newType === 'pdf') {
    // PDF默认使用default策略
    selectedStrategy.value = 'default'
  }
  
  emitStrategy()
})

// 监听视觉模型变化
watch(visionModelId, () => {
  if (selectedStrategy.value === 'vision') {
    emitStrategy()
  }
})

// 初始化
onMounted(async () => {
  // 加载可用策略
  await loadStrategies()
  
  if (props.fileType) {
    emitStrategy()
  }
})
</script>

<style scoped>
.strategy-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.strategy-content {
  min-height: 200px;
}

.file-type-indicator {
  margin-bottom: 20px;
  text-align: center;
}

.strategy-section {
  margin-top: 16px;
}

.strategy-radio-group {
  width: 100%;
}

.strategy-option {
  display: block;
  margin-bottom: 16px;
  padding: 18px;
  border: 2px solid #e4e7ed;
  border-radius: 12px;
  transition: all 0.3s ease;
  background: white;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.02);
  cursor: pointer;
}

.strategy-option:hover {
  border-color: #409eff;
  background-color: #f0f7ff;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.08);
  transform: translateY(-1px);
}

.strategy-option.strategy-selected {
  border-color: #409eff;
  background: linear-gradient(135deg, #f0f7ff 0%, #e6f4ff 100%);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.15);
}

.strategy-option.strategy-disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.strategy-option.strategy-disabled:hover {
  transform: none;
  border-color: #e4e7ed;
  background-color: white;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.02);
}

.strategy-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.strategy-radio {
  flex: 1;
  margin-right: 12px;
}

:deep(.strategy-radio .el-radio__label) {
  padding-left: 8px;
  font-weight: 600;
  font-size: 15px;
  color: #303133;
}

.strategy-label {
  font-weight: 600;
  font-size: 15px;
  color: #303133;
}

.strategy-details {
  margin-left: 24px;
}

.strategy-description {
  color: #606266;
  font-size: 13px;
  line-height: 1.5;
  margin-bottom: 8px;
}

.strategy-note {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #909399;
  font-size: 12px;
  line-height: 1.4;
}

.strategy-note .el-icon {
  font-size: 14px;
  flex-shrink: 0;
}

.strategy-config {
  margin-top: 16px;
  padding: 20px;
  background: linear-gradient(135deg, #f8f9fa 0%, #f0f2f5 100%);
  border-radius: 12px;
  border: 1px solid #e4e7ed;
}

.config-section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  font-weight: 600;
  font-size: 14px;
  color: #303133;
}

.config-section-header .el-icon {
  font-size: 16px;
  color: #909399;
}

.config-tip {
  margin-top: 8px;
}

.tip-content {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 8px 12px;
  background-color: #e6f4ff;
  border-radius: 6px;
  border-left: 3px solid #409eff;
  font-size: 12px;
  line-height: 1.4;
  color: #606266;
}

.tip-content .el-icon {
  font-size: 14px;
  color: #409eff;
  margin-top: 2px;
  flex-shrink: 0;
}

.external-link {
  font-weight: 600;
}

.form-tip {
  color: #909399;
  font-size: 12px;
  margin-top: 4px;
}

.link {
  color: #409eff;
  text-decoration: none;
}

.link:hover {
  text-decoration: underline;
}

.no-file-selected {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 200px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .strategy-option {
    padding: 14px;
  }
  
  .strategy-header-row {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
    margin-bottom: 10px;
  }
  
  .strategy-radio {
    margin-right: 0;
  }
  
  :deep(.strategy-radio .el-radio__label) {
    font-size: 14px;
  }
  
  .strategy-label {
    font-size: 14px;
  }
  
  .strategy-details {
    margin-left: 0;
  }
  
  .strategy-description {
    font-size: 12px;
  }
  
  .strategy-note {
    font-size: 11px;
  }
}
</style>