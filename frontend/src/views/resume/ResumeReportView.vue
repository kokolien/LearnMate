<template>
  <div class="page">
    <header class="page-head">
      <div class="page-head__main">
        <el-page-header @back="router.push('/resume')">
          <template #content>
            <span class="page-head__title" style="font-size: 19px">简历诊断报告</span>
          </template>
        </el-page-header>
      </div>
    </header>

    <div v-if="loading">
      <div class="card" style="padding: 22px"><el-skeleton :rows="10" animated /></div>
    </div>

    <template v-else-if="review?.status === 'done' && review.dimension_scores">
      <!-- 综合评分 -->
      <section class="score-hero">
        <div class="score-hero__ring">
          <svg viewBox="0 0 120 120" class="ring">
            <circle cx="60" cy="60" r="52" class="ring__track" />
            <circle
              cx="60" cy="60" r="52"
              class="ring__value"
              :stroke="scoreColor"
              :stroke-dasharray="`${ringDash} 327`"
            />
          </svg>
          <div class="score-hero__num" :style="{ color: scoreColor }">{{ scoreText }}</div>
        </div>
        <div class="score-hero__meta">
          <h3>综合评分</h3>
          <p class="score-hero__label">六维度加权结果（满分 100）</p>
          <p v-if="review.summary?.overall_comment" class="score-hero__comment">
            {{ review.summary.overall_comment }}
          </p>
        </div>
      </section>

      <!-- 六维度 -->
      <section>
        <h3 class="section-title">维度评分</h3>
        <div class="dim-grid">
          <DimensionScoreCard
            v-for="dim in review.dimension_scores"
            :key="dim.key"
            :dimension="dim.dimension"
            :score="dim.score"
            :weight="dim.weight"
            :issues="dim.issues"
            :suggestions="dim.suggestions"
          />
        </div>
      </section>

      <!-- 问题清单 -->
      <section v-if="review.issues?.length" class="card">
        <div class="card-head">
          <h3 class="section-title">问题清单</h3>
          <span class="meta">按优先级排序</span>
        </div>
        <el-table :data="review.issues" size="small">
          <el-table-column label="优先级" width="88">
            <template #default="{ row }">
              <el-tag :type="priorityType(row.priority)" size="small">{{ priorityLabel(row.priority) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="dimension" label="维度" width="104" />
          <el-table-column prop="description" label="问题描述" min-width="180" />
          <el-table-column prop="location" label="原文位置" width="150" />
          <el-table-column prop="suggestion" label="修改建议" min-width="200" />
        </el-table>
      </section>

      <!-- 综合建议 -->
      <section v-if="review.summary" class="card summary-card">
        <h3 class="section-title">综合建议</h3>
        <div class="summary-grid">
          <div class="summary-panel summary-panel--good">
            <h4><el-icon><CircleCheck /></el-icon>亮点</h4>
            <ul><li v-for="(h, i) in review.summary.highlights" :key="i">{{ h }}</li></ul>
          </div>
          <div class="summary-panel summary-panel--todo">
            <h4><el-icon><Tools /></el-icon>核心改进项</h4>
            <ul><li v-for="(c, i) in review.summary.core_improvements" :key="i">{{ c }}</li></ul>
          </div>
        </div>
        <div v-if="review.summary.fit_assessment" class="fit-assessment">
          <b>岗位匹配度评估</b>
          <p>{{ review.summary.fit_assessment }}</p>
        </div>
      </section>
    </template>

    <section v-else-if="review?.status === 'processing'" class="state-card">
      <el-icon class="is-loading state-card__icon"><Loading /></el-icon>
      <h3>正在分析你的简历</h3>
      <p>通常需要 30–60 秒，可以先去别处看看</p>
      <p v-if="transientError" class="state-card__warn">{{ transientError }}</p>
    </section>

    <section v-else-if="review?.status === 'failed'" class="state-card">
      <span class="state-card__icon state-card__icon--fail"><el-icon><CircleClose /></el-icon></span>
      <h3>诊断未完成</h3>
      <p>{{ review?.error_msg || '请重新上传简历再试一次' }}</p>
      <el-button type="primary" @click="router.push('/resume')">重新上传</el-button>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Loading, CircleCheck, CircleClose, Tools } from '@element-plus/icons-vue'
import { resumeApi, type ReviewDetail } from '@/api/resume'
import DimensionScoreCard from '@/components/resume/DimensionScoreCard.vue'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const review = ref<ReviewDetail | null>(null)
const transientError = ref('')
let pollTimer: ReturnType<typeof setTimeout> | null = null
let mounted = false

const scoreText = computed(() => review.value?.weighted_score?.toFixed(1) ?? '—')
const scoreColor = computed(() => {
  const s = review.value?.weighted_score ?? 0
  if (s >= 80) return '#16a34a'
  if (s >= 60) return '#4f46e5'
  return '#dc2626'
})
// 环形进度：满分 100，超出部分按 100 截断，避免异常小数导致图形错乱
const ringDash = computed(() => {
  const pct = Math.max(0, Math.min(100, review.value?.weighted_score ?? 0))
  return (pct / 100) * 327
})

function priorityType(p: string) {
  if (p === 'high') return 'danger'
  if (p === 'medium') return 'warning'
  return 'info'
}
const PRIORITY_LABEL: Record<string, string> = { high: '高', medium: '中', low: '低' }
function priorityLabel(p: string) {
  return PRIORITY_LABEL[p] ?? p
}

async function fetchReview() {
  if (!mounted) return
  try {
    const { data } = await resumeApi.getReview(route.params.reviewId as string)
    if (!mounted) return  // 请求返回前已离开页面
    transientError.value = ''
    review.value = data
    if (data.status !== 'processing') stopPoll()
  } catch {
    if (mounted) transientError.value = '服务短暂不可用，正在自动重试…'
  } finally {
    if (mounted) loading.value = false
  }
}

function stopPoll() {
  if (pollTimer) { clearTimeout(pollTimer); pollTimer = null }
}

onMounted(() => {
  mounted = true
  fetchReview()
  // 使用递归 setTimeout 替代 setInterval，避免请求堆积
  const schedulePoll = () => {
    if (!mounted) return
    pollTimer = setTimeout(async () => {
      await fetchReview()
      if (mounted && (!review.value || review.value.status === 'processing')) {
        schedulePoll()
      }
    }, 5_000)
  }
  schedulePoll()
})
onUnmounted(() => {
  mounted = false
  stopPoll()
})
</script>

<style scoped>
/* ── 综合评分 ───────────────────────────────────────────────────── */
.score-hero {
  display: flex;
  align-items: center;
  gap: 28px;
  padding: 26px 28px;
  border-radius: var(--r-lg);
  background: linear-gradient(120deg, #ffffff 0%, var(--brand-50) 100%);
  border: 1px solid var(--brand-100);
  box-shadow: var(--shadow-xs);
}
.score-hero__ring {
  position: relative;
  width: 120px;
  height: 120px;
  flex-shrink: 0;
}
.ring { width: 100%; height: 100%; transform: rotate(-90deg); }
.ring__track {
  fill: none;
  stroke: var(--border);
  stroke-width: 9;
}
.ring__value {
  fill: none;
  stroke-width: 9;
  stroke-linecap: round;
  transition: stroke-dasharray 0.6s var(--ease);
}
.score-hero__num {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  font-size: 34px;
  font-weight: 700;
  letter-spacing: -0.03em;
}
.score-hero__meta { min-width: 0; }
.score-hero__meta h3 {
  margin: 0 0 4px;
  font-size: 15px;
  font-weight: 620;
}
.score-hero__label {
  margin: 0;
  font-size: 12.5px;
  color: var(--text-3);
}
.score-hero__comment {
  margin: 10px 0 0;
  font-size: 13.5px;
  line-height: 1.75;
  color: var(--text-2);
  max-width: 720px;
}

/* ── 维度网格 ───────────────────────────────────────────────────── */
.dim-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}

/* ── 表格卡 ─────────────────────────────────────────────────────── */
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 18px 2px;
}
.card-head .section-title { margin-bottom: 0; }

/* ── 综合建议 ───────────────────────────────────────────────────── */
.summary-card { padding: 18px; }
.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  margin-top: 6px;
}
.summary-panel {
  border-radius: var(--r-md);
  padding: 14px 16px;
  border: 1px solid var(--border);
}
.summary-panel--good { background: var(--ok-bg); border-color: rgba(22, 163, 74, 0.16); }
.summary-panel--todo { background: var(--brand-50); border-color: var(--brand-100); }
.summary-panel h4 {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0 0 8px;
  font-size: 13px;
  font-weight: 620;
}
.summary-panel--good h4 { color: #15803d; }
.summary-panel--todo h4 { color: var(--brand-700); }
.summary-panel ul {
  margin: 0;
  padding-left: 18px;
  font-size: 13px;
  line-height: 1.8;
  color: var(--text-2);
}
.fit-assessment {
  margin-top: 14px;
  padding: 14px 16px;
  border-radius: var(--r-md);
  background: var(--bg-subtle);
  font-size: 13px;
  color: var(--text-2);
}
.fit-assessment b { display: block; margin-bottom: 4px; color: var(--text-1); }
.fit-assessment p { margin: 0; line-height: 1.75; }

/* ── 处理中 / 失败 ──────────────────────────────────────────────── */
.state-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 56px 24px;
  text-align: center;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--r-lg);
}
.state-card h3 { margin: 6px 0 0; font-size: 16px; }
.state-card p { margin: 0; font-size: 13px; color: var(--text-3); }
.state-card__icon { font-size: 30px; color: var(--brand-600); }
.state-card__icon--fail { color: var(--danger); }
.state-card__warn { color: var(--warn) !important; }

@media (max-width: 980px) {
  .dim-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .summary-grid { grid-template-columns: 1fr; }
}
@media (max-width: 640px) {
  .dim-grid { grid-template-columns: 1fr; }
  .score-hero { flex-direction: column; text-align: center; }
}
</style>
