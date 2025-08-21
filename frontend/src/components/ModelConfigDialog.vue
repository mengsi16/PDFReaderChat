<template>
  <el-dialog
    :model-value="modelValue"
    @update:model-value="$emit('update:modelValue', $event)"
    :title="isEdit ? '编辑模型' : '添加模型'"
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
      <el-form-item label="模型名称" prop="name">
        <el-input
          v-model="form.name"
          placeholder="例如：GPT-4o"
          maxlength="50"
        />
        <div class="form-tip">给这个模型配置起个显示名称</div>
      </el-form-item>

      <el-form-item label="模型ID" prop="modelId" required>
        <el-input
          v-model="form.modelId"
          placeholder="例如：gpt-4o, llama2, glm-4"
          maxlength="100"
        />
        <div class="form-tip">API调用时使用的模型标识符</div>
      </el-form-item>

      <el-form-item label="所属提供商" prop="provider">
        <el-input :model-value="provider?.name" disabled />
        <div class="form-tip">当前选择的提供商：{{ provider?.name }}</div>
      </el-form-item>

      <el-form-item label="模型描述" prop="description">
        <el-input
          v-model="form.description"
          type="textarea"
          :rows="2"
          placeholder="可选：描述这个模型的特点和用途"
          maxlength="200"
        />
      </el-form-item>

      <!-- 高级配置 -->
      <el-divider>高级配置（可选）</el-divider>

      <el-form-item label="上下文长度">
        <el-input-number
          v-model="form.contextLength"
          :min="512"
          :max="1000000"
          :step="1024"
          placeholder="模型支持的最大上下文长度"
          style="width: 100%"
        />
        <div class="form-tip">留空将使用默认值</div>
      </el-form-item>

      <el-form-item label="输入价格">
        <el-input-number
          v-model="form.inputPrice"
          :min="0"
          :step="0.001"
          :precision="6"
          placeholder="每1K tokens的输入价格（USD）"
          style="width: 100%"
        />
        <div class="form-tip">用于成本估算，留空表示免费或未知</div>
      </el-form-item>

      <el-form-item label="输出价格">
        <el-input-number
          v-model="form.outputPrice"
          :min="0"
          :step="0.001"
          :precision="6"
          placeholder="每1K tokens的输出价格（USD）"
          style="width: 100%"
        />
        <div class="form-tip">用于成本估算，留空表示免费或未知</div>
      </el-form-item>

      <el-form-item label="支持功能">
        <el-checkbox-group v-model="form.capabilities">
          <el-checkbox value="function_calling">函数调用</el-checkbox>
          <el-checkbox value="vision">视觉理解</el-checkbox>
          <el-checkbox value="code_generation">代码生成</el-checkbox>
          <el-checkbox value="streaming">流式输出</el-checkbox>
        </el-checkbox-group>
        <div class="form-tip">选择此模型支持的功能特性</div>
      </el-form-item>

      <el-form-item label="视觉处理能力" v-if="form.capabilities.includes('vision')">
        <el-tag type="success" effect="light" size="large">
          <el-icon><View /></el-icon>
          支持视觉处理
        </el-tag>
        <div class="form-tip">
          该模型支持处理图像内容，可用于PDF文档的视觉AI处理
        </div>
      </el-form-item>

      <el-form-item label="标签">
        <el-tag
          v-for="tag in form.tags"
          :key="tag"
          closable
          @close="removeTag(tag)"
          class="tag-item"
        >
          {{ tag }}
        </el-tag>
        <el-input
          v-if="showTagInput"
          ref="tagInput"
          v-model="newTag"
          size="small"
          @keyup.enter="addTag"
          @blur="addTag"
          class="tag-input"
        />
        <el-button v-else size="small" @click="showNewTag" class="add-tag-btn">
          <el-icon><Plus /></el-icon>
          添加标签
        </el-button>
        <div class="form-tip">可以添加一些标签便于分类，如：chat, code, analysis等</div>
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
          测试模型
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
import { Connection, Check, Plus, View } from '@element-plus/icons-vue'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  model: {
    type: Object,
    default: null
  },
  provider: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['update:modelValue', 'save', 'test'])

// 表单引用
const formRef = ref()
const tagInput = ref()

// 状态
const saving = ref(false)
const testing = ref(false)
const showTagInput = ref(false)
const newTag = ref('')

// 判断是否为编辑模式
const isEdit = computed(() => !!props.model)

// 表单数据
const form = reactive({
  name: '',
  modelId: '',
  description: '',
  contextLength: null,
  inputPrice: null,
  outputPrice: null,
  capabilities: [],
  tags: []
})

// 表单验证规则
const rules = {
  name: [
    { required: true, message: '请输入模型名称', trigger: 'blur' },
    { min: 2, max: 50, message: '长度在 2 到 50 个字符', trigger: 'blur' }
  ],
  modelId: [
    { required: true, message: '请输入模型ID', trigger: 'blur' },
    { min: 1, max: 100, message: '长度在 1 到 100 个字符', trigger: 'blur' },
    { pattern: /^[a-zA-Z0-9._:-]+$/, message: '只能包含字母、数字、点、下划线、短横线和冒号', trigger: 'blur' }
  ]
}

// 计算属性
const canTest = computed(() => {
  return form.modelId.trim().length > 0 && props.provider
})

const canSave = computed(() => {
  return form.name.trim().length > 0 && 
         form.modelId.trim().length > 0 &&
         props.provider
})

// 标签管理
const showNewTag = () => {
  showTagInput.value = true
  nextTick(() => {
    tagInput.value?.focus()
  })
}

const addTag = () => {
  const tag = newTag.value.trim()
  if (tag && !form.tags.includes(tag)) {
    form.tags.push(tag)
  }
  newTag.value = ''
  showTagInput.value = false
}

const removeTag = (tag) => {
  const index = form.tags.indexOf(tag)
  if (index > -1) {
    form.tags.splice(index, 1)
  }
}

// 测试模型
const handleTest = async () => {
  if (!canTest.value) {
    ElMessage.warning('请先填写模型ID')
    return
  }

  testing.value = true
  try {
    await emit('test', {
      modelId: form.modelId,
      name: form.name || form.modelId,
      description: form.description
    })
  } catch (error) {
    // 错误已在父组件处理
  } finally {
    testing.value = false
  }
}

// 保存模型
const handleSave = async () => {
  if (!formRef.value) return

  try {
    const valid = await formRef.value.validate()
    if (!valid) return

    saving.value = true
    
    const modelData = {
      name: form.name.trim(),
      modelId: form.modelId.trim(),
      description: form.description.trim(),
      contextLength: form.contextLength,
      inputPrice: form.inputPrice,
      outputPrice: form.outputPrice,
      capabilities: form.capabilities,
      tags: form.tags,
      providerId: props.provider.id
    }

    await emit('save', modelData)
    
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
    modelId: '',
    description: '',
    contextLength: null,
    inputPrice: null,
    outputPrice: null,
    capabilities: [],
    tags: []
  })
  
  showTagInput.value = false
  newTag.value = ''
  
  nextTick(() => {
    formRef.value?.clearValidate()
  })
}

// 初始化表单数据
const initForm = () => {
  if (props.model) {
    Object.assign(form, {
      name: props.model.name || '',
      modelId: props.model.modelId || '',
      description: props.model.description || '',
      contextLength: props.model.contextLength || null,
      inputPrice: props.model.inputPrice || null,
      outputPrice: props.model.outputPrice || null,
      capabilities: props.model.capabilities || [],
      tags: props.model.tags || []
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

// 监听model变化
watch(() => props.model, () => {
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

.tag-item {
  margin-right: 8px;
  margin-bottom: 4px;
}

.tag-input {
  width: 100px;
  margin-left: 8px;
  margin-bottom: 4px;
}

.add-tag-btn {
  margin-left: 8px;
  margin-bottom: 4px;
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

:deep(.el-checkbox-group) {
  flex-direction: column;
}

:deep(.el-checkbox) {
  margin-right: 20px;
  margin-bottom: 8px;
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
  
  :deep(.el-checkbox-group) {
    flex-direction: column;
  }
  
  :deep(.el-checkbox) {
    margin-right: 0;
    margin-bottom: 8px;
  }
}
</style>