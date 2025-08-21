<template>
  <el-card class="model-config-card">
    <template #header>
      <div class="card-header">
        <el-icon><Setting /></el-icon>
        <span>参数配置</span>
      </div>
    </template>

    <div class="config-sections">
      <!-- AI模型参数 -->
      <div class="param-section">
        <div class="section-header">
          <el-icon><Cpu /></el-icon>
          <span>AI模型参数</span>
        </div>
        
        <el-form :model="form" label-width="120px" @submit.prevent>
          <el-form-item label="创造性">
            <el-slider
              v-model="form.temperature"
              :min="0"
              :max="1"
              :step="0.1"
              :format-tooltip="formatTemperature"
              @change="handleChange"
            />
            <div class="form-tip">较低值更保守准确，较高值更有创造性</div>
          </el-form-item>

          <el-form-item label="最大输出长度">
            <el-input-number
              v-model="form.max_tokens"
              :min="100"
              :max="4000"
              :step="100"
              style="width: 100%"
              @change="handleChange"
            />
            <div class="form-tip">控制AI输出的最大长度</div>
          </el-form-item>
        </el-form>
      </div>

      <!-- 高级模型参数 -->
      <div class="param-section">
        <div class="section-header">
          <el-icon><Connection /></el-icon>
          <span>高级参数</span>
        </div>
        
        <el-form :model="form" label-width="120px" @submit.prevent>
          <el-form-item label="Top-P (核采样)">
            <el-slider
              v-model="form.top_p"
              :min="0.1"
              :max="1"
              :step="0.1"
              :format-tooltip="formatTopP"
              @change="handleChange"
            />
            <div class="form-tip">控制生成的随机性，影响词汇选择范围</div>
          </el-form-item>

          <el-form-item label="Top-K (候选词数)">
            <el-input-number
              v-model="form.top_k"
              :min="1"
              :max="100"
              :step="1"
              style="width: 100%"
              @change="handleChange"
            />
            <div class="form-tip">每次选择时考虑的候选词数量</div>
          </el-form-item>

          <el-form-item label="重复惩罚">
            <el-slider
              v-model="form.frequency_penalty"
              :min="0"
              :max="2"
              :step="0.1"
              :format-tooltip="formatFrequencyPenalty"
              @change="handleChange"
            />
            <div class="form-tip">减少重复内容的生成</div>
          </el-form-item>
        </el-form>
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from 'vue'
import { Cpu, Setting, Connection } from '@element-plus/icons-vue'

const props = defineProps({
  providerConfig: {
    type: Object,
    default: () => ({})
  }
})

const emit = defineEmits(['config-change'])

const form = reactive({
  temperature: 0.7,
  max_tokens: 2000,
  top_p: 0.9,
  top_k: 50,
  frequency_penalty: 0.0
})

const formatTemperature = (value) => {
  return `${value} (${value < 0.3 ? '保守' : value < 0.7 ? '平衡' : '创造'})`
}

const formatTopP = (value) => {
  return `${value} (${value < 0.5 ? '集中' : value < 0.8 ? '平衡' : '发散'})`
}

const formatFrequencyPenalty = (value) => {
  return `${value} (${value === 0 ? '无惩罚' : value < 1 ? '轻微' : '强力'})`
}

const handleChange = () => {
  emit('config-change', { ...form })
}

// 暴露方法供外部调用
const updateForm = (config) => {
  if (!config) return
  
  Object.keys(form).forEach(key => {
    if (config[key] !== undefined && config[key] !== null) {
      form[key] = config[key]
    }
  })
}

// 从提供商配置同步温度和最大token
watch(() => props.providerConfig, (newConfig) => {
  if (newConfig) {
    if (newConfig.temperature !== undefined) {
      form.temperature = newConfig.temperature
    }
    if (newConfig.max_tokens !== undefined) {
      form.max_tokens = newConfig.max_tokens
    }
  }
}, { deep: true })

onMounted(() => {
  handleChange()
})

// 暴露方法给父组件
defineExpose({
  updateForm
})
</script>

<style scoped>
.model-config-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.config-sections {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.param-section {
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  padding: 20px;
  background-color: #fafbfc;
  transition: all 0.3s ease;
}

.param-section:hover {
  border-color: #409eff;
  background-color: #f0f7ff;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  font-weight: 600;
  font-size: 15px;
  color: #303133;
  padding-bottom: 8px;
  border-bottom: 2px solid #e4e7ed;
}

.section-header .el-icon {
  font-size: 18px;
  color: #409eff;
}

.form-tip {
  color: #909399;
  font-size: 12px;
  margin-top: 4px;
  line-height: 1.4;
}

/* 表单项间距优化 */
:deep(.el-form-item) {
  margin-bottom: 18px;
}

:deep(.el-form-item:last-child) {
  margin-bottom: 0;
}

/* 滑块样式优化 */
:deep(.el-slider) {
  margin: 8px 0;
}

/* 输入框样式优化 */
:deep(.el-input-number) {
  width: 100%;
}

/* 响应式设计 */
@media (max-width: 1200px) {
  .config-sections {
    gap: 20px;
  }
  
  .param-section {
    padding: 16px;
  }
}

@media (max-width: 768px) {
  .config-sections {
    gap: 16px;
  }
  
  .param-section {
    padding: 12px;
  }
  
  .section-header {
    font-size: 14px;
    margin-bottom: 12px;
  }
  
  :deep(.el-form-item) {
    margin-bottom: 16px;
  }
}
</style>