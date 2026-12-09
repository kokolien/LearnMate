<template>
  <div class="pipeline-card">
    <!-- 标题栏 -->
    <div class="pipeline-header">
      <el-icon class="pipeline-icon"><Share /></el-icon>
      <span class="pipeline-title">{{ title }}</span>
      <el-tag type="primary" size="small" class="pipeline-tag">分步引导</el-tag>
    </div>

    <!-- 简介 -->
    <p class="pipeline-intro">{{ intro }}</p>

    <!-- 步骤列表 -->
    <div class="pipeline-steps">
      <div
        v-for="(step, index) in steps"
        :key="step.step"
        class="step-wrapper"
      >
        <!-- 步骤卡片 -->
        <div class="step-card">
          <div class="step-left">
            <div class="step-badge" :class="`step-badge--${step.agent_type}`">
              {{ agentIcon[step.agent_type] ?? '🤖' }}
            </div>
            <div class="step-info">
              <div class="step-label">
                <span class="step-num">Step {{ step.step }}</span>
                <span class="step-name">{{ step.label }}</span>
              </div>
              <div class="step-desc">{{ step.desc }}</div>
              <div class="step-tip">
                <el-icon><InfoFilled /></el-icon>
                {{ step.tip }}
              </div>
            </div>
          </div>
          <el-button
            type="primary"
            :plain="step.step > 1"
            size="small"
            class="step-btn"
            @click="router.push(step.action_url)"
          >
            {{ step.action_label }} →
          </el-button>
        </div>

        <!-- 步骤间箭头（最后一步不显示） -->
        <div v-if="index < steps.length - 1" class="step-arrow">
          <el-icon><ArrowDown /></el-icon>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import { Share, InfoFilled, ArrowDown } from '@element-plus/icons-vue'

defineProps<{
  title: string
  intro: string
  steps: Array<{
    step: number
    agent_type: string
    label: string
    desc: string
    action_label: string
    action_url: string
    tip: string
  }>
}>()

const router = useRouter()

const agentIcon: Record<string, string> = {
  resume:    '📄',
  interview: '🎤',
  exam:      '📝',
  qa:        '🤖',
}
</script>

<style scoped>
.pipeline-card {
  background: linear-gradient(135deg, var(--brand-50) 0%, #f5f3ff 100%);
  border: 1px solid var(--brand-100);
  border-radius: var(--r-md);
  padding: 14px 16px;
  margin-bottom: 12px;
  font-size: 13px;
  max-width: 78%;
  animation: fade-in 0.28s var(--ease) both;
}

.pipeline-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
  font-weight: 600;
  color: var(--brand-700);
}

.pipeline-icon {
  font-size: 15px;
}

.pipeline-title {
  flex: 1;
  font-size: 14px;
}

.pipeline-tag {
  font-size: 11px;
}

.pipeline-intro {
  margin: 0 0 12px;
  color: var(--text-2);
  line-height: 1.6;
  font-size: 12.5px;
}

.pipeline-steps {
  display: flex;
  flex-direction: column;
}

.step-wrapper {
  display: flex;
  flex-direction: column;
  align-items: stretch;
}

.step-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  padding: 11px 12px;
  gap: 12px;
}

.step-left {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  flex: 1;
}

.step-badge {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
  background: var(--bg-subtle);
}

.step-badge--resume    { background: rgba(22, 163, 74, 0.10); }
.step-badge--interview { background: rgba(217, 119, 6, 0.10); }
.step-badge--exam      { background: rgba(14, 165, 233, 0.12); }
.step-badge--qa        { background: rgba(79, 70, 229, 0.10); }

.step-info {
  display: flex;
  flex-direction: column;
  gap: 3px;
  flex: 1;
}

.step-label {
  display: flex;
  align-items: center;
  gap: 6px;
}

.step-num {
  font-size: 11px;
  color: var(--text-3);
  background: var(--bg-hover);
  padding: 1px 5px;
  border-radius: 3px;
}

.step-name {
  font-weight: 600;
  color: var(--text-1);
  font-size: 13px;
}

.step-desc {
  color: var(--text-2);
  font-size: 12px;
  line-height: 1.5;
}

.step-tip {
  display: flex;
  align-items: center;
  gap: 4px;
  color: var(--brand-600);
  font-size: 11.5px;
}

.step-btn {
  flex-shrink: 0;
}

.step-arrow {
  display: flex;
  justify-content: center;
  padding: 4px 0;
  color: var(--brand-300);
  font-size: 16px;
}
</style>
