<template>
  <div class="page">
    <header class="page-head">
      <div class="page-head__main">
        <h2 class="page-head__title">知识待补充</h2>
        <p class="page-head__sub">核对低置信度问题。补齐知识库后标记为已解决，重复或无关的问题可忽略。</p>
      </div>
      <el-button :disabled="busy" @click="load">刷新</el-button>
    </header>
    <section class="card queue">
      <el-radio-group v-model="status" :disabled="busy" @change="changeStatus">
        <el-radio-button value="pending">待处理</el-radio-button>
        <el-radio-button value="resolved">已解决</el-radio-button>
        <el-radio-button value="dismissed">已忽略</el-radio-button>
      </el-radio-group>
      <el-table v-loading="busy" :data="rows" empty-text="暂无相关问题">
        <el-table-column label="问题" prop="question" min-width="260" />
        <el-table-column label="置信度" width="100">
          <template #default="{ row }">{{ (row.confidence * 100).toFixed(1) }}%</template>
        </el-table-column>
        <el-table-column label="提交时间" width="185">
          <template #default="{ row }">{{ new Date(row.created_at).toLocaleString() }}</template>
        </el-table-column>
        <el-table-column v-if="status === 'pending'" label="处理" width="170">
          <template #default="{ row }">
            <el-button link type="primary" :disabled="busy" @click="decide(row.id, 'resolved')">标记已解决</el-button>
            <el-button link :disabled="busy" @click="decide(row.id, 'dismissed')">忽略</el-button>
          </template>
        </el-table-column>
        <el-table-column v-else label="处理记录" width="220">
          <template #default="{ row }">
            {{ row.reviewer }} · {{ new Date(row.resolved_at).toLocaleString() }}
          </template>
        </el-table-column>
      </el-table>
      <el-pagination v-model:current-page="page" :page-size="20" :total="total" :disabled="busy"
        layout="total, prev, pager, next" @current-change="load" />
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import client from '@/api/client'

interface Entry {
  id: string
  question: string
  confidence: number
  created_at: string
  resolved_at: string | null
  reviewer: string | null
}

const status = ref('pending')
const page = ref(1)
const total = ref(0)
const rows = ref<Entry[]>([])
const busy = ref(false)

async function load() {
  busy.value = true
  try {
    const { data } = await client.get<{ items: Entry[]; total: number }>('/knowledge/pending', {
      params: { status: status.value, page: page.value },
    })
    rows.value = data.items
    total.value = data.total
  } catch {
    rows.value = []
    total.value = 0
  } finally {
    busy.value = false
  }
}

function changeStatus() {
  page.value = 1
  load()
}

async function decide(id: string, next: 'resolved' | 'dismissed') {
  const message = next === 'resolved' ? '已补充知识库，确认标记为已解决？' : '确认忽略该问题？'
  if (!await ElMessageBox.confirm(message, '处理知识缺口').catch(() => false)) return
  busy.value = true
  try {
    await client.patch('/knowledge/pending/' + id, { status: next })
    ElMessage.success('处理成功')
    if (rows.value.length === 1 && page.value > 1) page.value--
  } catch {
    // 请求拦截器显示错误，同步其他教师可能已处理的记录。
  } finally {
    await load()
  }
}

onMounted(load)
</script>

<style scoped>
.queue { display: grid; gap: 20px; padding: 24px; grid-template-columns: minmax(0, 1fr); }
</style>
