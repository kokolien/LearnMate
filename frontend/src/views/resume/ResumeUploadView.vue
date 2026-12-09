<template>
  <div class="page page--narrow">
    <header class="page-head">
      <div class="page-head__main">
        <h2 class="page-head__title">简历诊断</h2>
        <p class="page-head__sub">上传 PDF，系统会从六个维度评审，并逐条指出可改进的位置</p>
      </div>
    </header>

    <!-- 上传区 -->
    <section
      class="dropzone"
      :class="{ 'is-dragging': dragging, 'has-file': !!selectedFile }"
      @click="triggerFilePicker"
      @dragover.prevent="dragging = true"
      @dragleave.prevent="dragging = false"
      @drop.prevent="handleDrop"
    >
      <input
        ref="fileInputRef"
        type="file"
        accept=".pdf"
        class="dropzone__input"
        @change="handleFileChange"
      />

      <template v-if="!selectedFile">
        <span class="dropzone__icon"><el-icon><UploadFilled /></el-icon></span>
        <h3>拖拽 PDF 到这里，或点击选择文件</h3>
        <p>仅支持 PDF 格式，单个文件不超过 10MB</p>
      </template>

      <template v-else>
        <span class="dropzone__icon dropzone__icon--file"><el-icon><Document /></el-icon></span>
        <h3 class="dropzone__filename">{{ selectedFile.name }}</h3>
        <p>{{ fileSizeLabel }} · 点击可重新选择</p>
        <div class="dropzone__actions" @click.stop>
          <el-button text type="danger" :icon="Delete" @click="clearFile">移除</el-button>
          <el-button type="primary" :loading="loading" @click="handleUpload">
            {{ loading ? '正在提交…' : '开始诊断' }}
          </el-button>
        </div>
      </template>
    </section>

    <!-- 历史记录 -->
    <section class="card">
      <div class="card-head">
        <h3 class="section-title">历史诊断记录</h3>
        <el-button text :icon="Refresh" @click="fetchHistory">刷新</el-button>
      </div>

      <div v-if="!history.length" class="empty-state">
        <span class="empty-state__icon">📄</span>
        还没有诊断记录，先上传一份简历试试
      </div>

      <ul v-else class="record-list">
        <li v-for="row in history" :key="row.review_id" class="record" @click="router.push(`/resume/${row.review_id}`)">
          <span class="record__main">
            <span class="record__id mono">{{ shortId(row.review_id) }}</span>
            <span class="record__time">{{ formatTime(row.created_at) }}</span>
          </span>
          <span class="record__tail">
            <el-tag v-if="row.weighted_score !== undefined" size="small" type="success">
              {{ row.weighted_score.toFixed(1) }} 分
            </el-tag>
            <el-tag v-else size="small" type="info">分析中</el-tag>
            <el-button text type="primary" size="small">查看</el-button>
            <el-button text type="danger" size="small" @click.stop="handleDelete(row.review_id)">删除</el-button>
          </span>
        </li>
      </ul>
    </section>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { UploadFilled, Refresh, Document, Delete } from '@element-plus/icons-vue'
import { resumeApi, type ReviewListItem } from '@/api/resume'

const router = useRouter()
const loading = ref(false)
const dragging = ref(false)
const selectedFile = ref<File | null>(null)
const fileInputRef = ref<HTMLInputElement | null>(null)
const history = ref<ReviewListItem[]>([])

const fileSizeLabel = computed(() => {
  const size = selectedFile.value?.size ?? 0
  return size > 1024 * 1024 ? `${(size / 1024 / 1024).toFixed(1)} MB` : `${Math.ceil(size / 1024)} KB`
})

function shortId(id: string) {
  return id ? `${id.slice(0, 8)}…` : '—'
}

// 把后端返回的 ISO 时间（可能带微秒与 +00:00）转成本地可读格式
function formatTime(raw?: string) {
  if (!raw) return '—'
  const d = new Date(raw)
  if (Number.isNaN(d.getTime())) return raw
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

function triggerFilePicker() {
  fileInputRef.value?.click()
}

function accept(file: File | null) {
  if (!file) return
  if (file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) {
    ElMessage.error('请选择 PDF 格式的文件')
    return
  }
  if (file.size > 10 * 1024 * 1024) {
    ElMessage.error('文件超过 10MB 限制')
    return
  }
  selectedFile.value = file
}

function handleFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  accept(input.files?.[0] ?? null)
  input.value = ''
}

function handleDrop(event: DragEvent) {
  dragging.value = false
  accept(event.dataTransfer?.files?.[0] ?? null)
}

function clearFile() {
  selectedFile.value = null
  dragging.value = false
}

async function handleUpload() {
  if (!selectedFile.value) return
  loading.value = true
  try {
    const { data } = await resumeApi.upload(selectedFile.value)
    ElMessage.success('已提交，正在分析中…')
    router.push(`/resume/${data.review_id}`)
  } finally {
    loading.value = false
  }
}

async function handleDelete(reviewId: string) {
  try {
    await resumeApi.deleteReview(reviewId)
    history.value = history.value.filter(r => r.review_id !== reviewId)
    ElMessage.success('已删除')
  } catch { /* 错误由 client 拦截器统一处理 */ }
}

async function fetchHistory() {
  try {
    const { data } = await resumeApi.listReviews()
    history.value = data.items
  } catch { /* ignore */ }
}

onMounted(fetchHistory)
</script>

<style scoped>
/* ── 拖拽上传区 ─────────────────────────────────────────────────── */
.dropzone {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 40px 24px;
  text-align: center;
  cursor: pointer;
  border-radius: var(--r-lg);
  border: 1.5px dashed #cfd4e2;
  background: var(--bg-surface);
  transition: border-color 0.2s var(--ease), background-color 0.2s var(--ease),
              transform 0.2s var(--ease);
}
.dropzone:hover {
  border-color: var(--brand-300);
  background: var(--brand-50);
}
.dropzone.is-dragging {
  border-color: var(--brand-500);
  background: var(--brand-50);
  transform: scale(1.005);
}
.dropzone.has-file { border-style: solid; cursor: default; }
.dropzone__input { display: none; }

.dropzone__icon {
  width: 52px;
  height: 52px;
  border-radius: 15px;
  display: grid;
  place-items: center;
  font-size: 23px;
  color: var(--brand-600);
  background: var(--brand-50);
  border: 1px solid var(--brand-100);
  margin-bottom: 4px;
}
.dropzone__icon--file {
  color: var(--ok);
  background: var(--ok-bg);
  border-color: rgba(22, 163, 74, 0.18);
}
.dropzone h3 {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
}
.dropzone p {
  margin: 0;
  font-size: 12.5px;
  color: var(--text-3);
}
.dropzone__filename {
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.dropzone__actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}

/* ── 历史记录 ───────────────────────────────────────────────────── */
.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 18px 0;
}
.card-head .section-title { margin-bottom: 0; }

.record-list {
  list-style: none;
  margin: 12px 0 0;
  padding: 0 8px 8px;
}
.record {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 11px 10px;
  border-radius: 8px;
  cursor: pointer;
  transition: background-color 0.16s var(--ease);
}
.record:hover { background: var(--bg-subtle); }
.record + .record { border-top: 1px solid var(--border); border-radius: 0 0 8px 8px; }
.record__main {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}
.record__id {
  font-size: 12.5px;
  font-weight: 550;
  color: var(--text-1);
}
.record__time {
  font-size: 11.5px;
  color: var(--text-3);
}
.record__tail {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}
</style>
