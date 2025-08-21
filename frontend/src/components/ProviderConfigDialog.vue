<template>
  <el-dialog
    :model-value="modelValue"
    @update:model-value="$emit('update:modelValue', $event)"
    :title="isEdit ? '编辑提供商' : '添加提供商'"
    width="600px"
    :before-close="handleClose"
  >
    <el-form 
      ref="formRef"
      :model="form" 
      :rules="rules" 
      label-width="100px"
      @submit.prevent
    >
      <el-form-item label="提供商名称" prop="name">
        <el-input
          v-model="form.name"
          placeholder="例如：My OpenAI"
          maxlength="50"
        />
        <div class="form-tip">给这个提供商配置起个名字</div>
      </el-form-item>

      <el-form-item label="提供商类型" prop="type">
        <el-select 
          v-model="form.type" 
          placeholder="选择提供商类型"
          :disabled="isEdit && provider?.isDefault"
          @change="handleTypeChange"
        >
          <el-option label="OpenAI 兼容" value="openai" />
          <el-option label="OpenAI 官方" value="openai-official" />
          <el-option label="Ollama (本地)" value="ollama" />
          <el-option label="智谱AI (GLM)" value="zhipu" />
          <el-option label="DeepSeek" value="deepseek" />
          <el-option label="月之暗面 (Kimi)" value="moonshot" />
          <el-option label="其他兼容服务" value="other" />
        </el-select>
        <div class="form-tip">所有提供商都使用OpenAI兼容协议，选择后会自动填充默认端点</div>
      </el-form-item>

      <el-form-item label="API端点" prop="endpoint" required>
        <el-input
          v-model="form.endpoint"
          placeholder="例如：http://localhost:11434/api"
          type="url"
        />
        <div class="form-tip">提供商的API服务地址</div>
      </el-form-item>

      <el-form-item label="API密钥" prop="apiKey">
        <el-input
          v-model="form.apiKey"
          type="password"
          placeholder="部分商业模型服务需要API密钥"
          show-password
          maxlength="200"
        />
        <div class="form-tip">本地服务通常不需要，商业API需要</div>
      </el-form-item>

      <el-form-item label="描述" prop="description">
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="2"
          placeholder="可选：描述这个提供商的用途"
          maxlength="200"
        />
      </el-form-item>
    </el-form>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button 
          type="info" 
          @click="handleTest"
          :loading="testing"
          :disabled="!canTest"
        >
          <el-icon><Connection /></el-icon>
          测试连接
        </el-button>
        <el-button 
          type="primary" 
          @click="handleSave"
          :loading="saving"
          :disabled="!canSave"
        >
          <el-icon><Check /></el-icon>
          {{ isEdit ? '保存' : '添加' }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, computed, watch, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { Connection, Check } from '@element-plus/icons-vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  provider: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['update:modelValue', 'save', 'test'])

// 表单引用
const formRef = ref()

// 状态
const saving = ref(false)
const testing = ref(false)

// 判断是否为编辑模式
const isEdit = computed(() => !!props.provider)

// 表单数据
const form = reactive({
  name: '',
  type: 'openai',  // 默认为OpenAI兼容
  endpoint: '',
  apiKey: '',
  description: ''
})

// 表单验证规则
const rules = {
  name: [
    { required: true, message: '请输入提供商名称', trigger: 'blur' },
    { min: 2, max: 50, message: '长度在 2 到 50 个字符', trigger: 'blur' }
  ],
  type: [
    { required: true, message: '请选择提供商类型', trigger: 'change' }
  ],
  endpoint: [
    { required: true, message: '请输入API端点', trigger: 'blur' },
    { type: 'url', message: '请输入有效的URL', trigger: 'blur' }
  ]
}

// OpenAI兼容提供商预设配置
const providerPresets = {
  'openai': {
    endpoint: 'https://api.openai.com/v1',
    name: 'OpenAI 兼容'
  },
  'openai-official': {
    endpoint: 'https://api.openai.com/v1',
    name: 'OpenAI 官方'
  },
  'ollama': {
    endpoint: 'http://localhost:11434/v1',
    name: 'Ollama (本地)'
  },
  'zhipu': {
    endpoint: 'https://open.bigmodel.cn/api/paas/v4',
    name: '智谱AI (GLM)'
  },
  'deepseek': {
    endpoint: 'https://api.deepseek.com/v1',
    name: 'DeepSeek'
  },
  'moonshot': {
    endpoint: 'https://api.moonshot.cn/v1',
    name: '月之暗面 (Kimi)'
  },
  'other': {
    endpoint: '',
    name: '其他兼容服务'
  }
}

// 计算属性
const canTest = computed(() => {
  return form.endpoint.trim().length > 0
})

const canSave = computed(() => {
  return form.name.trim().length > 0 && 
         form.endpoint.trim().length > 0 &&
         form.type.trim().length > 0
})

// 处理类型变更
const handleTypeChange = () => {
  const preset = providerPresets[form.type]
  if (preset) {
    // 如果是新增模式，自动填充预设值
    if (!isEdit.value) {
      form.endpoint = preset.endpoint
      if (!form.name || Object.values(providerPresets).some(p => p.name === form.name)) {
        form.name = preset.name
      }
    }
  }
}

// 测试连接
const handleTest = async () => {
  if (!canTest.value) {
    ElMessage.warning('请先填写API端点')
    return
  }

  testing.value = true
  try {
    const testData = {
      type: form.type,
      endpoint: form.endpoint,
      apiKey: form.apiKey
    }
    
    // 如果是编辑模式且有provider的id，则包含id
    if (isEdit.value && props.provider?.id) {
      testData.id = props.provider.id
    }
    
    await emit('test', testData)
  } catch (error) {
    // 错误已在父组件处理
  } finally {
    testing.value = false
  }
}

// 保存
const handleSave = async () => {
  if (!formRef.value) return

  try {
    const valid = await formRef.value.validate()
    if (!valid) return

    saving.value = true
    
    const providerData = {
      name: form.name.trim(),
      type: form.type,
      endpoint: form.endpoint.trim(),
      apiKey: form.apiKey.trim(),
      description: form.description.trim()
    }

    await emit('save', providerData)
    
    // 成功后由父组件关闭弹窗
  } catch (error) {
    // 错误已在父组件处理
  } finally {
    saving.value = false
  }
}

// 关闭弹窗
const handleClose = () => {
  if (saving.value || testing.value) {
    ElMessage.warning('操作进行中，请稍候...')
    return
  }

  resetForm()
  emit('update:modelValue', false)
}

// 重置表单
const resetForm = () => {
  Object.assign(form, {
    name: '',
    type: 'openai',  // 重置为OpenAI兼容
    endpoint: '',
    apiKey: '',
    description: ''
  })
  
  nextTick(() => {
    formRef.value?.clearValidate()
  })
}

// 初始化表单数据
const initForm = () => {
  if (props.provider) {
    Object.assign(form, {
      name: props.provider.name || '',
      type: props.provider.type || 'openai',  // 默认为OpenAI兼容
      endpoint: props.provider.endpoint || '',
      apiKey: props.provider.apiKey || '',
      description: props.provider.description || ''
    })
  } else {
    resetForm()
  }
}

// 监听弹窗显示状态
watch(() => props.modelValue, (show) => {
  if (show) {
    nextTick(() => {
      initForm()
    })
  }
})

// 监听provider变化
watch(() => props.provider, () => {
  if (props.modelValue) {
    initForm()
  }
}, { deep: true })
</script>

<style scoped>
.form-tip {
  color: #909399;
  font-size: 12px;
  margin-top: 4px;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

:deep(.el-dialog__body) {
  padding-bottom: 10px;
}

:deep(.el-form-item__content) {
  flex-direction: column;
  align-items: stretch;
}

:deep(.el-input__wrapper) {
  margin-bottom: 4px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  :deep(.el-dialog) {
    width: 90% !important;
    margin: 5vh auto !important;
  }
  
  :deep(.el-form-item) {
    margin-bottom: 18px;
  }
}
</style>