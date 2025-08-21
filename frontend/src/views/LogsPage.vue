<template>
  <div class="logs-page">
    <!-- 页面标题 -->
    <div class="page-header">
      <h2><el-icon><Document /></el-icon> 系统日志</h2>
      <p>查看所有系统运行日志</p>
    </div>

    <!-- 日志控制工具栏 -->
    <el-card class="control-card" shadow="hover">
      <div class="control-toolbar">
        <div class="control-left">
          <el-select v-model="selectedLevel" placeholder="选择日志级别" clearable size="small" style="width: 120px">
            <el-option label="全部" value="" />
            <el-option label="调试" value="DEBUG" />
            <el-option label="信息" value="INFO" />
            <el-option label="警告" value="WARNING" />
            <el-option label="错误" value="ERROR" />
            <el-option label="成功" value="SUCCESS" />
          </el-select>
          
          <el-input
            v-model="searchKeyword"
            placeholder="搜索日志内容..."
            size="small"
            style="width: 250px; margin-left: 10px"
            clearable
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </div>
        
        <div class="control-right">
          <el-tag type="info" size="small">{{ filteredLogs.length }} 条日志</el-tag>
          <el-switch
            v-model="autoScroll"
            active-text="自动滚动"
            size="small"
            style="margin: 0 10px;"
          />
          <el-button size="small" @click="refreshLogs" :icon="Refresh" :loading="loading">刷新</el-button>
          <el-button size="small" @click="clearAllLogs" :icon="Delete" type="danger">清空</el-button>
        </div>
      </div>
    </el-card>

    <!-- 日志内容区域 -->
    <el-card class="logs-card" shadow="hover">
      <div class="logs-container" ref="logsContainer">
        <div v-if="filteredLogs.length === 0" class="empty-logs">
          <el-empty description="暂无日志信息" :image-size="80" />
        </div>
        
        <div v-else class="logs-list">
          <div 
            v-for="(log, index) in filteredLogs" 
            :key="index"
            :class="['log-item', `log-${log.level.toLowerCase()}`]"
          >
            <div class="log-time">{{ formatTime(log.timestamp) }}</div>
            <div :class="['log-level', `level-${log.level.toLowerCase()}`]">
              {{ log.level }}
            </div>
            <div class="log-module">{{ log.module || 'System' }}</div>
            <div class="log-content">{{ log.message }}</div>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Document, Search, Refresh, Delete } from '@element-plus/icons-vue'
import { logsApi } from '../services/api'

// 响应式数据
const logs = ref([])
const selectedLevel = ref('')
const searchKeyword = ref('')
const autoScroll = ref(true)
const loading = ref(false)
const logsContainer = ref(null)
const sinceId = ref(null) // 用于增量加载

// 计算过滤后的日志
const filteredLogs = computed(() => {
  let filtered = logs.value

  // 按级别过滤
  if (selectedLevel.value) {
    filtered = filtered.filter(log => log.level === selectedLevel.value)
  }

  // 按关键词搜索
  if (searchKeyword.value) {
    const keyword = searchKeyword.value.toLowerCase()
    filtered = filtered.filter(log => 
      log.message.toLowerCase().includes(keyword) ||
      log.module.toLowerCase().includes(keyword)
    )
  }

  // 按时间倒序排列（最新的在上面）
  return filtered.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))
})

// 加载日志数据
const loadLogs = async (incremental = false) => {
  loading.value = true
  try {
    const params = {
      limit: 100,
      level: selectedLevel.value || undefined
    }
    
    if (incremental && sinceId.value) {
      params.sinceId = sinceId.value
    }
    
    const response = await logsApi.getLogs(params)
    
    if (incremental) {
      // 增量加载：将新日志添加到现有列表
      logs.value.unshift(...response.logs)
    } else {
      // 全量加载：替换整个列表
      logs.value = response.logs
    }
    
    // 更新sinceId用于下次增量加载
    if (response.sinceId) {
      sinceId.value = response.sinceId
    }
    
    console.log('🔧 LogsPage 加载日志:', response.logs.length, '条')
    
  } catch (error) {
    console.error('加载日志失败:', error)
    ElMessage.error('加载日志失败: ' + error.message)
  } finally {
    loading.value = false
  }
}

// 刷新日志
const refreshLogs = async () => {
  await loadLogs()
  ElMessage.success('日志已刷新')
}

// 清空所有日志
const clearAllLogs = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要清空所有日志吗？此操作不可恢复。',
      '确认清空',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    
    await logsApi.clear()
    logs.value = []
    sinceId.value = null
    ElMessage.success('日志已清空')
  } catch (error) {
    if (error !== 'cancel') {
      console.error('清空日志失败:', error)
      ElMessage.error('清空日志失败: ' + error.message)
    }
  }
}

// 滚动到底部
const scrollToBottom = async () => {
  await nextTick()
  if (logsContainer.value) {
    logsContainer.value.scrollTop = logsContainer.value.scrollHeight
  }
}

// 格式化时间
const formatTime = (timestamp) => {
  return new Date(timestamp).toLocaleString('zh-CN')
}

// 监听自动滚动设置
watch(() => filteredLogs.value.length, () => {
  if (autoScroll.value) {
    scrollToBottom()
  }
})

// 定期刷新日志（可选）
let refreshInterval = null

onMounted(() => {
  loadLogs()
  
  // 每30秒自动增量刷新一次日志
  refreshInterval = setInterval(() => {
    if (document.visibilityState === 'visible') {
      loadLogs(true) // 增量加载
    }
  }, 30000)
})

onBeforeUnmount(() => {
  if (refreshInterval) {
    clearInterval(refreshInterval)
  }
})
</script>

<style scoped>
.logs-page {
  padding: 24px;
  background-color: #f5f7fa;
  height: 100vh;
  display: flex;
  flex-direction: column;
}

.page-header {
  margin-bottom: 20px;
}

.page-header h2 {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 8px 0;
  color: #303133;
}

.page-header p {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.control-card {
  margin-bottom: 20px;
  flex-shrink: 0;
}

.control-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.control-left {
  display: flex;
  align-items: center;
}

.control-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.logs-card {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.logs-container {
  flex: 1;
  overflow-y: auto;
  max-height: calc(100vh - 250px);
}

.empty-logs {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 300px;
}

.logs-list {
  padding: 10px 0;
}

.log-item {
  display: grid;
  grid-template-columns: 180px 80px 120px 1fr;
  gap: 15px;
  padding: 12px 15px;
  border-bottom: 1px solid #ebeef5;
  align-items: center;
  font-size: 13px;
  transition: background-color 0.2s;
}

.log-item:hover {
  background-color: #f5f7fa;
}

.log-time {
  color: #909399;
  font-family: 'Courier New', monospace;
}

.log-level {
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 4px;
  text-align: center;
  font-size: 12px;
}

.level-info {
  background-color: #e1f3ff;
  color: #409eff;
}

.level-success {
  background-color: #e1f5e1;
  color: #67c23a;
}

.level-warning {
  background-color: #fdf6ec;
  color: #e6a23c;
}

.level-error {
  background-color: #fef0f0;
  color: #f56c6c;
}

.level-debug {
  background-color: #f4f4f5;
  color: #909399;
}

.log-module {
  color: #606266;
  font-weight: 500;
}

.log-content {
  color: #303133;
  word-break: break-word;
  line-height: 1.4;
}

/* 滚动条样式 */
.logs-container::-webkit-scrollbar {
  width: 8px;
}

.logs-container::-webkit-scrollbar-track {
  background: #f1f1f1;
  border-radius: 4px;
}

.logs-container::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 4px;
}

.logs-container::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}
</style>