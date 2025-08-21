import { defineStore } from 'pinia'
import { ref, reactive, toRaw } from 'vue'
import { sessionsApi, pdfChatApi } from '../services/api'

export const useChatStore = defineStore('chat', () => {
  // 当前对话会话
  const currentSession = ref(null)
  
  // 所有对话会话
  const sessions = ref([])
  
  // 当前上传的文档
  const currentDocument = ref(null)
  
  // 处理策略
  const processingStrategy = ref(null)
  
  // 对话消息
  const chatMessages = ref([])
  
  // 对话状态
  const chatState = reactive({
    isLoading: false,
    lastActivity: null,
    error: null // 添加错误状态
  })

  // 创建新的对话会话
  const createSession = async (document, strategy = null) => {
    chatState.isLoading = true
    chatState.error = null
    try {
      // 调用后端API创建会话
      const newSession = await sessionsApi.createSession({
        title: document.originalTitle || document.filename || '新对话',
        document: {
          fileId: document.fileId,
          processedDocId: document.processedDocId, // 如果有的话
          originalFilename: document.filename
        },
        processingStrategy: strategy
      })

      // 使用后端返回的数据更新前端状态
      sessions.value.unshift(newSession)
      currentSession.value = newSession
      currentDocument.value = document
      processingStrategy.value = strategy
      chatMessages.value = []
      
      saveSessions()
      
      console.log('🔧 chatStore 创建会话成功:', newSession.id, newSession.title)
      
      return newSession
    } catch (error) {
      console.error('创建后端会话失败:', error)
      chatState.error = '无法创建新会话，请检查后端服务是否可用。'
      return null
    } finally {
      chatState.isLoading = false
    }
  }

  // 切换对话会话
  const switchSession = async (sessionId) => {
    const session = sessions.value.find(s => s.id === sessionId)
    if (session) {
      currentSession.value = session
      // document信息在session中，可以直接使用
      currentDocument.value = session.document 
      
      // 从后端加载消息
      await loadMessagesForSession(sessionId)
      
      processingStrategy.value = session.processing_strategy
    }
  }

  // 为会话加载消息
  const loadMessagesForSession = async (sessionId) => {
    chatState.isLoading = true
    chatState.error = null
    try {
      const messages = await sessionsApi.getMessages(sessionId)

      // 去重：移除连续的相同内容/角色消息，以及重复的ID
      const dedupeMessages = (msgs) => {
        const result = []
        const seenKeys = new Set()
        for (const m of msgs) {
          const keyById = m.id ? `id:${m.id}` : null
          const keyByContent = `rc:${m.role}|${(m.content || '').trim()}`

          // 先按ID去重
          if (keyById && seenKeys.has(keyById)) continue

          const last = result[result.length - 1]
          // 再去除相邻的相同角色+相同内容的重复项（常见于前端/后端各入库一次）
          if (last && last.role === m.role && (last.content || '').trim() === (m.content || '').trim()) {
            // 如果时间非常接近（5秒内）或完全相同，则跳过本条
            const t1 = Date.parse(last.timestamp || '')
            const t2 = Date.parse(m.timestamp || '')
            if ((Number.isFinite(t1) && Number.isFinite(t2) && Math.abs(t2 - t1) <= 5000) || last.timestamp === m.timestamp) {
              continue
            }
          }

          if (keyById) seenKeys.add(keyById)
          // 也记录内容键用于潜在后续扩展
          seenKeys.add(`${keyByContent}|${m.timestamp || ''}`)
          result.push(m)
        }
        return result
      }

      const deduped = dedupeMessages(messages)
      chatMessages.value = deduped
      
      // 更新本地存储
      const session = sessions.value.find(s => s.id === sessionId)
      if (session) {
  session.messages = deduped
        saveSessions()
      }
      
    } catch (error) {
      console.error('加载会话消息失败:', error)
      chatState.error = '无法加载消息，请稍后再试。'
      chatMessages.value = [] // 加载失败时清空
    } finally {
      chatState.isLoading = false
    }
  }

  // 添加消息到当前会话
  const addMessage = async (message) => {
    if (!currentSession.value) return

    const messageWithId = {
      ...message,
      id: `msg_${Date.now()}`,
      timestamp: new Date().toISOString()
    }

    chatMessages.value.push(messageWithId)

    try {
      // 调用后端API添加消息
      await sessionsApi.addMessage(currentSession.value.id, message.role, message.content)
      
      // 更新会话的 updatedAt 时间戳
      currentSession.value.updatedAt = new Date().toISOString()
      
      // 更新本地存储
      const sessionInStore = sessions.value.find(s => s.id === currentSession.value.id)
      if (sessionInStore) {
        if (!sessionInStore.messages) {
          sessionInStore.messages = []
        }
        sessionInStore.messages.push(messageWithId)
        sessionInStore.updatedAt = currentSession.value.updatedAt
      }
      
      saveSessions()
      
    } catch (error) {
      console.error('同步消息到后端失败:', error)
      chatState.error = '消息同步失败'
      // 可以选择从UI上移除刚刚添加的消息，或者标记为"发送失败"
      const msgIndex = chatMessages.value.findIndex(m => m.id === messageWithId.id)
      if (msgIndex > -1) {
        chatMessages.value[msgIndex].error = true
      }
    }
  }

  // 添加流式消息（仅用于UI更新，不调用后端API）
  const addStreamMessage = (message) => {
    if (!currentSession.value) return

    const messageWithId = {
      ...message,
      id: `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      timestamp: new Date().toISOString()
    }

    chatMessages.value.push(messageWithId)
    return messageWithId
  }

  // 更新流式消息内容
  const updateStreamMessage = (messageId, content) => {
    const msgIndex = chatMessages.value.findIndex(m => m.id === messageId)
    if (msgIndex > -1) {
      chatMessages.value[msgIndex].content = content
    }
  }

  // 完成流式消息（同步到后端）
  const finalizeStreamMessage = async (messageId, finalContent) => {
    const msgIndex = chatMessages.value.findIndex(m => m.id === messageId)
    if (msgIndex > -1 && currentSession.value) {
      const message = chatMessages.value[msgIndex]
      message.content = finalContent

      try {
        // 同步到后端
        await sessionsApi.addMessage(currentSession.value.id, message.role, finalContent)
        
        // 更新会话时间戳
        currentSession.value.updatedAt = new Date().toISOString()
        
        // 更新本地存储
        const sessionInStore = sessions.value.find(s => s.id === currentSession.value.id)
        if (sessionInStore) {
          if (!sessionInStore.messages) {
            sessionInStore.messages = []
          }
          sessionInStore.messages.push({
            ...message,
            content: finalContent
          })
          sessionInStore.updatedAt = currentSession.value.updatedAt
        }
        
        saveSessions()
        
      } catch (error) {
        console.error('同步流式消息到后端失败:', error)
        message.error = true
      }
    }
  }

  // 清空当前对话
  const clearCurrentChat = async () => {
    if (currentSession.value) {
      chatState.isLoading = true
      try {
        await sessionsApi.clearMessages(currentSession.value.id)
        chatMessages.value = []
        
        const sessionInStore = sessions.value.find(s => s.id === currentSession.value.id)
        if (sessionInStore) {
          sessionInStore.messages = []
        }
        
        saveSessions()
      } catch (error) {
        console.error('清空远端消息失败:', error)
        chatState.error = '清空失败'
      } finally {
        chatState.isLoading = false
      }
    }
  }

  // 删除会话
  const deleteSession = async (sessionId) => {
    try {
      await sessionsApi.deleteSession(sessionId)
      
      const index = sessions.value.findIndex(s => s.id === sessionId)
      if (index > -1) {
        sessions.value.splice(index, 1)
        
        if (currentSession.value?.id === sessionId) {
          if (sessions.value.length > 0) {
            await switchSession(sessions.value[0].id)
          } else {
            currentSession.value = null
            currentDocument.value = null
            chatMessages.value = []
            processingStrategy.value = null
          }
        }
        
        saveSessions()
      }
    } catch (error) {
      console.error('删除会话失败:', error)
      chatState.error = '删除失败'
    }
  }

  // 更新处理策略
  const updateProcessingStrategy = (strategy) => {
    processingStrategy.value = strategy
    if (currentSession.value) {
      // 确保保存的是纯字符串而不是响应式对象
      const strategyValue = typeof strategy === 'string' ? strategy : 
                           (strategy?.value || strategy?.name || 'default')
      currentSession.value.processingStrategy = strategyValue
      saveSessions()
    }
  }

  // 保存会话到本地存储
  const saveSessions = () => {
    try {
      // 清理会话数据，移除可能的循环引用
      const cleanSessions = toRaw(sessions.value).map(session => {
        // 创建干净的会话副本
        const cleanSession = {
          id: session.id,
          title: session.title,
          createdAt: session.createdAt,
          updatedAt: session.updatedAt,
          document: session.document,
          messages: session.messages || []
        }
        
        // 处理 processingStrategy，确保只保存基本信息
        if (session.processingStrategy) {
          if (typeof session.processingStrategy === 'string') {
            cleanSession.processingStrategy = session.processingStrategy
          } else if (session.processingStrategy.value) {
            cleanSession.processingStrategy = session.processingStrategy.value
          } else if (session.processingStrategy.name) {
            cleanSession.processingStrategy = session.processingStrategy.name
          } else {
            cleanSession.processingStrategy = 'default'
          }
        }
        
        // 处理 processing_strategy（后端字段名）
        if (session.processing_strategy) {
          cleanSession.processing_strategy = session.processing_strategy
        }
        
        return cleanSession
      })
      
      const data = {
        sessions: cleanSessions,
        currentSessionId: currentSession.value?.id || null,
        lastSaved: new Date().toISOString()
      }
      
      localStorage.setItem('chat_sessions', JSON.stringify(data))
    } catch (error) {
      console.error('保存会话失败:', error)
    }
  }

  // 从本地存储加载会话
  const loadSessions = async () => {
    chatState.isLoading = true
    chatState.error = null
    try {
      // 优先从后端加载
      const serverSessions = await sessionsApi.listSessions()
      sessions.value = serverSessions
      
      // 如果有会话，默认选择最新的一个
      if (sessions.value.length > 0) {
        const latestSession = sessions.value.sort((a, b) => new Date(b.updatedAt) - new Date(a.updatedAt))[0]
        await switchSession(latestSession.id)
      } else {
        // 如果后端没有会话，则清空当前状态
        currentSession.value = null
        currentDocument.value = null
        chatMessages.value = []
      }

      saveSessions()
    } catch (error) {
      console.warn('从后端加载会话失败，尝试从本地恢复:', error)
      // 后端加载失败时，回退到本地存储
      try {
        const saved = localStorage.getItem('chat_sessions')
        if (saved) {
          const data = JSON.parse(saved)
          sessions.value = data.sessions || []
          
          if (data.currentSessionId) {
            await switchSession(data.currentSessionId)
          }
        }
      } catch (localError) {
        console.error('从本地恢复会话也失败了:', localError)
        sessions.value = []
      }
    } finally {
      chatState.isLoading = false
    }
  }

  // 获取会话数量
  const getSessionCount = () => sessions.value.length

  // 获取最近的会话
  const getRecentSessions = (limit = 5) => {
    return sessions.value
      .slice()
      .sort((a, b) => new Date(b.updatedAt) - new Date(a.updatedAt))
      .slice(0, limit)
  }

  // 发送PDF聊天消息（流式）
  const sendPdfChatMessage = async (args) => {
    chatState.isLoading = true
    chatState.error = null
    
    try {
      console.log('🔧 chatStore 发送PDF聊天消息:', args)
      
      // 为流式聊天添加更长的超时时间（5分钟）
      const argsWithTimeout = {
        ...args,
        timeout: args.timeout || 300000  // 5分钟超时，适合 Ollama 等较慢的模型
      }
      
      // 获取流式响应
      const reader = await pdfChatApi.chatStream(argsWithTimeout)
      
      // 找到最后一条助手消息进行流式更新
      const lastMessageIndex = chatMessages.value.length - 1
      if (lastMessageIndex >= 0 && chatMessages.value[lastMessageIndex].role === 'assistant') {
        
        // 流式读取响应
        while (true) {
          const { done, value } = await reader.read()
          
          if (done) {
            break
          }
          
          // 解码文本块
          const chunk = new TextDecoder().decode(value)
          
          // 累加到助手消息
          chatMessages.value[lastMessageIndex].content += chunk
        }
        
        console.log('🔧 chatStore PDF聊天流式响应完成')
      }
      
    } catch (error) {
      console.error('PDF聊天流式请求失败:', error)
      chatState.error = `对话失败: ${error.message}`
      throw error
    } finally {
      chatState.isLoading = false
    }
  }

  return {
    // 状态
    currentSession,
    sessions,
    currentDocument,
    processingStrategy,
    chatMessages,
    chatState,
    
    // 方法
    createSession,
    switchSession,
    addMessage,
    addStreamMessage,
    updateStreamMessage,
    finalizeStreamMessage,
    clearCurrentChat,
    deleteSession,
    updateProcessingStrategy,
    saveSessions,
    loadSessions,
    getSessionCount,
    getRecentSessions,
    sendPdfChatMessage
  }
}, {
  persist: {
    key: 'chat-store',
    storage: localStorage,
    paths: ['sessions', 'currentSession', 'processingStrategy']
  }
})