<template>
  <div class="pdf-chat-page">
    <el-container direction="vertical">
      <!-- 页面标题 -->
      <el-header height="60px" class="page-header">
        <div class="header-content">
          <h2><el-icon><Document /></el-icon> PDF 对话助手</h2>
          <p>上传PDF文档，与AI进行智能对话</p>
        </div>
      </el-header>

      <!-- 主内容区 -->
      <el-main class="main-content">
        <el-row :gutter="20">
          <!-- 左侧：PDF上传和文档信息 -->
          <el-col :span="8">
            <el-card shadow="hover" class="upload-card">
              <template #header>
                <div class="card-header">
                  <span><el-icon><Upload /></el-icon> 文档上传</span>
                </div>
              </template>
              
              <!-- PDF上传组件 -->
              <FileUpload 
                :available-models="activeVisionModels"
                @upload-success="handleUploadSuccess"
                @upload-error="handleUploadError"
              />

              <!-- 已上传文档信息 -->
              <div v-if="currentDocument" class="document-info">
                <el-divider content-position="left">当前文档</el-divider>
                <div class="doc-item">
                  <el-icon color="#409eff"><Document /></el-icon>
                  <div class="doc-details">
                    <p class="doc-name">{{ currentDocument.originalTitle || currentDocument.filename }}</p>
                    <p class="doc-meta">
                      大小: {{ formatFileSize(currentDocument.fileSize) }} | 
                      上传时间: {{ formatTime(currentDocument.uploadTime) }}
                    </p>
                  </div>
                </div>
              </div>

              <!-- 文档处理策略选择 -->
              <div v-if="currentDocument" class="processing-strategy">
                <el-divider content-position="left">处理策略</el-divider>
                <DocumentProcessingStrategy 
                  :available-models="activeVisionModels"
                  @strategy-change="handleStrategyChange"
                />
              </div>
            </el-card>

            <!-- 模型选择卡片 -->
            <el-card shadow="hover" class="model-card">
              <template #header>
                <div class="card-header">
                  <span><el-icon><Setting /></el-icon> 模型选择</span>
                  <el-button type="link" @click="$router.push('/providers-models')" size="small">
                    管理模型
                  </el-button>
                </div>
              </template>
              
              <ModelSelector />
            </el-card>
          </el-col>

          <!-- 右侧：对话界面 -->
          <el-col :span="16">
            <el-card shadow="hover" class="chat-card">
              <template #header>
                <div class="card-header">
                  <span><el-icon><ChatRound /></el-icon> 对话界面</span>
                  <el-button 
                    v-if="chatMessages.length > 0" 
                    type="link" 
                    @click="clearChat"
                    size="small"
                  >
                    清空对话
                  </el-button>
                </div>
              </template>

              <!-- 对话消息区域 -->
              <div class="chat-container" ref="chatContainer">
                <div v-if="chatMessages.length === 0" class="empty-chat">
                  <el-empty description="上传PDF文档开始对话">
                    <el-icon size="64" color="#ccc"><ChatRound /></el-icon>
                  </el-empty>
                </div>
                
                <div v-else class="messages-list">
                  <div 
                    v-for="(message, index) in chatMessages" 
                    :key="message.id || message.timestamp || index"
                    :class="['message-item', message.role === 'user' ? 'user-message' : 'assistant-message']"
                  >
                    <div class="message-avatar">
                      <el-avatar 
                        :size="32" 
                        :style="{ backgroundColor: message.role === 'user' ? '#409eff' : '#67c23a' }"
                      >
                        <el-icon>
                          <component :is="message.role === 'user' ? 'User' : 'Robot'" />
                        </el-icon>
                      </el-avatar>
                    </div>
                    <div class="message-content">
                      <div class="message-text">{{ message.content }}</div>
                      <div class="message-time">{{ formatTime(message.timestamp) }}</div>
                    </div>
                  </div>
                </div>
              </div>

              <!-- 输入区域 -->
              <div class="chat-input-area">
                <el-input
                  v-model="currentMessage"
                  type="textarea"
                  :rows="3"
                  placeholder="请输入您想了解的问题..."
                  :disabled="!currentDocument || sending"
                  @keydown.ctrl.enter="sendMessage"
                />
                <div class="input-actions">
                  <span class="tip">Ctrl+Enter 发送</span>
                  <el-button 
                    type="primary" 
                    @click="sendMessage"
                    :disabled="!currentDocument || !currentMessage.trim() || sending"
                    :loading="sending"
                  >
                    <el-icon><Promotion /></el-icon>
                    发送
                  </el-button>
                </div>
              </div>
            </el-card>
          </el-col>
        </el-row>
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
import { ref, reactive, nextTick, onMounted, computed } from 'vue'
import { ElMessage, ElNotification } from 'element-plus'
import { 
  Document, 
  Upload, 
  Setting, 
  ChatRound, 
  User, 
  Service,
  Promotion
} from '@element-plus/icons-vue'
import FileUpload from '../components/FileUpload.vue'
import DocumentProcessingStrategy from '../components/DocumentProcessingStrategy.vue'
import ModelSelector from '../components/ModelSelector.vue'
import { useChatStore } from '../stores/chat.js'
import { useProviderStore } from '../stores/provider.js'

// 使用聊天store
const chatStore = useChatStore()
// 使用提供商store
const providerStore = useProviderStore()

// 响应式数据
const currentMessage = ref('')
const sending = ref(false)
const chatContainer = ref(null)

// 从store获取状态
const currentDocument = computed(() => chatStore.currentDocument)
const processingStrategy = computed(() => chatStore.processingStrategy)
const chatMessages = computed(() => chatStore.chatMessages)
const activeVisionModels = computed(() => providerStore.activeVisionModels)

// 处理文档上传成功
const handleUploadSuccess = (uploadResult) => {
  // 创建新的对话会话
  chatStore.createSession(uploadResult)
  ElNotification.success({
    title: '上传成功',
    message: `文档 "${uploadResult.originalTitle || uploadResult.filename}" 上传成功，可以开始对话了！`
  })
}

// 处理文档上传错误
const handleUploadError = (error) => {
  ElMessage.error(`上传失败: ${error}`)
}

// 处理处理策略变化
const handleStrategyChange = (strategy) => {
  chatStore.updateProcessingStrategy(strategy)
}

// 发送消息
const sendMessage = async () => {
  if (!currentMessage.value.trim() || !currentDocument.value) return
  
  const userMessage = {
    role: 'user',
    content: currentMessage.value
  }
  
  // 添加用户消息到UI（本地），避免与/pdf-chat端点重复入库
  chatStore.addStreamMessage(userMessage)
  const messageToSend = currentMessage.value
  currentMessage.value = ''
  sending.value = true
  
  // 准备助手消息容器（仅前端流式展示，不立即同步到后端）
  const assistantMessage = chatStore.addStreamMessage({
    role: 'assistant',
    content: ''
  })
  const assistantMessageIndex = chatMessages.value.length - 1
  
  try {
    // 使用新的PDF Chat流式API（仅更新前端的流式消息）
    await chatStore.sendPdfChatMessage({
      fileId: currentDocument.value.fileId,
      message: messageToSend,
      sessionId: chatStore.currentSession?.id,
      processingStrategy: processingStrategy.value?.strategy
    })
    
    scrollToBottom()
    
  } catch (error) {
    ElMessage.error(`对话失败: ${error.message}`)
    // 移除失败的助手消息
    if (assistantMessageIndex >= 0) {
      chatMessages.value.splice(assistantMessageIndex, 1)
    }
  } finally {
    // 后端已持久化消息，这里只结束loading
    sending.value = false
  }
}

// 清空对话
const clearChat = () => {
  chatStore.clearCurrentChat()
  ElMessage.success('对话记录已清空')
}

// 滚动到底部
const scrollToBottom = async () => {
  await nextTick()
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
}

// 格式化文件大小
const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 Bytes'
  const k = 1024
  const sizes = ['Bytes', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

// 格式化时间
const formatTime = (timestamp) => {
  return new Date(timestamp).toLocaleString('zh-CN')
}

// 组件挂载时加载会话
onMounted(() => {
  chatStore.loadSessions()
})
</script>

<style scoped>
.pdf-chat-page {
  height: 100%;
  padding: 20px;
}

.page-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  display: flex;
  align-items: center;
  padding: 0 24px;
  border-radius: 8px;
  margin-bottom: 20px;
}

.header-content h2 {
  margin: 0;
  font-size: 24px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-content p {
  margin: 4px 0 0 0;
  opacity: 0.9;
  font-size: 14px;
}

.main-content {
  padding: 0;
}

.upload-card, .model-card, .chat-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.card-header span {
  display: flex;
  align-items: center;
  gap: 8px;
}

.document-info {
  margin-top: 16px;
}

.doc-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  background: #f8f9fa;
  border-radius: 6px;
}

.doc-details {
  flex: 1;
}

.doc-name {
  font-weight: 600;
  margin: 0 0 4px 0;
  color: #303133;
}

.doc-meta {
  font-size: 12px;
  color: #909399;
  margin: 0;
}

.processing-strategy {
  margin-top: 16px;
}

.chat-card {
  height: calc(100vh - 200px);
  display: flex;
  flex-direction: column;
}

.chat-card :deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.chat-container {
  flex: 1;
  overflow-y: auto;
  padding: 16px 0;
  border-radius: 4px;
}

.empty-chat {
  height: 100%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
}

.messages-list {
  height: 100%;
}

.message-item {
  display: flex;
  margin-bottom: 16px;
  align-items: flex-start;
  gap: 12px;
}

.user-message {
  flex-direction: row-reverse;
}

.message-content {
  max-width: 70%;
  flex: 1;
}

.user-message .message-content {
  text-align: right;
}

.message-text {
  padding: 12px 16px;
  border-radius: 16px;
  line-height: 1.5;
}

.user-message .message-text {
  background: #409eff;
  color: white;
}

.assistant-message .message-text {
  background: #f0f0f0;
  color: #303133;
}

.message-time {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.chat-input-area {
  border-top: 1px solid #ebeef5;
  padding-top: 16px;
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 8px;
}

.tip {
  font-size: 12px;
  color: #909399;
}

/* 滚动条样式 */
.chat-container::-webkit-scrollbar {
  width: 6px;
}

.chat-container::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.chat-container::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.chat-container::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}
</style>