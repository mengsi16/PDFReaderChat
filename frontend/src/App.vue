<template>
  <div id="app">
    <el-container class="main-container">
      <!-- 侧边导航栏 -->
      <el-aside class="sidebar" :class="{ 'sidebar-collapsed': sidebarCollapsed }">
        <div class="sidebar-header">
          <div class="logo" v-if="!sidebarCollapsed">
            <el-icon size="32"><Share /></el-icon>
            <div class="logo-text">
              <h3>PDFReader</h3>
              <span>智能PDF阅读器</span>
            </div>
          </div>
          <el-icon v-else size="32" class="logo-icon"><Share /></el-icon>
        </div>
        
        <el-menu
          :default-active="currentRoutePath"
          mode="vertical"
          :collapse="sidebarCollapsed"
          :unique-opened="true"
          class="sidebar-menu"
          router
        >
          <el-menu-item 
            v-for="route in navigationRoutes" 
            :key="route.path"
            :index="route.path"
          >
            <el-icon><component :is="route.meta.icon" /></el-icon>
            <template #title>{{ route.meta.title }}</template>
          </el-menu-item>
        </el-menu>
        
        <div class="sidebar-footer">
          <el-button 
            :icon="sidebarCollapsed ? 'Expand' : 'Fold'"
            @click="toggleSidebar"
            class="collapse-btn"
            text
          />
        </div>
      </el-aside>

      <el-container class="content-container">
        <!-- 顶部状态栏 -->
        <el-header class="top-header">
          <div class="header-content">
            <div class="breadcrumb">
              <el-breadcrumb separator="/">
                <el-breadcrumb-item>PDFReader</el-breadcrumb-item>
                <el-breadcrumb-item>{{ currentPageTitle }}</el-breadcrumb-item>
              </el-breadcrumb>
            </div>
            
            <div class="header-status">
              <!-- 系统状态 -->
              <div class="status-indicator idle">
                <el-icon><Clock /></el-icon>
                <span>系统就绪</span>
              </div>
              
              <el-tag type="success" size="small" class="connection-status">
                <el-icon><Connection /></el-icon>
                PDFReader v2.0
              </el-tag>
            </div>
          </div>
        </el-header>

        <!-- 主内容区域 -->
        <el-main class="main-content">
          <router-view v-slot="{ Component }">
            <keep-alive include="ProviderModelPage,ParameterConfigPage,PDFChatPage">
              <component :is="Component" />
            </keep-alive>
          </router-view>
        </el-main>
      </el-container>
    </el-container>

  </div>
  
  <!-- 全局加载遮罩 -->
  <div
    v-loading="globalLoading"
    element-loading-text="正在处理..."
    element-loading-background="rgba(0, 0, 0, 0.8)"
    v-show="globalLoading"
    class="global-loading-overlay"
  ></div>
</template>

<script setup>
import { ref, computed, provide, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { 
  Share, 
  Expand, 
  Fold, 
  Loading, 
  CircleCheck, 
  Clock, 
  Connection,
  Setting,
  Tools,
  Document,
  ChatRound
} from '@element-plus/icons-vue'

// 路由相关
const route = useRoute()

// 计算当前路由路径，用于 el-menu 的高亮
// el-menu 在 router 模式下会根据 index 匹配 route.path
const currentRoutePath = computed(() => route.path)
const currentPageTitle = computed(() => route.meta?.title || '配置管理')

// 导航路由配置
const navigationRoutes = [
  {
    path: '/chat',
    name: 'PDFReader',
    meta: { title: 'PDF阅读器', icon: 'ChatRound' }
  },
  {
    path: '/providers-models',
    name: 'ProvidersModels',
    meta: { title: '提供商与模型', icon: 'Connection' }
  },
  {
    path: '/configuration/parameters',
    name: 'ParameterConfig',
    meta: { title: '参数配置', icon: 'Setting' }
  },
  {
    path: '/logs',
    name: 'Logs',
    meta: { title: '日志监控', icon: 'Document' }
  }
]

// 侧边栏状态
const sidebarCollapsed = ref(false)

// 导入store
import { useProviderStore } from './stores/provider'

// 使用store
const providerStore = useProviderStore()

// 全局状态管理
const globalState = {
  starting: ref(false),
  globalLoading: ref(false),
  taskRunning: ref(false) // 简化为普通ref
}

// 解构状态用于模板访问
const { 
  globalLoading, 
  taskRunning 
} = globalState

// 提供全局状态给子组件
provide('globalState', globalState)

// 方法
const toggleSidebar = () => {
  sidebarCollapsed.value = !sidebarCollapsed.value
}

// 应用挂载时从服务器水合状态
onMounted(async () => {
  console.log('🚀 App 启动，开始水合状态...')
  try {
    const success = await providerStore.hydrateFromServer()
    if (success) {
      console.log('✅ 状态水合成功')
    } else {
      console.warn('⚠️ 状态水合部分失败，但应用可继续运行')
    }
  } catch (error) {
    console.error('❌ 状态水合失败:', error)
  }
})
</script>

<style scoped>
#app {
  height: 100vh;
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', '微软雅黑', Arial, sans-serif;
}

.main-container {
  height: 100%;
}

/* 侧边栏样式 */
.sidebar {
  width: 250px;
  background: linear-gradient(180deg, #304156 0%, #2c3e50 100%);
  color: white;
  transition: width 0.3s ease;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.1);
  z-index: 100;
  display: flex;
  flex-direction: column;
}

.sidebar-collapsed {
  width: 64px;
}

.sidebar-header {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  flex-shrink: 0;
}

.logo {
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-text h3 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: white;
}

.logo-text span {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.7);
}

.logo-icon {
  color: white;
}

.sidebar-menu {
  border: none;
  background: transparent;
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
}

.sidebar-menu .el-menu-item {
  color: rgba(255, 255, 255, 0.8);
  margin: 4px 12px;
  border-radius: 6px;
  transition: all 0.3s ease;
}

.sidebar-menu .el-menu-item:hover {
  background-color: rgba(255, 255, 255, 0.1);
  color: white;
}

.sidebar-menu .el-menu-item.is-active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  font-weight: 600;
}

.sidebar-footer {
  padding: 20px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  flex-shrink: 0;
}

.collapse-btn {
  width: 100%;
  color: rgba(255, 255, 255, 0.8);
}

.collapse-btn:hover {
  color: white;
  background-color: rgba(255, 255, 255, 0.1);
}

/* 内容区域 */
.content-container {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.top-header {
  background: white;
  border-bottom: 1px solid #e4e7ed;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
  padding: 0 24px;
  z-index: 10;
}

.header-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 100%;
}

.breadcrumb {
  font-size: 14px;
}

.header-status {
  display: flex;
  align-items: center;
  gap: 16px;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #606266;
}

.status-indicator.running {
  color: #409eff;
}

.status-indicator.completed {
  color: #67c23a;
}

.status-indicator.idle {
  color: #909399;
}

.connection-status {
  display: flex;
  align-items: center;
  gap: 4px;
}

.main-content {
  padding: 20px;
  background-color: #f5f7fa;
  flex: 1;
  overflow: auto;
}

/* 动画效果 */
.rotating {
  animation: rotate 1s linear infinite;
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
</style>

<style>
/* 全局样式覆盖 */
body {
  margin: 0;
  padding: 0;
}

.el-container {
  height: 100%;
}

/* Element Plus 菜单样式覆盖 */
.sidebar .el-menu {
  background-color: transparent !important;
}

.sidebar .el-menu-item {
  background-color: transparent !important;
}

.sidebar .el-menu-item:hover {
  background-color: rgba(255, 255, 255, 0.1) !important;
}

.sidebar .el-menu-item.is-active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
}

/* 全局加载遮罩样式 */
.global-loading-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100vw;
  height: 100vh;
  z-index: 9999;
}

/* 滚动条样式 */
::-webkit-scrollbar {
  width: 8px;
}

::-webkit-scrollbar-track {
  background: #f1f1f1;
}

::-webkit-scrollbar-thumb {
  background: #c1c1c1;
  border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
  background: #a8a8a8;
}
</style>
