<template>
  <el-dialog v-model="visible" title="转发消息" width="520px" :close-on-click-modal="false">
    <div>
      <el-form label-width="100px">
        <el-form-item label="目标会话">
          <el-select 
            v-model="targetSessionId" 
            placeholder="选择已有会话" 
            filterable 
            clearable 
            style="width: 100%"
            :disabled="createNew"
          >
            <el-option v-for="s in sessions" :key="s.id" :label="s.title" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-checkbox v-model="createNew">创建新会话</el-checkbox>
        </el-form-item>
        <el-form-item v-if="createNew" label="新会话标题">
          <el-input v-model="newSessionTitle" placeholder="输入新会话标题" />
        </el-form-item>
        <el-form-item label="超长自动摘要">
          <el-switch v-model="forceSummarize" />
        </el-form-item>
      </el-form>
      <el-alert type="info" show-icon :closable="false" style="margin-top: 8px" :title="`已选择 ${messageIds.length} 条消息`" />
    </div>
    <template #footer>
      <span class="dialog-footer">
        <el-button @click="onCancel">取消</el-button>
        <el-button type="primary" :disabled="!createNew && !targetSessionId" :loading="submitting" @click="onConfirm">确认</el-button>
      </span>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, watch, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { useChatStore } from '../stores/chat.js'
import { sessionsApi } from '../services/api'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  messageIds: { type: Array, default: () => [] }
})
const emit = defineEmits(['update:modelValue', 'success'])

const chatStore = useChatStore()
const visible = ref(false)
const targetSessionId = ref('')
const createNew = ref(false)
const newSessionTitle = ref('')
const forceSummarize = ref(false)
const submitting = ref(false)

const sessions = computed(() => chatStore.sessions)

watch(
  () => props.modelValue,
  v => (visible.value = v)
)
watch(visible, v => emit('update:modelValue', v))

// 监听createNew状态变化，清空targetSessionId
watch(createNew, (newVal) => {
  if (newVal) {
    targetSessionId.value = ''
  }
})

const onCancel = () => {
  visible.value = false
}

const onConfirm = async () => {
  try {
    submitting.value = true
    const sourceSessionId = chatStore.currentSession?.id
    if (!sourceSessionId) {
      ElMessage.error('当前没有选中的会话，无法转发')
      return
    }
    if (!props.messageIds || props.messageIds.length === 0) {
      ElMessage.error('请先选择要转发的消息')
      return
    }
    // 过滤掉临时ID（未持久化的消息无法在后端查询）
    const validIds = (props.messageIds || []).filter(id => typeof id === 'string' ? !id.startsWith('temp_') : true)
    if (validIds.length === 0) {
      ElMessage.warning('选中的消息尚未保存，无法转发。请稍后再试。')
      return
    }

    const args = {
      sourceSessionId,
      messageIds: validIds,
      targetSessionId: createNew.value ? undefined : targetSessionId.value || undefined,
      newSessionTitle: createNew.value ? newSessionTitle.value || undefined : undefined,
      forceSummarize: forceSummarize.value
    }
    const resp = await sessionsApi.forwardMessages(args)
    emit('success', resp)
    visible.value = false
  } catch (e) {
    ElMessage.error(`转发失败：${e?.message || '未知错误'}`)
  } finally {
    submitting.value = false
  }
}
</script>
