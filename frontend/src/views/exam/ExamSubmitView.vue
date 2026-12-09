<template>
  <div class="page page--narrow">
    <header class="page-head">
      <div class="page-head__main">
        <h2 class="page-head__title">练习批改</h2>
        <p class="page-head__sub">上传作答文档，系统会逐题批改并汇总薄弱点；结果需复核后才发布</p>
      </div>
    </header>

    <section class="card form-card">
      <el-form :model="form" label-position="top" class="submit-form">
        <el-form-item label="练习编号">
          <el-input v-model="form.examId" placeholder="请输入练习编号（由管理员提供）" />
        </el-form-item>

        <el-form-item label="作答文件">
          <el-upload
            ref="uploadRef"
            :auto-upload="false"
            :limit="1"
            accept=".docx"
            drag
            class="upload-drag"
            :on-change="handleFileChange"
            :on-remove="() => (form.file = null)"
          >
            <el-icon class="upload-drag__icon"><UploadFilled /></el-icon>
            <div class="el-upload__text">拖拽文件到此处，或<em>点击选择</em></div>
            <template #tip>
              <div class="upload-tip">仅支持 .docx 格式，单个文件不超过 20MB</div>
            </template>
          </el-upload>
        </el-form-item>

        <el-button
          type="primary"
          size="large"
          :loading="loading"
          :disabled="!form.examId || !form.file"
          @click="handleSubmit"
        >
          {{ loading ? '正在提交…' : '提交批改' }}
        </el-button>
      </el-form>
    </section>

    <section class="card">
      <div class="card-head">
        <h3 class="section-title">历史提交</h3>
      </div>

      <div v-if="!recentSubmissions.length" class="empty-state">
        <span class="empty-state__icon">📝</span>
        还没有提交记录
      </div>

      <el-table v-else :data="recentSubmissions" size="small">
        <el-table-column prop="exam_title" label="练习" min-width="160" />
        <el-table-column prop="submitted_at" label="提交时间" width="170" />
        <el-table-column label="状态" width="150">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="110" align="right">
          <template #default="{ row }">
            <el-button text type="primary" size="small" @click="router.push(`/exam/${row.submission_id}`)">
              查看结果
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
import { ElMessage, type UploadFile } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { examApi, type MySubmissionItem } from '@/api/exam'

const router = useRouter()
const loading = ref(false)
const form = reactive({ examId: '', file: null as File | null })
const recentSubmissions = ref<MySubmissionItem[]>([])

async function fetchSubmissions() {
  try {
    const { data } = await examApi.listMySubmissions()
    recentSubmissions.value = data.items
  } catch {
    // 忽略
  }
}

function handleFileChange(file: UploadFile) {
  form.file = file.raw ?? null
}

function statusType(status: string) {
  if (status === 'published') return 'success'
  if (status === 'pending_review') return 'warning'
  if (status === 'submitted') return 'danger'
  return 'info'
}

function statusLabel(status: string) {
  if (status === 'published') return '已发布'
  if (status === 'pending_review') return '等待复核'
  if (status === 'ai_processing') return '批改中'
  if (status === 'submitted') return '处理失败，请重新提交'
  return status
}

async function handleSubmit() {
  if (!form.examId || !form.file) return
  loading.value = true
  try {
    await examApi.submit(form.examId, form.file)
    ElMessage.success('已提交，正在批改中…')
    form.examId = ''
    form.file = null
    await fetchSubmissions()
  } catch {
    // 错误已由 client 拦截器处理
  } finally {
    loading.value = false
  }
}

onMounted(fetchSubmissions)
</script>

<style scoped>
.form-card { padding: 20px; }
.submit-form :deep(.el-form-item__label) {
  font-size: 12.5px;
  font-weight: 550;
  color: var(--text-2);
  padding-bottom: 6px;
}
.submit-form :deep(.el-form-item) { margin-bottom: 20px; }

.upload-drag { width: 100%; }
.upload-drag :deep(.el-upload) {
  width: 100%;
  display: block;
}
.upload-drag :deep(.el-upload-dragger) {
  width: 100%;
  min-height: 148px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-md);
  border-color: #cfd4e2;
  background: var(--bg-subtle);
  transition: border-color 0.2s var(--ease), background-color 0.2s var(--ease);
}
.upload-drag :deep(.el-form-item__content),
.submit-form :deep(.el-form-item__content) { width: 100%; }
.upload-drag :deep(.el-upload-dragger:hover) {
  border-color: var(--brand-400);
  background: var(--brand-50);
}
.upload-drag__icon {
  font-size: 34px;
  color: var(--brand-400);
  margin-bottom: 6px;
}
.upload-tip {
  font-size: 11.5px;
  color: var(--text-3);
  margin-top: 6px;
}

.card-head { padding: 16px 18px 2px; }
.card-head .section-title { margin-bottom: 0; }
</style>
