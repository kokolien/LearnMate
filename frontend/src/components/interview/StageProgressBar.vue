<template>
  <div class="stage-bar">
    <div
      v-for="(stage, i) in stages"
      :key="stage.key"
      class="stage-item"
      :class="{
        done: stageOrder.indexOf(stage.key) < currentIndex,
        active: stage.key === current,
        pending: stageOrder.indexOf(stage.key) > currentIndex,
      }"
    >
      <div class="stage-dot">
        <el-icon v-if="stageOrder.indexOf(stage.key) < currentIndex"><Check /></el-icon>
        <span v-else>{{ i + 1 }}</span>
      </div>
      <div class="stage-label">{{ stage.label }}</div>
      <div v-if="i < stages.length - 1" class="stage-line" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Check } from '@element-plus/icons-vue'

const stages = [
  { key: 'warmup', label: '热身' },
  { key: 'tech_base', label: '技术基础' },
  { key: 'project', label: '项目深挖' },
  { key: 'closing', label: '总结' },
  { key: 'finished', label: '完成' },
]

const stageOrder = stages.map(s => s.key)

const props = defineProps<{ current: string }>()

const currentIndex = computed(() => stageOrder.indexOf(props.current))
</script>

<style scoped>
.stage-bar {
  display: flex;
  align-items: center;
  padding: 14px 4px 10px;
  position: relative;
}
.stage-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  position: relative;
  flex: 1;
}
.stage-dot {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 12.5px;
  font-weight: 600;
  border: 1.5px solid var(--border-strong);
  background: var(--bg-surface);
  color: var(--text-3);
  z-index: 1;
  transition: all 0.25s var(--ease);
}
.stage-item.done .stage-dot {
  background: var(--ok);
  border-color: var(--ok);
  color: #fff;
}
.stage-item.active .stage-dot {
  background: var(--grad-brand);
  border-color: transparent;
  color: #fff;
  box-shadow: 0 0 0 4px var(--brand-50);
}
.stage-label {
  font-size: 11.5px;
  margin-top: 6px;
  color: var(--text-3);
  transition: color 0.2s var(--ease);
}
.stage-item.active .stage-label { color: var(--brand-700); font-weight: 600; }
.stage-item.done .stage-label { color: var(--ok); }
.stage-line {
  position: absolute;
  top: 14px;
  left: 50%;
  width: 100%;
  height: 2px;
  background: var(--border);
  z-index: 0;
}
.stage-item.done .stage-line { background: var(--ok); }
</style>
