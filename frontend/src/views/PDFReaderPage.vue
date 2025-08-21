<template>
  <div class="pdf-reader-container">
    <el-card class="main-card">
      <template #header>
        <div class="card-header">
          <span class="title">PDF阅读对话工具</span>
          <span class="subtitle">上传PDF文档，选择处理策略，开始智能对话</span>
        </div>
      </template>

      <!-- 文档上传区域 -->
      <div class="upload-section" v-if="!currentDocument">
        <el-card shadow="hover" class="upload-card">
          <h3>📄 上传PDF文档</h3>
          <div class="upload-area">
            <el-upload
              drag
              :http-request="handleFileUpload"
              :before-upload="beforeUpload"
              :show-file-list="false"
              accept=".pdf"
              :loading="uploading"
            >
              <el-icon class="el-icon--upload">
                <Upload />
              </el-icon>
              <div class="el-upload__text">
                将PDF文件拖拽到此处，或<em>点击上传</em>
              </div>
              <template #tip>
                <div class="el-upload__tip">
                  只支持PDF格式文件，文件大小不超过50MB
                </div>
              </template>
            </el-upload>
          </div>

          <div class="strategy-selection" v-if="strategies.length > 0">
            <h4>🔧 选择处理策略</h4>
            <el-radio-group v-model="selectedStrategy" class="strategy-options">
              <el-radio
                v-for="(description, strategy) in strategies"
                :key="strategy"
                :label="strategy"
                class="strategy-radio"
              >
                <div class="strategy-info">
                  <strong>{{ strategy === 'default' ? '默认策略' : 
                            strategy === 'pdfplumber' ? 'PDFPlumber策略' :
                            strategy === 'ocr' ? 'OCR策略' : 
                            strategy === 'vision' ? '视觉策略' : strategy }}</strong>
                  <p>{{ description }}</p>
                </div>
              </el-radio>
            </el-radio-group>
          </div>
        </el-card>
      </div>

      <!-- 文档处理成功后的对话区域 -->
      <div class="chat-section" v-if="currentDocument">
        <div class="document-info">
          <el-card class="doc-info-card">
            <div class="doc-header">
              <div class="doc-details">
                <h3>📄 {{ currentDocument.original_filename }}</h3>
                <p>
                  <el-tag type="info" size="small">{{ currentDocument.processing_strategy }}</el-tag>
                  <span class="doc-stats">
                    字符数: {{ currentDocument.character_count.toLocaleString() }} | 
                    处理时间: {{ formatDate(currentDocument.created_at) }}
                  </span>
                </p>
              </div>
              <div class="doc-actions">
                <el-button @click="getSummary" :loading="summaryLoading" type="primary" size="small">
                  📝 生成摘要
                </el-button>
                <el-button @click="resetDocument" type="danger" size="small" plain>
                  🔄 重新上传
                </el-button>
              </div>
            </div>
          </el-card>
        </div>

        <!-- 对话区域 -->
        <div class="conversation-area">
          <el-card class="chat-card">
            <div class="messages-container" ref="messagesContainer">
              <div
                v-for="(message, index) in messages"
                :key="index"
                :class="['message', message.role]"
              >
                <div class="message-content">
                  <div class="message-header">
                    <span class="role-label">
                      {{ message.role === 'user' ? '🧑 用户' : '🤖 助手' }}
                    </span>
                    <span class="timestamp">{{ formatTime(message.timestamp) }}</span>
                  </div>
                  <div class="message-text" v-html="formatMessage(message.content)"></div>
                </div>
              </div>
              <div v-if="isResponding" class="message assistant">
                <div class="message-content">
                  <div class="message-header">
                    <span class="role-label">🤖 助手</span>
                    <span class="timestamp">{{ formatTime(new Date()) }}</span>
                  </div>
                  <div class="message-text">
                    <div class="typing-indicator">
                      <span></span>
                      <span></span>
                      <span></span>
                    </div>
                    <span v-if="currentResponse">{{ currentResponse }}</span>
                  </div>
                </div>
              </div>
            </div>
          </el-card>

          <!-- 输入区域 -->
          <el-card class="input-card">
            <div class="chat-input-area">
              <el-input
                v-model="currentQuestion"
                type="textarea"
                :rows="3"
                placeholder="请输入您的问题..."
                @keydown.ctrl.enter="sendQuestion"
                :disabled="isResponding"
                class="question-input"
              />
              <div class="input-actions">
                <div class="input-tips">
                  <small>按 Ctrl+Enter 发送</small>
                </div>
                <el-button
                  type="primary"
                  @click="sendQuestion"
                  :disabled="!currentQuestion.trim() || isResponding"
                  :loading="isResponding"
                >
                  发送问题
                </el-button>
              </div>
            </div>
          </el-card>
        </div>
      </div>

      <!-- 加载状态 -->
      <div v-if="uploading" class="loading-overlay">
        <el-card class="loading-card">
          <div class="loading-content">
            <el-icon class="loading-icon">
              <Loading />
            </el-icon>
            <h3>正在处理PDF文档...</h3>
            <p>{{ uploadStatus }}</p>
            <el-progress :percentage="uploadProgress" :stroke-width="8" />
          </div>
        </el-card>
      </div>
    </el-card>
  </div>
</template>

<script>
import { ref, onMounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Upload, Loading } from '@element-plus/icons-vue'
import { httpClient, documentsApi } from '../services/api'

export default {
  name: 'PDFReaderPage',
  components: {
    Upload,
    Loading
  },
  setup() {
    const strategies = ref({})
    const selectedStrategy = ref('default')
    const currentDocument = ref(null)
    const uploading = ref(false)
    const uploadStatus = ref('')
    const uploadProgress = ref(0)
    
    const messages = ref([])
    const currentQuestion = ref('')
    const isResponding = ref(false)
    const currentResponse = ref('')
    const summaryLoading = ref(false)
    
    const messagesContainer = ref(null)

    // 获取可用策略
    const loadStrategies = async () => {
      try {
        const response = await documentsApi.listStrategies()
        
        // 增加健壮性检查
        if (response && response.strategies && typeof response.strategies === 'object') {
          strategies.value = response.strategies
        } else {
          // 如果数据结构不正确，记录错误
          console.error('获取策略失败: 无效的响应数据结构', response)
          ElMessage.error('无法加载处理策略，请稍后重试。')
        }
      } catch (error) {
        console.error('获取策略失败:', error)
        ElMessage.error('加载处理策略时发生网络错误。')
      }
    }

    // 文件上传前检查
    const beforeUpload = (file) => {
      const isPDF = file.type === 'application/pdf'
      const isLt50M = file.size / 1024 / 1024 < 50

      if (!isPDF) {
        ElMessage.error('只能上传PDF文件!')
        return false
      }
      if (!isLt50M) {
        ElMessage.error('文件大小不能超过50MB!')
        return false
      }
      return true
    }

    // 错误处理辅助函数
    const getFriendlyErrorMessage = (error) => {
      if (error.response && error.response.data && error.response.data.detail) {
        // 后端业务错误
        return `文件处理失败: ${error.response.data.detail}。建议：请检查文件内容或更换文件后重试。`
      } else if (error.request) {
        // 网络错误
        return '网络连接失败。建议：请检查您的网络连接并刷新页面。'
      } else {
        // 未知错误
        return '发生未知错误。建议：请刷新页面或联系技术支持。'
      }
    }

    // 处理文件上传
    const handleFileUpload = async (options) => {
      const formData = new FormData()
      formData.append('file', options.file)
      formData.append('strategy_name', selectedStrategy.value)

      uploading.value = true
      uploadStatus.value = '正在上传文件...'
      uploadProgress.value = 20

      try {
        uploadStatus.value = '正在处理PDF内容...'
        uploadProgress.value = 50

        const response = await documentsApi.processDocument(
          options.file,
          selectedStrategy.value
        )

        uploadProgress.value = 100
        uploadStatus.value = '处理完成!'

        currentDocument.value = response
        messages.value = []

        ElMessage.success('PDF文档处理成功!')
        
        // 添加欢迎消息
        addMessage('assistant', `您好！我已经成功处理了您的PDF文档《${response.original_filename}》。文档包含${response.character_count.toLocaleString()}个字符。您可以开始向我提问任何关于这份文档的问题。`)
        
      } catch (error) {
        console.error('文件处理失败:', error)
        const friendlyMessage = getFriendlyErrorMessage(error)
        ElMessage.error(friendlyMessage)
      } finally {
        uploading.value = false
        uploadProgress.value = 0
      }
    }

    // 添加消息
    const addMessage = (role, content) => {
      messages.value.push({
        role,
        content,
        timestamp: new Date()
      })
      nextTick(() => {
        scrollToBottom()
      })
    }

    // 发送问题
    const sendQuestion = async () => {
      if (!currentQuestion.value.trim() || isResponding.value) return

      const question = currentQuestion.value.trim()
      addMessage('user', question)
      currentQuestion.value = ''
      
      isResponding.value = true
      currentResponse.value = ''

      try {
        const reader = await httpClient.postStream('/chat/query', {
          processedDocId: currentDocument.value.processedDocId,
          question: question
        })
        const decoder = new TextDecoder()
        let fullResponse = ''

        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          const chunk = decoder.decode(value)
          fullResponse += chunk
          currentResponse.value = fullResponse
          
          nextTick(() => {
            scrollToBottom()
          })
        }

        // 添加完整回答到消息列表
        addMessage('assistant', fullResponse)
        
      } catch (error) {
        console.error('发送问题失败:', error)
        ElMessage.error('发送问题失败，请重试')
        addMessage('assistant', '抱歉，处理您的问题时出现错误，请重试。')
      } finally {
        isResponding.value = false
        currentResponse.value = ''
      }
    }

    // 生成摘要
    const getSummary = async () => {
      summaryLoading.value = true
      try {
        const response = await httpClient.get(`/chat/summary/${currentDocument.value.processed_doc_id}`)
        addMessage('assistant', `📝 **文档摘要**\n\n${response.summary}`)
        ElMessage.success('摘要生成成功')
      } catch (error) {
        console.error('生成摘要失败:', error)
        ElMessage.error('生成摘要失败')
      } finally {
        summaryLoading.value = false
      }
    }

    // 重置文档
    const resetDocument = async () => {
      try {
        await ElMessageBox.confirm('确定要重新上传文档吗？当前对话记录将会丢失。', '确认操作', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning',
        })
        
        currentDocument.value = null
        messages.value = []
        currentQuestion.value = ''
        
      } catch {
        // 用户取消
      }
    }

    // 滚动到底部
    const scrollToBottom = () => {
      if (messagesContainer.value) {
        messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
      }
    }

    // 格式化消息
    const formatMessage = (content) => {
      return content.replace(/\n/g, '<br>')
    }

    // 格式化时间
    const formatTime = (date) => {
      return new Date(date).toLocaleTimeString('zh-CN', {
        hour: '2-digit',
        minute: '2-digit'
      })
    }

    // 格式化日期
    const formatDate = (dateString) => {
      return new Date(dateString).toLocaleString('zh-CN')
    }

    onMounted(() => {
      loadStrategies()
    })

    return {
      strategies,
      selectedStrategy,
      currentDocument,
      uploading,
      uploadStatus,
      uploadProgress,
      messages,
      currentQuestion,
      isResponding,
      currentResponse,
      summaryLoading,
      messagesContainer,
      beforeUpload,
      handleFileUpload,
      sendQuestion,
      getSummary,
      resetDocument,
      formatMessage,
      formatTime,
      formatDate
    }
  }
}
</script>

<style scoped>
.pdf-reader-container {
  padding: 20px;
  background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
  min-height: 100vh;
}

.main-card {
  max-width: 1200px;
  margin: 0 auto;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
}

.card-header {
  text-align: center;
}

.title {
  font-size: 24px;
  font-weight: bold;
  color: #303133;
  display: block;
  margin-bottom: 8px;
}

.subtitle {
  color: #606266;
  font-size: 14px;
}

/* 上传区域 */
.upload-section {
  padding: 20px 0;
}

.upload-card {
  text-align: center;
  border: 2px dashed #e4e7ed;
  background: #fafafa;
}

.upload-area {
  margin: 20px 0;
}

.strategy-selection {
  margin-top: 30px;
  text-align: left;
}

.strategy-options {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.strategy-radio {
  margin: 0;
  padding: 15px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  background: white;
  transition: all 0.3s;
}

.strategy-radio:hover {
  border-color: #409eff;
  background: #f0f9ff;
}

.strategy-info strong {
  color: #303133;
  display: block;
  margin-bottom: 5px;
}

.strategy-info p {
  color: #606266;
  font-size: 13px;
  margin: 0;
}

/* 对话区域 */
.chat-section {
  padding: 20px 0;
}

.doc-info-card {
  margin-bottom: 20px;
}

.doc-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.doc-details h3 {
  margin: 0 0 8px 0;
  color: #303133;
}

.doc-stats {
  color: #909399;
  font-size: 13px;
  margin-left: 10px;
}

.conversation-area {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.chat-card {
  height: 500px;
  display: flex;
  flex-direction: column;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background: #f8f9fa;
}

.message {
  margin-bottom: 20px;
  display: flex;
}

.message.user {
  justify-content: flex-end;
}

.message.assistant {
  justify-content: flex-start;
}

.message-content {
  max-width: 70%;
  padding: 12px 16px;
  border-radius: 12px;
  background: white;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.message.user .message-content {
  background: #409eff;
  color: white;
}

.message-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.role-label {
  font-weight: bold;
  font-size: 13px;
}

.timestamp {
  font-size: 11px;
  opacity: 0.7;
}

.message-text {
  line-height: 1.5;
}

.typing-indicator {
  display: inline-flex;
  gap: 3px;
  margin-right: 8px;
}

.typing-indicator span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #409eff;
  animation: typing 1.4s infinite;
}

.typing-indicator span:nth-child(2) {
  animation-delay: 0.2s;
}

.typing-indicator span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes typing {
  0%, 60%, 100% {
    transform: scale(1);
  }
  30% {
    transform: scale(1.5);
  }
}

.input-card {
  background: white;
}

.chat-input-area {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.question-input {
  width: 100%;
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.input-tips {
  color: #909399;
}

/* 加载状态 */
.loading-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
}

.loading-card {
  min-width: 400px;
  text-align: center;
}

.loading-content {
  padding: 20px;
}

.loading-icon {
  font-size: 48px;
  color: #409eff;
  margin-bottom: 20px;
  animation: spin 2s linear infinite;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

.loading-content h3 {
  margin: 20px 0 10px 0;
  color: #303133;
}

.loading-content p {
  color: #606266;
  margin-bottom: 20px;
}
</style>