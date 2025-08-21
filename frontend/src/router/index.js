import { createRouter, createWebHistory } from 'vue-router'
import ChatPage from '../views/ChatPage.vue'
import PDFReaderPage from '../views/PDFReaderPage.vue'
import PDFChatPage from '../views/PDFChatPage.vue'
import LogMonitorPage from '../views/LogMonitorPage.vue'
import LogsPage from '../views/LogsPage.vue'
import ProviderModelPage from '../views/ProviderModelPage.vue'
import ParameterConfigPage from '../views/ParameterConfigPage.vue'

const routes = [
  {
    path: '/',
    redirect: '/chat'
  },
  {
    path: '/chat',
    name: 'Chat',
    component: ChatPage,
    meta: {
      title: 'PDF对话',
      icon: 'ChatRound'
    }
  },
  {
    path: '/pdf-reader',
    name: 'PDFReader',
    component: PDFReaderPage,
    meta: {
      title: 'PDF阅读器(旧)',
      icon: 'Reading'
    }
  },
  {
    path: '/pdf-chat',
    name: 'PDFChat',
    component: PDFChatPage,
    meta: {
      title: 'PDF对话(旧)',
      icon: 'ChatDotRound'
    }
  },
  {
    path: '/providers-models',
    name: 'ProvidersModels',
    component: ProviderModelPage,
    meta: {
      title: '提供商与模型',
      icon: 'Connection'
    }
  },
  {
    path: '/configuration/parameters',
    name: 'ParameterConfig',
    component: ParameterConfigPage,
    meta: {
      title: '参数配置',
      icon: 'Setting'
    }
  },
  {
    path: '/logs',
    name: 'Logs',
    component: LogsPage,
    meta: {
      title: '系统日志',
      icon: 'Document'
    }
  },
  {
    path: '/log-monitor',
    name: 'LogMonitor',
    component: LogMonitorPage,
    meta: {
      title: '日志监控(旧)',
      icon: 'Monitor'
    }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  linkActiveClass: 'is-active',
  linkExactActiveClass: 'is-active'
})

export default router