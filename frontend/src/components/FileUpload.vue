<template>
  <el-card class="upload-card">
    <template #header>
      <div class="card-header">
        <el-icon><Upload /></el-icon>
        <span>文档上传</span>
      </div>
    </template>

    <el-upload
      ref="uploadRef"
      class="upload-dragger"
      drag
      :auto-upload="false"
      :show-file-list="false"
      accept=".pdf,.docx"
      :on-change="handleFileChange"
      :before-upload="beforeUpload"
    >
      <el-icon class="el-icon--upload"><upload-filled /></el-icon>
      <div class="el-upload__text">
        将PDF或Word文件拖到此处，或<em>点击上传</em>
      </div>
      <template #tip>
        <div class="el-upload__tip">
          支持PDF和Word文档，文件大小不超过50MB
        </div>
      </template>
    </el-upload>

    <div v-if="selectedFile" class="file-info">
      <el-tag type="success" size="large">
        <el-icon><Document /></el-icon>
        {{ selectedFile.name }}
      </el-tag>
      <el-button 
        type="danger" 
        size="small" 
        @click="clearFile"
        :icon="Delete"
        circle
      />
    </div>
    
    <div v-if="uploadedFile" class="uploaded-file-info">
      <el-alert
        type="success"
        show-icon
        :closable="false"
      >
        <template #title>
          <div class="uploaded-file-title">
            <el-icon><Check /></el-icon>
            已上传文件
          </div>
        </template>
        <div class="uploaded-file-details">
          <div class="uploaded-file-name">
            <span class="label">文件名:</span> {{ uploadedFile.filename }}
          </div>
          <div class="uploaded-file-title-text" v-if="uploadedFile.originalTitle">
            <span class="label">文档标题:</span> {{ uploadedFile.originalTitle }}
          </div>
          <div class="uploaded-file-id">
            <span class="label">文件ID:</span> {{ uploadedFile.fileId.substring(0, 8) }}...
          </div>
        </div>
      </el-alert>
    </div>

    <div class="upload-actions">
      <el-button 
        type="primary" 
        @click="uploadFile"
        :loading="uploading"
        :disabled="!selectedFile"
        size="large"
      >
        <el-icon><Upload /></el-icon>
        {{ uploading ? '上传中...' : '开始上传' }}
      </el-button>
    </div>

    <!-- 文档处理策略选择 -->
    <DocumentProcessingStrategy
      :file-type="selectedFileType"
      :available-models="availableModels"
      @strategy-change="handleStrategyChange"
    />
  </el-card>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Upload, UploadFilled, Document, Delete, Check } from '@element-plus/icons-vue'
import { pdfChatApi, documentsApi } from '../services/api'
import DocumentProcessingStrategy from './DocumentProcessingStrategy.vue'

const props = defineProps({
  availableModels: {
    type: Array,
    default: () => []
  },
  mode: {
    type: String,
    default: 'pdf-chat', // 'pdf-chat' | 'process-document' | 'upload-only'
    validator: (value) => ['pdf-chat', 'process-document', 'upload-only'].includes(value)
  }
})

const emit = defineEmits(['upload-success', 'strategy-change'])

const uploadRef = ref()
const selectedFile = ref(null)
const uploading = ref(false)
const uploadedFile = ref(null)
const processingStrategy = ref(null)

// 计算选中文件的类型
const selectedFileType = computed(() => {
  if (!selectedFile.value) return null
  
  const fileName = selectedFile.value.name
  const extension = fileName.split('.').pop()?.toLowerCase()
  
  return extension === 'pdf' ? 'pdf' : extension === 'docx' ? 'docx' : null
})

const handleFileChange = (file) => {
  selectedFile.value = file.raw
}

const beforeUpload = (file) => {
  const isPDF = file.type === 'application/pdf'
  const isWord = file.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
  const isLt50M = file.size / 1024 / 1024 < 50

  if (!isPDF && !isWord) {
    ElMessage.error('只能上传PDF或Word文件!')
    return false
  }
  if (!isLt50M) {
    ElMessage.error('文件大小不能超过50MB!')
    return false
  }
  return true
}

const clearFile = () => {
  selectedFile.value = null
  uploadRef.value.clearFiles()
  // 不重置策略选择，保持用户的选择
  // processingStrategy.value = null
}

const handleStrategyChange = (strategy) => {
  processingStrategy.value = strategy
  emit('strategy-change', strategy)
}

const uploadFile = async () => {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择文件')
    return
  }

  // 检查是否需要策略配置
  if (selectedFileType.value === 'pdf' && !processingStrategy.value) {
    ElMessage.warning('请先选择PDF处理策略')
    return
  }

  uploading.value = true
  
  try {
    let result
    
    if (props.mode === 'pdf-chat') {
      // PDF-Chat模式：上传并准备对话
      result = await pdfChatApi.upload(
        selectedFile.value, 
        processingStrategy.value?.strategy || 'default',
        processingStrategy.value?.visionModelId ? { visionModelId: processingStrategy.value.visionModelId } : undefined
      )
    } else if (props.mode === 'process-document') {
      // 文档处理模式
      result = await documentsApi.process(
        selectedFile.value, 
        processingStrategy.value?.strategy || 'default',
        processingStrategy.value?.visionModelId ? { visionModelId: processingStrategy.value.visionModelId } : undefined
      )
    } else {
      // upload-only模式（暂不实现）
      throw new Error('upload-only模式暂未实现')
    }
    
    ElMessage.success('文件上传成功!')
    uploadedFile.value = {
      ...result,
      processingStrategy: processingStrategy.value
    }
    emit('upload-success', uploadedFile.value)
    
    // 成功后清除文件选择但保持策略选择
    selectedFile.value = null
    uploadRef.value.clearFiles()
  } catch (error) {
    ElMessage.error(`上传失败: ${error.message}`)
  } finally {
    uploading.value = false
  }
}
</script>

<style scoped>
.upload-card {
  margin-bottom: 20px;
}
.el-card__body {
  padding-left: 24px;
  padding-right: 24px;
}
.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.upload-dragger {
  width: 100%;
  margin-bottom: 16px;
  border-radius: 8px;
}

.file-info {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 15px 0;
  padding: 10px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.upload-actions {
  text-align: center;
  margin-top: 20px;
}

.uploaded-file-info {
  margin: 20px 0;
}

.uploaded-file-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.uploaded-file-details {
  padding: 10px 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.label {
  font-weight: 600;
  margin-right: 5px;
}

.uploaded-file-title-text {
  font-style: italic;
}
</style>