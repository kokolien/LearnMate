<template>
  <div class="routing-card">
    <div class="routing-header">
      <el-icon class="routing-icon"><Connection /></el-icon>
      <span class="routing-title">意图识别</span>
      <el-tag :type="confidenceTagType" size="small" class="confidence-tag">
        {{ Math.round(confidence * 100) }}% 置信度
      </el-tag>
    </div>
    <div class="routing-body">
      <div class="routing-agent">
        <span class="label">识别意图</span>
        <el-tag :type="agentTagType" size="small">
          {{ agentIcon }} {{ agentDisplay }}
        </el-tag>
      </div>
      <div class="routing-reason">
        <span class="label">判断依据</span>
        <span class="reason-text">{{ reason }}</span>
      </div>
      <div class="routing-mode">
        <span class="label">执行模式</span>
        <span class="mode-text">{{ modeDisplay }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Connection } from '@element-plus/icons-vue'

const props = defineProps<{
  agentType: string
  agentDisplay: string
  confidence: number
  reason: string
  executionMode: string
}>()

const agentIcon: Record<string, string> = {
  qa: '🤖', exam: '📝', resume: '📄', interview: '🎤',
}

const agentTagType = computed(() => {
  const map: Record<string, string> = {
    qa: 'success', exam: 'warning', resume: 'info', interview: 'danger',
  }
  return map[props.agentType] ?? 'info'
})

const confidenceTagType = computed(() => {
  if (props.confidence >= 0.85) return 'success'
  if (props.confidence >= 0.65) return 'warning'
  return 'danger'
})

const modeDisplay = computed(() => {
  const map: Record<string, string> = {
    single:   '单 Agent 直达',
    pipeline: '多 Agent 协同',
    clarify:  '需要澄清',
  }
  return map[props.executionMode] ?? props.executionMode
})
</script>

<style scoped>
.routing-card {
  background: var(--brand-50);
  border: 1px solid var(--brand-100);
  border-radius: var(--r-md);
  padding: 11px 14px;
  margin-bottom: 12px;
  font-size: 12.5px;
  max-width: 78%;
  animation: fade-in 0.28s var(--ease) both;
}
.routing-header {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-bottom: 9px;
  font-weight: 600;
  color: var(--brand-700);
  font-size: 12.5px;
}
.routing-icon { font-size: 14px; }
.routing-title { flex: 1; letter-spacing: 0.01em; }
.confidence-tag { font-size: 11px; }
.routing-body {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.routing-agent,
.routing-reason,
.routing-mode {
  display: flex;
  align-items: flex-start;
  gap: 8px;
}
.label {
  color: var(--text-3);
  min-width: 56px;
  flex-shrink: 0;
}
.reason-text,
.mode-text {
  color: var(--text-2);
  line-height: 1.6;
}
</style>
