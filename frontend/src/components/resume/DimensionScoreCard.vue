<template>
  <div class="dimension-card">
    <div class="dim-header">
      <span class="dim-name">{{ dimension }}</span>
      <div class="dim-score">
        <span class="score-val" :style="{ color: progressColor }">{{ score }}</span>
        <span class="score-max">/100</span>
      </div>
    </div>

    <el-progress
      :percentage="barPercent"
      :color="progressColor"
      :stroke-width="7"
      :show-text="false"
      class="dim-bar"
    />

    <div class="dim-weight">权重 {{ (weight * 100).toFixed(0) }}%</div>

    <div v-if="issues.length" class="issue-list">
      <div v-for="(issue, i) in issues" :key="i" class="issue-item">
        <el-icon class="issue-item__icon"><Warning /></el-icon>
        <span>{{ issue }}</span>
      </div>
    </div>

    <div v-if="suggestions.length" class="suggestion-list">
      <div v-for="(s, i) in suggestions" :key="i" class="suggestion-item">
        <el-icon class="suggestion-item__icon"><CircleCheck /></el-icon>
        <span>{{ s }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Warning, CircleCheck } from '@element-plus/icons-vue'

const props = defineProps<{
  dimension: string
  score: number
  weight: number
  issues: string[]
  suggestions: string[]
}>()

// 进度条只接受 0-100，评分异常时也不会撑破布局
const barPercent = computed(() => Math.max(0, Math.min(100, Number(props.score) || 0)))

const progressColor = computed(() => {
  if (props.score >= 80) return '#16a34a'
  if (props.score >= 60) return '#4f46e5'
  return '#dc2626'
})
</script>

<style scoped>
.dimension-card {
  height: 100%;
  display: flex;
  flex-direction: column;
  padding: 16px 18px;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--r-lg);
  box-shadow: var(--shadow-xs);
  transition: box-shadow 0.22s var(--ease), border-color 0.22s var(--ease);
}
.dimension-card:hover {
  box-shadow: var(--shadow-sm);
  border-color: var(--border-strong);
}

.dim-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}
.dim-name {
  font-weight: 600;
  font-size: 13.5px;
  color: var(--text-1);
}
.dim-score { display: flex; align-items: baseline; gap: 2px; }
.score-val {
  font-size: 21px;
  font-weight: 700;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
}
.score-max { font-size: 12px; color: var(--text-3); }

.dim-bar { margin: 10px 0 8px; }
.dim-bar :deep(.el-progress-bar__outer) { background: var(--bg-hover); }

.dim-weight {
  font-size: 11.5px;
  color: var(--text-3);
  margin-bottom: 10px;
}

.issue-list, .suggestion-list {
  margin-top: 6px;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.issue-item, .suggestion-item {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  font-size: 12.5px;
  line-height: 1.6;
  color: var(--text-2);
}
.issue-item__icon { color: var(--danger); font-size: 13px; margin-top: 2px; flex-shrink: 0; }
.suggestion-item__icon { color: var(--ok); font-size: 13px; margin-top: 2px; flex-shrink: 0; }
</style>
