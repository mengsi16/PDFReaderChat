<template>
  <div class="log-monitor-page">
    <div class="page-header">
      <h2>实时日志监控</h2>
      <p>查看后端系统实时产生的日志信息</p>
    </div>
    
    <div class="status-panel">
      <el-card shadow="hover">
        <template #header>
          <div class="card-header">
            <el-icon><InfoFilled /></el-icon>
            <span>连接状态</span>
          </div>
        </template>
        
        <div class="connection-info">
          <div class="info-item">
            <div class="label">连接状态:</div>
            <div class="value">
              <el-tag :type="connectionStatus.type" size="small">
                {{ connectionStatus.text }}
              </el-tag>
            </div>
          </div>
          <div class="info-item">
            <div class="label">显示日志:</div>
            <div class="value">{{ logs.length }} 条</div>
          </div>
          <div class="info-item">
            <div class="label">存储日志:</div>
            <div class="value">{{ logStats.storedCount }} 条</div>
          </div>
        </div>
      </el-card>
    </div>
    
    <div class="log-container">
      <el-card shadow="hover">
        <template #header>
          <div class="log-header">
            <span>实时日志</span>
            <div class="log-controls">
              <el-switch
                v-model="autoScroll"
                active-text="自动滚动"
                size="small"
                style="margin-right: 10px;"
              />
              <el-button size="small" @click="clearLogs" type="danger">清空日志</el-button>
            </div>
          </div>
        </template>
        
        <div class="logs-wrapper" ref="logsWrapper">
          <div v-if="logs.length === 0" class="empty-logs">
            <el-empty description="暂无日志信息，等待后端系统产生日志..." />
          </div>
          
          <div v-else class="logs-list">
            <div 
              v-for="(log, index) in logs" 
              :key="log.id || index"
              :class="['log-item', `log-${log.level.toLowerCase()}`]"
            >
              <div class="log-icon">{{ getLogIcon(log.level) }}</div>
              <div class="log-content">
                <div class="log-meta">
                  <span class="log-time">{{ formatTime(log.timestamp) }}</span>
                  <span class="log-level" :class="`level-${log.level.toLowerCase()}`">{{ log.level }}</span>
                  <span class="log-module">{{ log.module }}</span>
                </div>
                <div class="log-message">{{ log.message }}</div>
              </div>
            </div>
          </div>
        </div>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { ElNotification } from 'element-plus'
import { InfoFilled } from '@element-plus/icons-vue'
import { logsApi } from '../services/api'

// 响应式数据
const logs = ref([])
const autoScroll = ref(true)
const logsWrapper = ref(null)
const connectionStatus = ref({ type: 'info', text: '未连接' })
const lastLogId = ref(null)
const logStats = ref({ total: 0, storedCount: 0 })

let pollingTimer = null
let socket = null

// 加载结构化日志
const loadStructuredLogs = async (isInitial = false) => {
  try {
    const params = {
      limit: 100
    }
    
    // 如果不是初始加载，传入 lastLogId 进行增量获取
    if (!isInitial && lastLogId.value) {
      params.sinceId = lastLogId.value
    }
    
    const response = await logsApi.getLogs(params)
    
    if (response.logs && response.logs.length > 0) {
      if (isInitial) {
        // 初始加载：替换所有日志，最新的在前面
        logs.value = response.logs.reverse()
      } else {
        // 增量加载：将新日志添加到前面
        logs.value.unshift(...response.logs.reverse())
      }
      
      // 更新最后一条日志的ID
      if (response.logs.length > 0) {
        lastLogId.value = response.logs[response.logs.length - 1].id
      }
      
      // 限制显示的日志数量
      if (logs.value.length > 1000) {
        logs.value = logs.value.slice(0, 500)
      }
      
      // 自动滚动到顶部（最新日志）
      if (autoScroll.value) {
        scrollToTop()
      }
    }
    
    // 更新统计信息
    logStats.value = {
      total: response.total || 0,
      storedCount: response.total || 0
    }
    
    connectionStatus.value = { type: 'success', text: '已连接' }
    
  } catch (error) {
    console.error('获取日志失败:', error)
    connectionStatus.value = { type: 'danger', text: '连接失败' }
  }
}

// 获取日志状态
const getLogStatus = async () => {
  try {
    const status = await logsApi.getStatus()
    if (status.storedLogsCount !== undefined) {
      logStats.value.storedCount = status.storedLogsCount
    }
  } catch (error) {
    console.error('获取日志状态失败:', error)
  }
}

// 启动日志轮询
const startLogPolling = () => {
  // 首次加载日志
  loadStructuredLogs(true)
  
  // 设置定时轮询，获取新日志
  pollingTimer = setInterval(() => {
    loadStructuredLogs(false)
  }, 2000) // 每2秒轮询一次
  
  // 设置状态轮询
  setInterval(getLogStatus, 5000) // 每5秒更新一次状态
}

// 停止日志轮询
const stopLogPolling = () => {
  if (pollingTimer) {
    clearInterval(pollingTimer)
    pollingTimer = null
  }
}

// WebSocket连接（保留作为备用）
const connectWebSocket = () => {
  try {
    // 获取当前页面的主机地址
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = window.location.hostname
    const port = '8000' // 后端端口
    const wsUrl = `${protocol}//${host}:${port}/api/ws/logs`
    
    socket = new WebSocket(wsUrl)
    
    socket.onopen = () => {
      connectionStatus.value = { type: 'success', text: '已连接' }
      console.log('WebSocket日志连接已建立')
    }
    
    socket.onmessage = (event) => {
      try {
        const logEntry = JSON.parse(event.data)
        logs.value.unshift(logEntry) // 新日志添加到顶部
        
        // 限制日志数量，避免内存溢出
        if (logs.value.length > 1000) {
          logs.value = logs.value.slice(0, 500)
        }
        
        // 自动滚动到顶部（因为新日志在顶部）
        if (autoScroll.value) {
          scrollToTop()
        }
      } catch (error) {
        console.error('解析日志消息失败:', error)
      }
    }
    
    socket.onclose = () => {
      connectionStatus.value = { type: 'warning', text: '连接已断开' }
      console.log('WebSocket日志连接已关闭')
      
      // 3秒后尝试重连
      setTimeout(() => {
        if (socket && socket.readyState === WebSocket.CLOSED) {
          connectWebSocket()
        }
      }, 3000)
    }
    
    socket.onerror = (error) => {
      connectionStatus.value = { type: 'danger', text: '连接错误' }
      console.error('WebSocket日志连接错误:', error)
    }
    
  } catch (error) {
    connectionStatus.value = { type: 'danger', text: '连接失败' }
    console.error('WebSocket连接创建失败:', error)
  }
}

// 断开WebSocket连接
const disconnectWebSocket = () => {
  if (socket) {
    socket.close()
    socket = null
  }
}

// 清空日志
const clearLogs = async () => {
  try {
    await logsApi.clear()
    logs.value = []
    lastLogId.value = null
    logStats.value = { total: 0, storedCount: 0 }
    
    ElNotification({
      title: '日志已清空',
      type: 'success',
      duration: 2000
    })
  } catch (error) {
    console.error('清空日志失败:', error)
    ElNotification({
      title: '清空日志失败',
      message: error.message,
      type: 'error',
      duration: 3000
    })
  }
}

// 滚动到顶部
const scrollToTop = async () => {
  await nextTick()
  if (logsWrapper.value) {
    logsWrapper.value.scrollTop = 0
  }
}

// 获取日志图标
const getLogIcon = (level) => {
  const iconMap = {
    'DEBUG': '🔍',
    'INFO': 'ℹ️',
    'SUCCESS': '✅',
    'WARNING': '⚠️',
    'ERROR': '❌',
    'CRITICAL': '🚨'
  }
  return iconMap[level] || '📝'
}

// 格式化时间
const formatTime = (timestamp) => {
  if (!timestamp) return ''
  const date = new Date(timestamp)
  return date.toLocaleTimeString('zh-CN', {
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
}

// 组件挂载时启动日志轮询
onMounted(() => {
  startLogPolling()
  // 可选：如果需要WebSocket备用连接
  // connectWebSocket()
})

// 组件卸载时停止轮询和断开连接
onBeforeUnmount(() => {
  stopLogPolling()
  disconnectWebSocket()
})
</script>

<style scoped>
.log-monitor-page {
  padding: 24px;
  background-color: #f5f7fa;
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.page-header {
  margin-bottom: 16px;
  flex-shrink: 0;
}

.page-header h2 {
  margin: 0 0 8px 0;
  color: #303133;
  font-size: 24px;
  font-weight: 600;
}

.page-header p {
  margin: 0;
  color: #606266;
  font-size: 14px;
}

.status-panel {
  margin-bottom: 16px;
  flex-shrink: 0;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.connection-info {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.info-item {
  display: flex;
  gap: 8px;
  align-items: center;
}

.label {
  font-weight: bold;
  color: #606266;
  min-width: 100px;
}

.value {
  color: #303133;
}

.log-container {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.log-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.log-controls {
  display: flex;
  align-items: center;
}

.logs-wrapper {
  max-height: calc(100vh - 250px);
  overflow-y: auto;
  background-color: #ffffff;
  border-radius: 4px;
  padding: 12px;
}

.empty-logs {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 300px;
}

.logs-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.log-item {
  display: flex;
  align-items: flex-start;
  padding: 12px;
  background-color: #ffffff;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  border-left-width: 4px;
  transition: all 0.2s ease;
}

.log-item:hover {
  background-color: #f8f9fa;
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

/* 日志级别颜色 */
.log-item.log-info {
  border-left-color: #409eff;
}

.log-item.log-success {
  border-left-color: #67c23a;
}

.log-item.log-warning {
  border-left-color: #e6a23c;
}

.log-item.log-error {
  border-left-color: #f56c6c;
}

.log-item.log-debug {
  border-left-color: #909399;
}

.log-item.log-critical {
  border-left-color: #f56c6c;
}

.log-icon {
  flex-shrink: 0;
  font-size: 18px;
  margin-right: 12px;
  width: 24px;
  text-align: center;
  line-height: 1.2;
}

.log-content {
  flex: 1;
  min-width: 0;
}

.log-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  flex-wrap: wrap;
}

.log-time {
  font-size: 12px;
  color: #909399;
  font-family: 'Courier New', monospace;
  background-color: #f5f7fa;
  padding: 2px 6px;
  border-radius: 4px;
  min-width: 80px;
  flex-shrink: 0;
}

.log-level {
  font-size: 12px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 4px;
  text-transform: uppercase;
  min-width: 60px;
  text-align: center;
  flex-shrink: 0;
}

.log-level.level-info {
  background-color: #e1f3ff;
  color: #409eff;
}

.log-level.level-success {
  background-color: #e1f5e1;
  color: #67c23a;
}

.log-level.level-warning {
  background-color: #fdf6ec;
  color: #e6a23c;
}

.log-level.level-error {
  background-color: #fef0f0;
  color: #f56c6c;
}

.log-level.level-debug {
  background-color: #f4f4f5;
  color: #909399;
}

.log-level.level-critical {
  background-color: #fef0f0;
  color: #f56c6c;
}

.log-module {
  font-size: 12px;
  color: #606266;
  background-color: #f0f2f5;
  padding: 2px 6px;
  border-radius: 4px;
  font-weight: 500;
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex-shrink: 0;
}

.log-message {
  color: #303133;
  font-size: 14px;
  line-height: 1.5;
  word-break: break-word;
  white-space: pre-wrap;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif;
}

/* 滚动条样式 */
.logs-wrapper::-webkit-scrollbar {
  width: 8px;
}

.logs-wrapper::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 4px;
}

.logs-wrapper::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 4px;
}

.logs-wrapper::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .log-monitor-page {
    padding: 16px;
  }
  
  .log-meta {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }
  
  .log-item {
    padding: 8px;
  }
  
  .log-icon {
    margin-right: 8px;
  }
}
</style>

