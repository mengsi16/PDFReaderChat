<template>
  <div class="chat-page">
    <!-- 顶部工具栏 -->
    <div class="chat-header">
      <div class="header-left">
        <!-- 会话列表按钮 -->
        <el-button 
          text 
          :icon="Menu" 
          @click="showSessionList = !showSessionList"
          class="session-toggle"
        >
          {{ sessions.length > 0 ? `${sessions.length}个对话` : '对话列表' }}
        </el-button>
        
        <!-- 当前文档信息 -->
        <div v-if="currentDocument" class="current-doc">
          <el-icon><Document /></el-icon>
          <span>{{ currentDocument.original_title }}</span>
        </div>
      </div>
      
      <div class="header-right">
        <!-- PDF上传按钮 -->
        <el-button 
          type="primary" 
          :icon="Upload"
          @click="showUploadDialog = true"
          size="small"
        >
          上传PDF
        </el-button>
        
        <!-- 模型设置按钮 -->
        <el-button 
          text 
          :icon="Setting"
          @click="showModelConfig = true"
          size="small"
        >
          模型设置
        </el-button>
        
        <!-- 超时设置按钮 -->
        <el-button 
          text 
          :icon="Timer"
          @click="showTimeoutConfig = true"
          size="small"
        >
          超时设置
        </el-button>
        <!-- 选择模式开关 -->
        <el-button text size="small" @click="toggleSelectionMode">
          {{ isSelectionMode ? '退出选择' : '选择消息' }}
        </el-button>
        <el-badge v-if="isSelectionMode" :value="selectedMessageIds.size" type="primary" />
      </div>
    </div>

    <!-- 会话列表侧边栏 -->
    <el-drawer
      v-model="showSessionList"
      title="对话会话"
      :direction="'ltr'"
      size="300px"
    >
      <div class="session-list">
        <div v-if="sessions.length === 0" class="empty-sessions">
          <el-empty description="暂无对话会话" :image-size="60" />
        </div>
        
        <div v-else>
          <div 
            v-for="session in sessions"
            :key="session.id"
            :class="['session-item', { 'active': currentSession?.id === session.id }]"
            @click="switchSession(session.id)"
          >
            <div class="session-title">{{ session.title }}</div>
            <div class="session-meta">
              <span>{{ session.document?.original_title }}</span>
              <span>{{ formatTime(session.updatedAt) }}</span>
            </div>
            <el-button 
              text 
              size="small"
              :icon="Delete"
              @click.stop="deleteSession(session.id)"
              class="delete-btn"
            >
            </el-button>
          </div>
        </div>
      </div>
    </el-drawer>

    <!-- 主对话区域 -->
    <div class="chat-main">
      <!-- 对话消息区域 -->
      <div class="chat-messages" ref="chatContainer">
        <div v-if="chatMessages.length === 0" class="empty-chat">
          <div class="welcome-content">
            <el-icon size="80" color="#ddd"><ChatRound /></el-icon>
            <h3>欢迎使用PDF对话助手</h3>
            <p>上传PDF文档开始智能对话</p>
            <el-button type="primary" @click="showUploadDialog = true">
              <el-icon><Upload /></el-icon>
              上传PDF文档
            </el-button>
          </div>
        </div>
        
        <div v-else class="messages-list">
          <div 
            v-for="message in chatMessages" 
            :key="message.id || `temp_${message.timestamp}`"
            :class="['message-item', message.role === 'user' ? 'user-message' : 'assistant-message']"
          >
            <div class="message-avatar">
              <el-icon v-if="message.role === 'user'">
                <User />
              </el-icon>
              <el-icon v-else>
                <Service />
              </el-icon>
            </div>
            <div class="message-content">
              <div v-if="isSelectionMode" class="select-checkbox">
                <el-checkbox 
                  :model-value="selectedMessageIds.has(message.id || `temp_${message.timestamp}`)" 
                  @change="val => toggleSelect(message.id || `temp_${message.timestamp}`, val)" 
                />
              </div>
              <div class="message-text">{{ message.content }}</div>
              <div class="message-time">{{ formatTime(message.timestamp) }}</div>
            </div>
          </div>
        </div>
      </div>
      
      <!-- 输入区域 -->
      <div class="chat-input-area">
        <div v-if="isSelectionMode" class="selection-actions">
          <div>已选择 {{ selectedMessageIds.size }} 条</div>
          <div class="actions">
            <el-button @click="toggleSelectionMode">取消</el-button>
            <el-button type="primary" :disabled="selectedMessageIds.size===0" @click="showForwardDialog = true">转发</el-button>
          </div>
        </div>
        <div class="input-container">
          <el-input
            v-model="currentMessage"
            type="textarea"
            :rows="3"
            placeholder="输入问题，开始与PDF对话..."
            @keydown.ctrl.enter="sendMessage"
            :disabled="!currentDocument || sending"
            class="message-input"
          />
          <div class="input-actions">
            <div class="input-tips">
              <span v-if="!currentDocument" class="tip-warning">请先上传PDF文档</span>
              <span v-else class="tip-normal">Ctrl+Enter 发送</span>
            </div>
            <el-button 
              type="primary" 
              @click="sendMessage"
              :loading="sending"
              :disabled="!currentMessage.trim() || !currentDocument"
            >
              发送
            </el-button>
          </div>
        </div>
      </div>
    </div>

    <!-- PDF上传对话框 -->
    <el-dialog
      v-model="showUploadDialog"
      title="上传PDF文档"
      width="500px"
      :close-on-click-modal="false"
    >
      <div class="upload-section">
        <FileUpload 
          :available-models="activeVisionModels"
          @upload-success="handleUploadSuccess"
          @upload-error="handleUploadError"
        />
        
        <!-- 处理策略选择 -->
        <div v-if="tempDocument" class="strategy-section">
          <el-divider content-position="left">处理策略</el-divider>
          <DocumentProcessingStrategy 
            :file-type="'pdf'"
            :available-models="activeVisionModels"
            @strategy-change="handleStrategyChange"
          />
        </div>
      </div>
      
      <template #footer>
        <el-button @click="showUploadDialog = false">取消</el-button>
        <el-button 
          type="primary" 
          @click="confirmUpload"
          :disabled="!tempDocument"
        >
          开始对话
        </el-button>
      </template>
    </el-dialog>

    <!-- 模型配置对话框 -->
    <el-dialog
      v-model="showModelConfig"
      title="模型配置"
      width="600px"
    >
      <ModelSelector />
      
      <template #footer>
        <el-button type="primary" @click="showModelConfig = false">确定</el-button>
      </template>
    </el-dialog>

    <!-- 超时配置对话框 -->
    <el-dialog
      v-model="showTimeoutConfig"
      title="超时设置"
      width="500px"
    >
      <div class="timeout-config">
        <el-form label-width="120px">
          <el-form-item label="聊天超时时间">
            <el-input-number
              v-model="chatTimeoutMinutes"
              :min="1"
              :max="30"
              :step="1"
              size="large"
              style="width: 200px"
            />
            <span style="margin-left: 10px; color: #666;">分钟</span>
          </el-form-item>
          <el-form-item>
            <el-text size="small" type="info">
              较慢的模型（如 Ollama）建议设置更长的超时时间。默认 5 分钟。
            </el-text>
          </el-form-item>
        </el-form>
        
        <div class="timeout-presets">
          <el-text size="small">快速设置：</el-text>
          <el-button-group style="margin-left: 10px;">
            <el-button size="small" @click="chatTimeoutMinutes = 2">2分钟</el-button>
            <el-button size="small" @click="chatTimeoutMinutes = 5">5分钟</el-button>
            <el-button size="small" @click="chatTimeoutMinutes = 10">10分钟</el-button>
            <el-button size="small" @click="chatTimeoutMinutes = 15">15分钟</el-button>
          </el-button-group>
        </div>
      </div>
      
      <template #footer>
        <el-button @click="showTimeoutConfig = false">取消</el-button>
        <el-button type="primary" @click="saveTimeoutConfig">保存</el-button>
      </template>
    </el-dialog>

  <!-- 转发模态框 -->
  <ForwardModal v-model="showForwardDialog" :message-ids="Array.from(selectedMessageIds)" @success="onForwardSuccess" />
  </div>
</template>

<script setup>
import { ref, computed, nextTick, onMounted } from 'vue'
import { ElMessage, ElNotification, ElMessageBox } from 'element-plus'
import { 
  Menu,
  Document, 
  Upload, 
  Setting, 
  ChatRound, 
  User, 
  Service,
  Delete,
  Timer
} from '@element-plus/icons-vue'
import FileUpload from '../components/FileUpload.vue'
import DocumentProcessingStrategy from '../components/DocumentProcessingStrategy.vue'
import ModelSelector from '../components/ModelSelector.vue'
import { useChatStore } from '../stores/chat.js'
import { useProviderStore } from '../stores/provider.js'
import { pdfChatApi, sessionsApi } from '../services/api'
import ForwardModal from '../components/ForwardModal.vue'

// 使用聊天store
const chatStore = useChatStore()
// 使用提供商store
const providerStore = useProviderStore()

// 界面状态
const showSessionList = ref(false)
const showUploadDialog = ref(false)
const showModelConfig = ref(false)
const showTimeoutConfig = ref(false)
const currentMessage = ref('')
const sending = ref(false)
const chatContainer = ref(null)
const isSelectionMode = ref(false)
const selectedMessageIds = ref(new Set())
const showForwardDialog = ref(false)

// 超时配置
const chatTimeoutMinutes = ref(5) // 默认5分钟

// 临时存储上传的文档（在确认前）
const tempDocument = ref(null)
const tempStrategy = ref(null)

// 从store获取状态
const currentSession = computed(() => chatStore.currentSession)
const sessions = computed(() => chatStore.sessions)
const currentDocument = computed(() => chatStore.currentDocument)
const processingStrategy = computed(() => chatStore.processingStrategy)
const chatMessages = computed(() => chatStore.chatMessages)
const activeVisionModels = computed(() => providerStore.activeVisionModels)

// 切换会话
const switchSession = (sessionId) => {
  chatStore.switchSession(sessionId)
  showSessionList.value = false
  scrollToBottom()
  // 退出选择模式
  isSelectionMode.value = false
  selectedMessageIds.value = new Set()
}

// 删除会话
const deleteSession = async (sessionId) => {
  try {
    await ElMessageBox.confirm(
      '确定要删除这个对话会话吗？',
      '删除确认',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    chatStore.deleteSession(sessionId)
    ElMessage.success('会话已删除')
  } catch {
    // 用户取消删除
  }
}

// 处理文档上传成功（临时存储）
const handleUploadSuccess = (uploadResult) => {
  tempDocument.value = uploadResult
  ElMessage.success('文档上传成功，请选择处理策略')
}

// 处理文档上传错误
const handleUploadError = (error) => {
  ElMessage.error(`上传失败: ${error}`)
}

// 处理处理策略变化（临时存储）
const handleStrategyChange = (strategy) => {
  tempStrategy.value = strategy
}

// 确认上传并创建新会话
const confirmUpload = async () => {
  if (!tempDocument.value) return
  
  // 创建新会话
  const newSession = await chatStore.createSession(tempDocument.value, tempStrategy.value)
  
  if (newSession) {
    // 设置处理策略
    if (tempStrategy.value) {
      chatStore.updateProcessingStrategy(tempStrategy.value)
    }
    
    // 重置临时状态
    tempDocument.value = null
    tempStrategy.value = null
    showUploadDialog.value = false
    
    ElNotification.success({
      title: '会话创建成功',
      message: '可以开始与PDF对话了！'
    })
  } else {
    ElMessage.error(chatStore.chatState.error || '创建会话失败')
  }
}

// 发送消息
const sendMessage = async () => {
  if (sending.value) return
  if (!currentMessage.value.trim() || !currentDocument.value || !currentSession.value) return
  
  const userMessage = {
    role: 'user',
    content: currentMessage.value,
  }
  
  const messageToSend = currentMessage.value
  currentMessage.value = ''
  
  // 先将用户消息添加到UI（本地），避免与/pdf-chat端点重复入库
  chatStore.addStreamMessage(userMessage)
  
  sending.value = true
  scrollToBottom()

  // 使用新的流式消息方法添加助理消息
  const assistantMessage = chatStore.addStreamMessage({
    role: 'assistant',
    content: ''
  })
  scrollToBottom()
  
  try {
    const strategyInfo = processingStrategy.value || {};
    const strategyName = strategyInfo.strategy || 'default';
    
    // 提取额外的配置，并排除掉 strategy 和 fileType 字段
    const strategyConfig = { ...strategyInfo };
    delete strategyConfig.strategy;
    delete strategyConfig.fileType;

  const reader = await pdfChatApi.chatStream({
      fileId: currentSession.value.document.fileId || currentSession.value.document.file_id,
      message: messageToSend,
      sessionId: currentSession.value.id,
      processingStrategy: strategyName,
      timeout: chatTimeoutMinutes.value * 60 * 1000  // 用户配置的超时时间（转换为毫秒）
    });
    
  const decoder = new TextDecoder();
  let fullContent = '';
    
    const processStream = async () => {
      while (true) {
        const { done, value } = await reader.read()
        if (done) {
          // 完成流式消息（后端已入库，前端不再重复写入）
          break
        }
        
        const chunk = decoder.decode(value, { stream: true })
        fullContent += chunk
        
        // 更新UI中的消息内容
        chatStore.updateStreamMessage(assistantMessage.id, fullContent)
        scrollToBottom()
      }
    }
    
    await processStream()

  } catch (error) {
    console.error(`对话失败:`, error)
    ElMessage.error(`对话失败: ${error.message}`)
    
    // 更新助理消息显示错误
    chatStore.updateStreamMessage(assistantMessage.id, `对话失败: ${error.message}`)
  } finally {
  sending.value = false
  }
}

// 选择模式相关
const toggleSelectionMode = () => {
  isSelectionMode.value = !isSelectionMode.value
  if (!isSelectionMode.value) selectedMessageIds.value = new Set()
}
const toggleSelect = (id, checked) => {
  // 为没有ID的消息生成临时ID（通常是流式消息）
  if (!id) {
    // 查找对应消息的timestamp作为临时标识
    const message = chatMessages.value.find(m => !m.id)
    if (message && message.timestamp) {
      id = `temp_${message.timestamp}`
    } else {
      return // 如果无法生成标识，则跳过
    }
  }
  const set = new Set(selectedMessageIds.value)
  if (checked) set.add(id)
  else set.delete(id)
  selectedMessageIds.value = set
}
const onForwardSuccess = async (resp) => {
  ElMessage.success(`已转发 (${resp.mode === 'summarized' ? '摘要' : '复制'}) 到会话`)
  isSelectionMode.value = false
  selectedMessageIds.value = new Set()
  // 刷新目标会话列表
  await chatStore.loadSessions()
  if (resp?.targetSessionId) {
    await chatStore.switchSession(resp.targetSessionId)
  }
}

// 滚动到底部
const scrollToBottom = async () => {
  await nextTick()
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
}

// 格式化时间
const formatTime = (timestamp) => {
  if (!timestamp) return ''
  return new Date(timestamp).toLocaleString('zh-CN')
}

// 保存超时配置
const saveTimeoutConfig = () => {
  // 保存到 localStorage
  localStorage.setItem('chat-timeout-minutes', chatTimeoutMinutes.value.toString())
  showTimeoutConfig.value = false
  ElMessage.success(`超时时间已设置为 ${chatTimeoutMinutes.value} 分钟`)
}

// 加载超时配置
const loadTimeoutConfig = () => {
  const saved = localStorage.getItem('chat-timeout-minutes')
  if (saved) {
    chatTimeoutMinutes.value = parseInt(saved, 10) || 5
  }
}

// 组件挂载时加载会话
onMounted(() => {
  chatStore.loadSessions()
  loadTimeoutConfig()
})
</script>

<style scoped>
.chat-page {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
}

.chat-header {
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 20px;
  background: white;
  border-bottom: 1px solid #e4e7ed;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 20px;
}

.session-toggle {
  font-size: 16px;
}

.current-doc {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #666;
  font-size: 14px;
}

.header-right {
  display: flex;
  gap: 12px;
}

.session-list {
  height: 100%;
}

.empty-sessions {
  text-align: center;
  margin-top: 100px;
}

.session-item {
  padding: 12px;
  border-bottom: 1px solid #eee;
  cursor: pointer;
  position: relative;
  transition: background-color 0.2s;
}

.session-item:hover {
  background: #f5f7fa;
}

.session-item.active {
  background: #e6f7ff;
  border-left: 3px solid #409eff;
}

.session-title {
  font-weight: 500;
  margin-bottom: 4px;
  color: #333;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.session-meta {
  font-size: 12px;
  color: #999;
  display: flex;
  justify-content: space-between;
}

.delete-btn {
  position: absolute;
  top: 8px;
  right: 8px;
  opacity: 0;
  transition: opacity 0.2s;
}

.session-item:hover .delete-btn {
  opacity: 1;
}

.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.empty-chat {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.welcome-content {
  text-align: center;
  color: #666;
}

.welcome-content h3 {
  margin: 20px 0 10px;
  color: #333;
}

.welcome-content p {
  margin-bottom: 30px;
}

.messages-list {
  max-width: 800px;
  margin: 0 auto;
}

.message-item {
  display: flex;
  margin-bottom: 20px;
  gap: 12px;
}

.user-message {
  flex-direction: row-reverse;
}

.message-avatar {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: #409eff;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.user-message .message-avatar {
  background: #67c23a;
}

.message-content {
  flex: 1;
  max-width: 70%;
}

.user-message .message-content {
  text-align: right;
}

.message-text {
  background: white;
  padding: 12px 16px;
  border-radius: 12px;
  border: 1px solid #e4e7ed;
  margin-bottom: 4px;
  word-wrap: break-word;
  white-space: pre-wrap;
}

.user-message .message-text {
  background: #409eff;
  color: white;
  border-color: #409eff;
}

.message-time {
  font-size: 12px;
  color: #999;
  padding: 0 4px;
}

.chat-input-area {
  background: white;
  border-top: 1px solid #e4e7ed;
  padding: 20px;
}

.input-container {
  max-width: 800px;
  margin: 0 auto;
}

.message-input {
  margin-bottom: 12px;
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.input-tips {
  font-size: 12px;
}

.tip-warning {
  color: #f56c6c;
}

.tip-normal {
  color: #999;
}

.upload-section {
  margin-bottom: 20px;
}

.strategy-section {
  margin-top: 20px;
}

.timeout-config {
  margin-bottom: 20px;
}

.timeout-presets {
  margin-top: 15px;
  padding: 10px;
  background: #f9f9f9;
  border-radius: 4px;
  display: flex;
  align-items: center;
}

.select-checkbox {
  margin-bottom: 6px;
}

.selection-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

/* 滚动条样式 */
.chat-messages::-webkit-scrollbar {
  width: 6px;
}

.chat-messages::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 3px;
}

.chat-messages::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 3px;
}

.chat-messages::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}
</style>