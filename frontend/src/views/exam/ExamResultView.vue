<template>
  <div class="page page--narrow">
    <header class="page-head">
      <div class="page-head__main">
        <el-page-header @back="router.push('/exam')">
          <template #content>
            <span class="page-head__title" style="font-size: 19px">批改结果</span>
          </template>
        </el-page-header>
      </div>
      <div class="page-head__actions">
        <el-tag :type="statusAlertType" effect="light" round>{{ statusShort }}</el-tag>
      </div>
    </header>

    <div v-if="loading">
      <div class="card" style="padding: 22px"><el-skeleton :rows="8" animated /></div>
    </div>

    <template v-else-if="review">
      <!-- 状态提示 -->
      <el-alert
        v-if="review.pre_review_summary"
        :title="statusTitle"
        :type="statusAlertType"
        :closable="false"
        class="status-alert"
      />

      <!-- 得分 + 薄弱点 -->
      <div class="result-grid" :class="{ 'result-grid--split': review.weak_points?.length }">
        <div class="score-card">
          <div class="score-card__num">
            {{ review.pre_review_summary?.total_score ?? '--' }}
            <span class="score-card__full">/ {{ review.pre_review_summary?.full_score ?? '--' }}</span>
          </div>
          <div class="score-card__label">{{ review.status === 'published' ? '最终得分' : '预评分' }}</div>
        </div>

        <div v-if="review.weak_points?.length" class="card weak-card">
          <h3 class="section-title">知识薄弱点</h3>
          <div class="weak-tags">
            <el-tag
              v-for="(wp, i) in review.weak_points"
              :key="i"
              type="danger"
              effect="light"
              size="small"
            >
              {{ wp.knowledge_point ?? wp.tag ?? '未标注' }} · 错 {{ wp.wrong_count }} 题
            </el-tag>
          </div>
          <p v-if="review.weak_points_summary" class="weak-summary">
            {{ review.weak_points_summary }}
          </p>
        </div>
      </div>

      <!-- 逐题详情 -->
      <section class="card">
        <div class="card-head">
          <h3 class="section-title">逐题批改详情</h3>
          <span class="meta">共 {{ review.pre_review_summary?.by_question?.length ?? 0 }} 题</span>
        </div>

        <el-collapse class="q-collapse">
          <el-collapse-item
            v-for="q in review.pre_review_summary?.by_question"
            :key="q.question_id"
            :name="q.question_id"
          >
            <template #title>
              <div class="q-title">
                <span class="q-title__name">第 {{ q.question_no }} 题</span>
                <span class="q-title__type">{{ q.question_type }}</span>
                <el-tag type="success" size="small" effect="light" class="q-title__score">
                  {{ q.final_score ?? q.score }} / {{ q.full_score }} 分
                </el-tag>
              </div>
            </template>

            <div class="q-detail">
              <div class="q-row">
                <span class="q-row__label">作答内容</span>
                <span class="q-row__text">{{ q.student_answer }}</span>
              </div>
              <div v-if="q.correct_answer" class="q-row">
                <span class="q-row__label">参考答案</span>
                <span class="q-row__text">{{ q.correct_answer }}</span>
              </div>
              <div class="q-row">
                <span class="q-row__label">AI 反馈</span>
                <span class="q-row__text">{{ q.ai_feedback }}</span>
              </div>
              <div v-if="q.teacher_comment" class="q-row q-row--note">
                <span class="q-row__label">复核批注</span>
                <span class="q-row__text">{{ q.teacher_comment }}</span>
              </div>
              <div v-if="q.final_score !== undefined" class="q-row">
                <span class="q-row__label">最终得分</span>
                <span class="q-row__text">{{ q.final_score }} 分</span>
              </div>
            </div>
          </el-collapse-item>
        </el-collapse>
      </section>
    </template>

    <div v-else class="empty-state">
      <span class="empty-state__icon">⏳</span>
      暂时还没有批改结果，稍后再刷新看看
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { examApi, type ReviewDetail } from '@/api/exam'

const route = useRoute()
const router = useRouter()
const loading = ref(true)
const review = ref<ReviewDetail | null>(null)
let pollTimer: ReturnType<typeof setTimeout> | null = null

const statusTitle = computed(() => {
  if (!review.value) return ''
  if (review.value.status === 'published') return '已复核发布，以下为最终成绩'
  if (review.value.status === 'pending_review') return '批改完成，等待复核确认'
  return '正在批改中，请稍候…'
})

const statusShort = computed(() => {
  if (!review.value) return '加载中'
  if (review.value.status === 'published') return '已发布'
  if (review.value.status === 'pending_review') return '待复核'
  return '批改中'
})

const statusAlertType = computed(() => {
  if (review.value?.status === 'published') return 'success'
  if (review.value?.status === 'pending_review') return 'warning'
  return 'info'
})

async function fetchReview() {
  try {
    const { data } = await examApi.getSubmissionReview(route.params.submissionId as string)
    review.value = data
    // 已发布或有结果时停止轮询
    if (data.status === 'published' || data.pre_review_summary) {
      stopPoll()
    }
  } catch {
    stopPoll()
  } finally {
    loading.value = false
  }
}

function stopPoll() {
  if (pollTimer) { clearTimeout(pollTimer); pollTimer = null }
}

onMounted(() => {
  fetchReview()
  // 使用递归 setTimeout 替代 setInterval，避免请求堆积
  const schedulePoll = () => {
    pollTimer = setTimeout(async () => {
      await fetchReview()
      if (review.value?.status !== 'published' && !review.value?.pre_review_summary) {
        schedulePoll()
      }
    }, 8_000)
  }
  schedulePoll()
})

onUnmounted(stopPoll)
</script>

<style scoped>
.status-alert { border-radius: var(--r-md); }

/* ── 得分 + 薄弱点 ──────────────────────────────────────────────── */
.result-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 16px;
}
.result-grid--split { grid-template-columns: 260px 1fr; }

.score-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 26px 20px;
  border-radius: var(--r-lg);
  background: linear-gradient(135deg, var(--brand-50) 0%, #f5f3ff 100%);
  border: 1px solid var(--brand-100);
}
.score-card__num {
  font-size: 38px;
  font-weight: 700;
  letter-spacing: -0.03em;
  color: var(--brand-700);
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}
.score-card__full { font-size: 15px; font-weight: 500; color: var(--text-3); }
.score-card__label { font-size: 12.5px; color: var(--text-3); }

.weak-card { padding: 18px; }
.weak-tags { display: flex; flex-wrap: wrap; gap: 8px; }
.weak-summary {
  margin: 12px 0 0;
  font-size: 13px;
  line-height: 1.75;
  color: var(--text-2);
}

/* ── 逐题详情 ───────────────────────────────────────────────────── */
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 18px 2px;
}
.card-head .section-title { margin-bottom: 0; }

.q-collapse { border: none; padding: 0 8px 8px; }
.q-collapse :deep(.el-collapse-item__header) {
  height: auto;
  min-height: 46px;
  padding: 8px 10px;
  border-bottom: 1px solid var(--border);
  background: transparent;
}
.q-collapse :deep(.el-collapse-item__wrap) { border-bottom: 1px solid var(--border); background: transparent; }
.q-collapse :deep(.el-collapse-item__content) { padding: 12px 10px 16px; }

.q-title { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.q-title__name { font-size: 13.5px; font-weight: 600; color: var(--text-1); }
.q-title__type {
  font-size: 11.5px;
  color: var(--text-3);
  padding: 1px 7px;
  border-radius: var(--r-pill);
  background: var(--bg-hover);
}
.q-title__score { margin-left: auto; }

.q-detail { display: flex; flex-direction: column; gap: 10px; }
.q-row {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  font-size: 13px;
  line-height: 1.75;
}
.q-row__label {
  flex-shrink: 0;
  width: 68px;
  color: var(--text-3);
  font-size: 12.5px;
}
.q-row__text { color: var(--text-1); min-width: 0; }
.q-row--note {
  padding: 10px 12px;
  border-radius: var(--r-sm);
  background: var(--warn-bg);
}
.q-row--note .q-row__text { color: #92400e; }

@media (max-width: 760px) {
  .result-grid--split { grid-template-columns: 1fr; }
}
</style>
