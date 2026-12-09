<template>
  <div class="page page--narrow">
    <header class="page-head">
      <div class="page-head__main">
        <h2 class="page-head__title">面试模拟</h2>
        <p class="page-head__sub">按目标岗位生成问题，覆盖原理追问与项目深挖，结束后输出结构化反馈</p>
      </div>
    </header>

    <section class="card setup-card">
      <el-form :model="form" label-position="top">
        <el-form-item label="目标岗位">
          <el-input
            v-model="form.targetPosition"
            placeholder="例如：Java 后端开发工程师"
            size="large"
          />
        </el-form-item>

        <el-form-item label="关联简历（可选）">
          <el-select
            v-model="form.resumeReviewId"
            placeholder="选择一份已诊断的简历，问题会更有针对性"
            clearable
            class="full-select"
          >
            <el-option
              v-for="r in resumeHistory"
              :key="r.review_id"
              :label="`${r.review_id.slice(0, 8)}… (${r.created_at})`"
              :value="r.review_id"
            />
          </el-select>
        </el-form-item>

        <div class="setup-actions">
          <span class="meta">开始后可以随时结束并查看报告</span>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            :disabled="!form.targetPosition.trim()"
            @click="startInterview"
          >
            开始模拟
          </el-button>
        </div>
      </el-form>
    </section>

    <section class="card">
      <div class="card-head">
        <h3 class="section-title">历史面试记录</h3>
        <el-button text :icon="Refresh" @click="fetchHistory">刷新</el-button>
      </div>

      <div v-if="!history.length" class="empty-state">
        <span class="empty-state__icon">🎤</span>
        还没有面试记录，先开始一次模拟吧
      </div>

      <el-table v-else :data="history" size="small">
        <el-table-column prop="target_position" label="目标岗位" min-width="160" />
        <el-table-column label="综合评分" width="110">
          <template #default="{ row }">
            <span v-if="row.overall_score" class="score-inline">{{ row.overall_score }}</span>
            <el-tag v-else type="info" size="small">进行中</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'finished' ? 'success' : 'warning'" size="small" effect="light">
              {{ row.status === 'finished' ? '已完成' : '进行中' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="时间" width="170" />
        <el-table-column label="操作" width="110" align="right">
          <template #default="{ row }">
            <el-button text type="primary" size="small" @click="router.push(`/interview/${row.session_id}`)">
              {{ row.status === 'finished' ? '查看报告' : '继续' }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Refresh } from '@element-plus/icons-vue'
import { interviewApi, type SessionListItem } from '@/api/interview'
import { resumeApi, type ReviewListItem } from '@/api/resume'

const router = useRouter()
const loading = ref(false)
const form = reactive({ targetPosition: '', resumeReviewId: '' })
const history = ref<SessionListItem[]>([])
const resumeHistory = ref<ReviewListItem[]>([])

async function startInterview() {
  if (!form.targetPosition.trim()) return
  loading.value = true
  try {
    const { data } = await interviewApi.startSession({
      target_position: form.targetPosition,
      resume_review_id: form.resumeReviewId || null,
    })
    router.push({ path: `/interview/${data.session_id}`, state: { openingMessage: data.message } })
  } finally {
    loading.value = false
  }
}

async function fetchHistory() {
  try {
    const { data } = await interviewApi.listSessions()
    history.value = data.items
  } catch { /* ignore */ }
}

onMounted(async () => {
  fetchHistory()
  try {
    const { data } = await resumeApi.listReviews()
    resumeHistory.value = data.items.filter(r => r.status === 'done')
  } catch { /* ignore */ }
})
</script>

<style scoped>
.setup-card { padding: 20px; }
.setup-card :deep(.el-form-item__label) {
  font-size: 12.5px;
  font-weight: 550;
  color: var(--text-2);
  padding-bottom: 6px;
}
.full-select { width: 100%; }
.setup-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-top: 4px;
  flex-wrap: wrap;
}

.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 18px 2px;
}
.card-head .section-title { margin-bottom: 0; }

.score-inline {
  font-weight: 600;
  color: var(--brand-700);
  font-variant-numeric: tabular-nums;
}
</style>
