<template>
  <el-card class="log-card">
    <template #header>
      <div class="card-header">
        <div class="header-left">
          <el-icon><Document /></el-icon>
          <span>实时日志</span>
          <el-tag v-if="taskId" type="info" size="small">{{ taskId.slice(0, 8) }}...</el-tag>
          <el-tag v-if="logs.length > 0" type="success" size="small">{{ logs.length }} 条日志</el-tag>
        </div>
        <div class="header-actions">
          <el-switch
            v-model="autoScroll"
            active-text="自动滚动"
            inactive-text=""
            size="small"
            style="margin-right: 10px;"
          />
          <el-button size="small" @click="clearLogs" :icon="Delete">清空</el-button>
          <el-button size="small" @click="scrollToBottom" :icon="Bottom">滚动到底部</el-button>
          <el-button 
            v-if="taskId && !isCompleted" 
            size="small" 
            type="danger" 
            @click="cancelTask"
            :loading="cancelling"
            :icon="Close"
          >
            取消任务
          </el-button>
        </div>
      </div>
    </template>

    <el-scrollbar class="log-container" ref="scrollbarRef" @scroll="handleScroll" height="calc(100vh - 200px)">
      <div v-if="logs.length === 0" class="log-empty">
        <el-empty description="暂无日志信息" />
      </div>
      
      <div v-else class="log-content">
        <transition-group name="log-fade">
          <el-card
            v-for="(log, index) in displayedLogs"
            :key="index"
            :class="['log-entry-card', `log-${log.level}`]"
            shadow="hover"
          >
            <div class="log-entry">
              <div class="log-header">
                <div class="log-time-badge">
                  <el-tag size="small" :type="getLogTagType(log.level)" effect="dark">
                    {{ formatTime(log.timestamp) }}
                  </el-tag>
                </div>
                <div class="log-module-badge" v-if="log.module">
                  <el-tag 
                    :size="getModuleTagSize(log.module)" 
                    :type="getModuleTagType(log.module)"
                    :class="getModuleTagClass(log.module)"
                  >
                    {{ log.module }}
                  </el-tag>
                </div>
                <div class="log-icon-badge">{{ log.icon || getLogIcon(log.level) }}</div>
              </div>
              <div class="log-body">
                <div class="log-message-container">
                  <p 
                    class="log-message"
                    :class="{ 'log-message-collapsed': !expandedLogs[index] && isLongMessage(log.message) }"
                  >
                    {{ log.message }}
                  </p>
                  <div v-if="isLongMessage(log.message)" class="log-expand-controls">
                    <el-button 
                      size="small" 
                      type="primary" 
                      text 
                      @click="toggleLogExpansion(index)"
                      class="log-expand-btn"
                    >
                      {{ expandedLogs[index] ? '收起' : '展开' }}
                      <el-icon>
                        <component :is="expandedLogs[index] ? 'ArrowUp' : 'ArrowDown'" />
                      </el-icon>
                    </el-button>
                  </div>
                </div>
              </div>
            </div>
          </el-card>
        </transition-group>
        
        <div v-if="logs.length > maxDisplayedLogs" class="log-truncated">
          <el-alert
            title="日志过多，仅显示最近的日志"
            type="info"
            :closable="false"
            show-icon
          >
            <template #default>
              <div class="truncated-info">
                共 {{ logs.length }} 条日志，显示最近的 {{ maxDisplayedLogs }} 条
                <el-button type="primary" size="small" @click="showAllLogs = !showAllLogs">
                  {{ showAllLogs ? '仅显示最近日志' : '显示全部日志' }}
                </el-button>
              </div>
            </template>
          </el-alert>
        </div>
      </div>
    </el-scrollbar>

    <div v-if="connectionStatus" class="connection-status">
      <el-tag :type="connectionStatus.type" size="small">
        {{ connectionStatus.text }}
      </el-tag>
    </div>
  </el-card>
</template>

<script setup>
import { ref, watch, nextTick, onUnmounted, onBeforeUnmount, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Document, Delete, Bottom, Close, ArrowUp, ArrowDown } from '@element-plus/icons-vue'
import { logsApi } from '../services/api'

const props = defineProps({
  taskId: {
    type: String,
    default: null
  }
})

const emit = defineEmits(['task-completed', 'task-cancelled'])

const logs = ref([])
const scrollbarRef = ref()
const connectionStatus = ref(null)
const isCompleted = ref(false)
const cancelling = ref(false)
const autoScroll = ref(true)
const userScrolled = ref(false)
const maxDisplayedLogs = ref(500) // 默认最多显示500条日志
const showAllLogs = ref(false)
const expandedLogs = ref({}) // 记录哪些日志是展开的
const maxMessageLength = 200 // 超过这个长度的消息可以折叠
let logStream = null
let scrollDebounceTimer = null

// 计算属性：根据showAllLogs决定显示全部日志还是部分日志
const displayedLogs = computed(() => {
  if (showAllLogs.value || logs.value.length <= maxDisplayedLogs.value) {
    return logs.value
  } else {
    return logs.value.slice(-maxDisplayedLogs.value)
  }
})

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

// 根据日志级别获取对应的标签类型
const getLogTagType = (level) => {
  switch (level?.toLowerCase()) {
    case 'error':
      return 'danger'
    case 'warning':
      return 'warning'
    case 'info':
      return 'info'
    case 'debug':
      return 'info'
    case 'success':
      return 'success'
    default:
      return 'info'
  }
}

// 根据日志级别获取对应的图标
const getLogIcon = (level) => {
  switch (level?.toLowerCase()) {
    case 'error':
      return '❌'
    case 'warning':
      return '⚠️'
    case 'info':
      return 'ℹ️'
    case 'debug':
      return '🔍'
    case 'success':
      return '✅'
    default:
      return '📝'
  }
}

// 根据模块名获取对应的标签类型和颜色
const getModuleTagType = (module) => {
  if (!module) return 'info'
  
  const moduleKey = module.toLowerCase()
  
  // PDF聊天模块
  if (moduleKey.includes('pdf_chat') || moduleKey.includes('pdfchat')) {
    return 'primary'  // 蓝色 - PDF聊天
  }
  
  // PDF处理模块
  if (moduleKey.includes('pdf processor')) {
    return 'success'  // 绿色 - PDF处理器
  }
  
  if (moduleKey.includes('pdf converter')) {
    return 'warning'  // 橙色 - PDF转换器
  }
  
  if (moduleKey.includes('file validator')) {
    return 'info'     // 灰色 - 文件验证器
  }
  
  // AI模型相关模块
  if (moduleKey.includes('chatapi') || moduleKey.includes('chat api')) {
    return 'success'  // 绿色 - 对话API
  }
  
  if (moduleKey.includes('model')) {
    return 'primary'  // 蓝色 - 模型相关
  }
  
  // 系统模块
  if (moduleKey.includes('system')) {
    return 'info'     // 灰色 - 系统
  }
  
  // 默认
  return 'info'
}

// 根据模块层级获取字体大小
const getModuleTagSize = (module) => {
  if (!module) return 'small'
  
  const moduleKey = module.toLowerCase()
  
  // PDF聊天 - 大字体
  if (moduleKey.includes('pdf_chat') || moduleKey.includes('pdfchat')) {
    return 'default'  // 较大
  }
  
  // 核心PDF处理组件 - 中等字体
  if (moduleKey.includes('pdf processor') || 
      moduleKey.includes('pdf converter') ||
      moduleKey.includes('file validator') ||
      moduleKey.includes('chatapi')) {
    return 'small'   // 中等
  }
  
  // 模型相关 - 小字体
  if (moduleKey.includes('model')) {
    return 'small'   // 小字体
  }
  
  return 'small'
}

// 根据模块层级获取字体样式类
const getModuleTagClass = (module) => {
  if (!module) return ''
  
  const moduleKey = module.toLowerCase()
  
  // PDF聊天
  if (moduleKey.includes('pdf_chat') || moduleKey.includes('pdfchat')) {
    return 'module-tag-orchestrator'
  }
  
  // PDF处理组件
  if (moduleKey.includes('pdf processor')) {
    return 'module-tag-processor'
  }
  
  if (moduleKey.includes('pdf converter')) {
    return 'module-tag-converter'
  }
  
  if (moduleKey.includes('file validator')) {
    return 'module-tag-validator'
  }
  
  // 对话相关
  if (moduleKey.includes('chatapi')) {
    return 'module-tag-chat'
  }
  
  // 模型相关
  if (moduleKey.includes('model')) {
    return 'module-tag-model'
  }
  
  return ''
}

// 判断消息是否过长
const isLongMessage = (message) => {
  return message && message.length > maxMessageLength
}

// 切换日志展开/收起状态
const toggleLogExpansion = (index) => {
  expandedLogs.value[index] = !expandedLogs.value[index]
}

const clearLogs = () => {
  logs.value = []
  expandedLogs.value = {}
}

// 检测用户是否手动滚动
const handleScroll = ({ scrollTop, scrollHeight, clientHeight }) => {
  // 判断是否滚动到底部（允许一些误差）
  const isAtBottom = Math.abs(scrollHeight - scrollTop - clientHeight) < 10
  
  // 更新用户滚动状态
  userScrolled.value = !isAtBottom
  
  // 如果用户已经滚动到底部，将自动滚动开关设为true
  if (isAtBottom && !autoScroll.value) {
    autoScroll.value = true
  }
}

// 滚动到底部函数
const scrollToBottom = () => {
  nextTick(() => {
    if (scrollbarRef.value && scrollbarRef.value.wrap$) {
      // 使用 Element Plus 的滚动方法
      scrollbarRef.value.setScrollTop(scrollbarRef.value.wrap$.scrollHeight)
    }
  })
}

const connectToLogStream = async (taskId) => {
  if (logStream) {
    logStream.disconnect()
  }

  if (!taskId) {
    connectionStatus.value = { type: 'info', text: '等待任务开始...' }
    return
  }

  connectionStatus.value = { type: 'warning', text: '正在连接...' }
  console.log('准备连接日志流，task ID:', taskId)
  
  // TODO: LogStreamService 已废弃，需要重构为使用新的 logsApi
  // logStream = new LogStreamService(
  //   taskId,
  //   // onMessage
  //   (logData) => {
  //     console.log('接收到日志:', logData)
  //     logs.value.push(logData)
  //     
  //     // 只有在自动滚动启用且用户没有手动滚动时才自动滚动
  //     if (autoScroll.value && !userScrolled.value) {
  //       scrollToBottom()
  //     }
  //   },
  //   // onError
  //   (error) => {
  //     console.warn('日志流连接问题:', error.message)
  //     connectionStatus.value = { type: 'warning', text: '后端服务未启动' }
  //     
  //     // 添加离线提示日志，但不显示错误弹窗
  //     logs.value.push({
  //       timestamp: new Date().toISOString(),
  //       level: 'info',
  //       icon: '⚠️',
  //       module: 'System',
  //       message: '日志服务连接失败，可能后端服务未启动。页面功能正常，只是无法实时查看日志。'
  //     })
  //     
  //     if (autoScroll.value && !userScrolled.value) {
  //       scrollToBottom()
  //     }
  //   },
  //   // onComplete
  //   (data) => {
  //     console.log('任务完成:', data)
  //     connectionStatus.value = { type: 'success', text: '任务完成' }
  //     isCompleted.value = true
  //     
  //     // 添加完成日志
  //     logs.value.push({
  //       timestamp: new Date().toISOString(),
  //       level: 'success',
  //       icon: '🎉',
  //       module: 'System',
  //       message: '全部任务完成！'
  //     })
  //     
  //     if (autoScroll.value && !userScrolled.value) {
  //       scrollToBottom()
  //     }
  //     emit('task-completed', data)
  //   }
  // )

  // TODO: LogStreamService 已废弃，需要重构为使用新的 logsApi 的轮询机制
  // 临时使用静态连接状态
  connectionStatus.value = { type: 'info', text: '日志查看器已加载' }

  // // 尝试连接，但不阻塞UI
  // try {
  //   await logStream.connect()
  //   connectionStatus.value = { type: 'success', text: '已连接' }
  // } catch (error) {
  //   console.warn('日志流连接失败，但不影响页面使用:', error)
  //   connectionStatus.value = { type: 'warning', text: '离线模式' }
  // }
}

const cancelTask = async () => {
  // 防止重复点击
  if (cancelling.value) {
    return
  }
  
  try {
    // 使用非阻塞的确认对话框
    const result = await ElMessageBox.confirm(
      '确定要取消当前任务吗？',
      '确认取消',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
        closeOnClickModal: false, // 防止意外关闭
        closeOnPressEscape: true,  // 允许ESC关闭
        beforeClose: (action, instance, done) => {
          // 确保对话框能正常关闭
          done()
        }
      }
    ).catch(() => {
      // 用户取消操作，返回特殊值
      return 'cancel'
    })

    // 如果用户取消操作，直接返回
    if (result === 'cancel') {
      return
    }

    cancelling.value = true
    // TODO: 实现任务取消API
    // await logsApi.cancelTask(props.taskId)
    
    ElMessage.success('任务已取消')
    isCompleted.value = true
    connectionStatus.value = { type: 'info', text: '任务已取消' }
    
    emit('task-cancelled')
    
  } catch (error) {
    ElMessage.error(`取消任务失败: ${error.message}`)
  } finally {
    cancelling.value = false
  }
}

// 监听自动滚动开关
watch(autoScroll, (newValue) => {
  if (newValue && !userScrolled.value) {
    scrollToBottom()
  }
})

// 监听showAllLogs变化
watch(showAllLogs, () => {
  nextTick(() => {
    if (autoScroll.value && !userScrolled.value) {
      scrollToBottom()
    }
  })
})

// 监听taskId变化
watch(
  () => props.taskId,
  async (newTaskId, oldTaskId) => {
    console.log('taskId变化:', oldTaskId, '->', newTaskId)
    // 只有在开始新任务时才清空日志（从null变为有值，或者taskId发生变化）
    if (newTaskId && newTaskId !== oldTaskId) {
      console.log('初始化日志连接:', newTaskId)
      if (!oldTaskId || oldTaskId !== newTaskId) {
        logs.value = []
        expandedLogs.value = {}
      }
      isCompleted.value = false
      connectionStatus.value = null
      userScrolled.value = false
      showAllLogs.value = false
      
      // 确保有任务ID时建立连接（异步，不阻塞UI）
      await connectToLogStream(newTaskId)
    } else if (!newTaskId) {
      console.log('无任务ID，不建立连接')
      connectionStatus.value = { type: 'info', text: '等待任务开始...' }
    }
  },
  { immediate: true }
)

// 清理资源的通用方法
const cleanupResources = () => {
  console.log('清理LogViewer资源...')
  
  // 断开日志流连接
  if (logStream) {
    logStream.disconnect()
    logStream = null
  }
  
  // 清理定时器
  if (scrollDebounceTimer) {
    clearTimeout(scrollDebounceTimer)
    scrollDebounceTimer = null
  }
  
  // 关闭可能存在的消息框
  try {
    ElMessageBox.close()
  } catch (error) {
    // 忽略关闭消息框时的错误
  }
  
  console.log('LogViewer资源清理完成')
}

// 路由切换前清理资源（防止阻塞路由）
onBeforeUnmount(() => {
  cleanupResources()
})

// 组件卸载时断开连接
onUnmounted(() => {
  cleanupResources()
})
</script>

<style scoped>
.log-card {
  height: 100vh;
  display: flex;
  flex-direction: column;
  min-width: 0;
}
:deep(.el-card__body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 0;
  min-width: 0;
}
.log-container {
  flex: 1;
  background-color: #1e1e1e;
  color: #f0f0f0;
  font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
  font-size: 13px;
  padding: 12px;
  border-radius: 4px;
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
  white-space: pre-wrap;
  word-break: break-all;
}
.log-content {
  width: 100%;
}
.log-entry-card {
  margin-bottom: 12px;
  border-radius: 8px;
  transition: all 0.3s ease;
}

.log-entry-card:hover {
  transform: translateY(-2px);
}

.log-entry {
  width: 100%;
}

.log-header {
  display: flex;
  align-items: center;
  margin-bottom: 8px;
  gap: 8px;
}

.log-body {
  padding: 5px 0;
}



.log-time-badge {
  flex-shrink: 0;
}

.log-module-badge {
  flex-shrink: 0;
}

.log-icon-badge {
  margin-left: auto;
  font-size: 16px;
}

/* 日志级别样式 */
.log-error {
  border-left: 4px solid #f56c6c;
}

.log-warning {
  border-left: 4px solid #e6a23c;
}

.log-info {
  border-left: 4px solid #409eff;
}

.log-debug {
  border-left: 4px solid #909399;
}

.log-success {
  border-left: 4px solid #67c23a;
}

/* 自定义模块标签样式 */
:deep(.el-tag--crawler) {
  --el-tag-bg-color: #722ed1;
  --el-tag-border-color: #722ed1;
  --el-tag-text-color: #ffffff;
  background: linear-gradient(135deg, #722ed1, #9254de);
  border: none;
  font-weight: 500;
  color: #ffffff !important;
}

:deep(.el-tag--crawler:hover) {
  --el-tag-bg-color: #531dab;
  --el-tag-border-color: #531dab;
  transform: scale(1.05);
  transition: all 0.3s ease;
  color: #ffffff !important;
}

/* 增强现有标签样式 */
:deep(.el-tag--primary) {
  background: linear-gradient(135deg, #409eff, #79bbff);
  border: none;
  font-weight: 500;
  color: #ffffff !important;
}

:deep(.el-tag--success) {
  background: linear-gradient(135deg, #67c23a, #95d475);
  border: none;
  font-weight: 500;
  color: #ffffff !important;
}

:deep(.el-tag--warning) {
  background: linear-gradient(135deg, #e6a23c, #ebb563);
  border: none;
  font-weight: 500;
  color: #ffffff !important;
}

:deep(.el-tag--danger) {
  background: linear-gradient(135deg, #f56c6c, #f89898);
  border: none;
  font-weight: 500;
  color: #ffffff !important;
}

:deep(.el-tag--info) {
  background: linear-gradient(135deg, #909399, #b1b3b8);
  border: none;
  font-weight: 500;
  color: #ffffff !important;
}

/* 模块标签的hover效果 */
:deep(.log-module-badge .el-tag:hover) {
  transform: scale(1.05);
  transition: all 0.3s ease;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
}

/* 层级字体样式 - 主要编排器 */
:deep(.module-tag-orchestrator) {
  font-size: 14px !important;
  font-weight: 700 !important;
  font-family: 'Inter', 'Segoe UI', sans-serif !important;
  letter-spacing: 0.5px;
  text-transform: uppercase;
  padding: 8px 12px !important;
  color: #ffffff !important;
}

/* 层级字体样式 - PDF处理器模块 */
:deep(.module-tag-processor) {
  font-size: 13px !important;
  font-weight: 600 !important;
  font-family: 'Monaco', 'Consolas', monospace !important;
  color: #ffffff !important;
}

/* 层级字体样式 - 对话模块 */
:deep(.module-tag-chat) {
  font-size: 13px !important;
  font-weight: 600 !important;
  font-family: 'SF Mono', 'Monaco', monospace !important;
  border-radius: 12px !important;
  color: #ffffff !important;
}

/* 层级字体样式 - 转换器模块 */
:deep(.module-tag-converter) {
  font-size: 12px !important;
  font-weight: 500 !important;
  font-family: 'Roboto Mono', monospace !important;
  color: #ffffff !important;
}

/* 层级字体样式 - 验证器模块 */
:deep(.module-tag-validator) {
  font-size: 12px !important;
  font-weight: 500 !important;
  font-family: 'JetBrains Mono', monospace !important;
  color: #ffffff !important;
}

/* 层级字体样式 - 模型模块 */
:deep(.module-tag-model) {
  font-size: 11px !important;
  font-weight: 400 !important;
  font-family: 'Fira Code', 'Courier New', monospace !important;
  text-transform: lowercase;
  opacity: 0.9;
  color: #ffffff !important;
}

/* 日志消息容器 */
.log-message-container {
  position: relative;
  width: 100%;
}

/* 日志消息样式 */
.log-message {
  margin: 0;
  line-height: 1.6;
  word-break: break-all;
  white-space: pre-wrap;
  transition: all 0.3s ease;
}

/* 折叠状态的日志消息 */
.log-message-collapsed {
  max-height: 120px;
  overflow: hidden;
  position: relative;
}

.log-message-collapsed::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 30px;
  background: linear-gradient(transparent, rgba(30, 30, 30, 0.95));
  pointer-events: none;
}

/* 展开控制按钮 */
.log-expand-controls {
  margin-top: 8px;
  display: flex;
  justify-content: center;
}

.log-expand-btn {
  font-size: 12px;
  padding: 4px 8px;
  height: auto;
  border-radius: 12px;
  transition: all 0.2s ease;
}

.log-expand-btn:hover {
  transform: scale(1.05);
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.3);
}
.log-empty {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.log-truncated {
  margin-top: 12px;
}
.truncated-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.connection-status {
  margin-top: 8px;
  text-align: center;
}

/* 日志动画效果 */
.log-fade-enter-active,
.log-fade-leave-active {
  transition: all 0.5s ease;
}

.log-fade-enter-from {
  opacity: 0;
  transform: translateY(20px);
}

.log-fade-leave-to {
  opacity: 0;
}
</style>
