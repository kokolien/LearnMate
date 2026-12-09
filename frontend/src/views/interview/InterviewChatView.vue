<template>
  <div class="interview-chat">
    <!-- 阶段进度条 -->
    <div class="stage-card">
      <StageProgressBar :current="currentStage" />
    </div>

    <!-- 报告（面试结束后显示） -->
    <template v-if="isFinished && report">
      <section class="card report-card">
        <header class="report-head">
          <h3>{{ report.target_position }}</h3>
          <span class="meta">面试反馈报告</span>
        </header>

        <div class="report-hero">
          <div class="report-hero__score">
            <span class="report-hero__num">{{ report.overall_score }}</span>
            <span class="report-hero__max">/ 100</span>
          </div>
          <p class="report-comment">{{ report.overall_comment }}</p>
        </div>

        <div class="report-grid">
          <div class="report-panel report-panel--good">
            <h4><el-icon><CircleCheck /></el-icon>优势</h4>
            <ul><li v-for="(s, i) in report.strengths" :key="i">{{ s }}</li></ul>
          </div>
          <div class="report-panel report-panel--todo">
            <h4><el-icon><Tools /></el-icon>待提升</h4>
            <ul><li v-for="(s, i) in report.improvements" :key="i">{{ s }}</li></ul>
          </div>
        </div>

        <el-divider />

        <h4 class="section-title">各维度评分</h4>
        <div class="dim-grid">
          <div v-for="dim in report.dimensions" :key="dim.dimension" class="dim-item">
            <div class="dim-item__head">
              <span class="dim-item__name">{{ dim.dimension }}</span>
              <span class="dim-item__score">{{ dim.score }}</span>
            </div>
            <el-progress :percentage="dim.score" :show-text="false" :stroke-width="6" />
            <p class="dim-item__comment">{{ dim.comment }}</p>
          </div>
        </div>

        <div class="report-next">
          <h4 class="section-title">下一步建议</h4>
          <p>{{ report.next_step_advice }}</p>
          <div class="report-topics">
            <el-tag v-for="(t, i) in report.recommended_topics" :key="i" size="small" effect="plain">
              {{ t }}
            </el-tag>
          </div>
        </div>

        <footer class="report-foot">
          <el-button @click="router.push('/interview')">返回列表</el-button>
        </footer>
      </section>
    </template>

    <!-- 聊天区（面试进行中） -->
    <template v-else>
      <section class="card chat-card">
        <div class="chat-messages" ref="messagesEl">
          <ChatBubble
            v-for="(msg, i) in messages"
            :key="i"
            :role="msg.role"
          >
            <MarkdownRenderer :content="msg.content" />
          </ChatBubble>
          <!-- 流式输出时显示光标动画，同步等待时显示"思考中" -->
          <ChatBubble v-if="loading && !streamingReply" role="assistant">
            <span class="thinking-text">
              <span class="dot" /><span class="dot" /><span class="dot" />
              正在准备问题…
            </span>
          </ChatBubble>
        </div>

        <div class="chat-input-area">
          <el-input
            v-model="inputText"
            type="textarea"
            :rows="3"
            placeholder="输入你的回答，Ctrl + Enter 发送"
            resize="none"
            :disabled="loading || isFinished"
            @keydown.ctrl.enter="sendMessage"
          />

          <div class="input-actions">
            <span class="meta">第 {{ totalTurns }} 轮</span>
            <div class="input-actions__right">
              <el-button
                type="danger"
                plain
                size="small"
                :disabled="loading || isFinished"
                @click="endInterview"
              >
                结束面试
              </el-button>
              <el-button
                type="primary"
                :loading="loading"
                :disabled="!inputText.trim() || isFinished"
                @click="sendMessage"
              >
                发送
              </el-button>
            </div>
          </div>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import ChatBubble from '@/components/chat/ChatBubble.vue'
import MarkdownRenderer from '@/components/chat/MarkdownRenderer.vue'
import StageProgressBar from '@/components/interview/StageProgressBar.vue'
import { CircleCheck, Tools } from '@element-plus/icons-vue'
import { interviewApi, type InterviewReport } from '@/api/interview'
import client from '@/api/client'

interface Message { role: 'user' | 'assistant'; content: string }

const route = useRoute()
const router = useRouter()
const sessionId = route.params.sessionId as string

// ── 聊天状态 ──────────────────────────────────────────────────
const messages = ref<Message[]>([])
const inputText = ref('')
const loading = ref(false)
const streamingReply = ref(false)  // 流式输出进行中（区别于初始等待）
const currentStage = ref('warmup')
const totalTurns = ref(0)
const isFinished = ref(false)
const report = ref<InterviewReport | null>(null)
const messagesEl = ref<HTMLElement>()


// ── 发送消息（流式） ──────────────────────────────────────────
async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || loading.value) return

  messages.value.push({ role: 'user', content: text })
  inputText.value = ''
  loading.value = true
  await scrollToBottom()

  // 不预插入气泡：等第一个 token 或 done 事件到来时再插入，
  // 避免与"思考中..."条件气泡同时出现导致双气泡。
  let streamBubbleIndex = -1  // -1 表示尚未插入 assistant 气泡

  return new Promise<void>((resolve) => {
    interviewApi.chatStream(sessionId, text, {
      onToken: async (chunk) => {
        // 第一个 token 到来时才插入气泡
        if (streamBubbleIndex === -1) {
          messages.value.push({ role: 'assistant', content: '' })
          streamBubbleIndex = messages.value.length - 1
          streamingReply.value = true
        }
        messages.value[streamBubbleIndex].content += chunk
        await scrollToBottom()
      },
      onDone: async (meta) => {
        streamingReply.value = false
        currentStage.value = meta.current_stage
        totalTurns.value = meta.total_turns

        if (streamBubbleIndex === -1) {
          // generate_response_node 使用 ainvoke（无 token 事件），
          // 回复内容由 done 事件的 reply 字段携带，此时才插入气泡。
          if (meta.reply) {
            messages.value.push({ role: 'assistant', content: meta.reply })
            streamBubbleIndex = messages.value.length - 1
          }
          // 若 reply 也为空（generate_report 路径），则不插入气泡
        } else if (!messages.value[streamBubbleIndex]?.content && meta.reply) {
          // 有气泡但内容为空（极少情况）：用 reply 填充
          messages.value[streamBubbleIndex].content = meta.reply
        }

        const replyContent = messages.value[streamBubbleIndex]?.content ?? ''

        if (meta.is_finished) {
          isFinished.value = true
          await fetchReport()
        }

        loading.value = false
        await scrollToBottom()
        resolve()
      },
      onError: async (_err) => {
        streamingReply.value = false
        // 若已插入气泡但内容为空，移除避免残留
        if (streamBubbleIndex !== -1 && !messages.value[streamBubbleIndex]?.content) {
          messages.value.splice(streamBubbleIndex, 1)
        }
        ElMessage.error('发送失败，请重试')
        loading.value = false
        await scrollToBottom()
        resolve()
      },
    })
  })
}

async function endInterview() {
  inputText.value = '结束面试'
  await sendMessage()
}

async function fetchReport() {
  try {
    const res = await client.get(`/interview/sessions/${sessionId}/report`, {
      validateStatus: (s: number) => s < 500,
    })
    if (res.status === 200) report.value = res.data
  } catch { /* ignore */ }
}

async function scrollToBottom() {
  await nextTick()
  if (messagesEl.value) {
    messagesEl.value.scrollTop = messagesEl.value.scrollHeight
  }
}

// ── 生命周期 ──────────────────────────────────────────────────
onMounted(async () => {
  const openingMessage = (history.state as any)?.openingMessage
  if (openingMessage) {
    messages.value.push({ role: 'assistant', content: openingMessage })
  }

  try {
    const res = await client.get(`/interview/sessions/${sessionId}/report`, {
      validateStatus: (s: number) => s < 500,
    })
    if (res.status === 200 && res.data?.overall_score) {
      isFinished.value = true
      report.value = res.data
      currentStage.value = 'finished'
    }
  } catch { /* ignore */ }
})

</script>

<style scoped>
.interview-chat {
  max-width: var(--content-max);
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
  height: calc(100vh - var(--header-h) - 52px);
}

.stage-card {
  flex-shrink: 0;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--r-lg);
  box-shadow: var(--shadow-xs);
  padding: 2px 20px;
}

/* ── 聊天卡 ─────────────────────────────────────────────────────── */
.chat-card {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px 22px;
}
.thinking-text {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--text-3);
}
.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--brand-300);
  animation: bounce 1.2s infinite ease-in-out;
}
.dot:nth-child(2) { animation-delay: 0.2s; }
.dot:nth-child(3) { animation-delay: 0.4s; }
@keyframes bounce {
  0%, 80%, 100% { transform: scale(0.7); opacity: 0.4; }
  40%           { transform: scale(1.1); opacity: 1; }
}

.chat-input-area {
  border-top: 1px solid var(--border);
  padding: 14px 16px 12px;
  flex-shrink: 0;
}
.chat-input-area :deep(.el-textarea__inner) {
  background: var(--bg-subtle);
  border-radius: 10px;
  box-shadow: 0 0 0 1px var(--border) inset;
  font-size: 13.5px;
  line-height: 1.65;
}
.chat-input-area :deep(.el-textarea__inner:focus) {
  background: var(--bg-surface);
  box-shadow: 0 0 0 1px var(--brand-500) inset, 0 0 0 3px var(--brand-50);
}
.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 10px;
}
.input-actions__right { display: flex; gap: 8px; align-items: center; }

/* ── 报告 ───────────────────────────────────────────────────────── */
.report-card {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 24px 26px 28px;
}
.report-head {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin-bottom: 18px;
}
.report-head h3 {
  margin: 0;
  font-size: 19px;
  font-weight: 680;
  letter-spacing: -0.02em;
}

.report-hero {
  display: flex;
  align-items: center;
  gap: 26px;
  padding: 20px 24px;
  border-radius: var(--r-lg);
  background: linear-gradient(120deg, var(--brand-50) 0%, #f5f3ff 100%);
  border: 1px solid var(--brand-100);
}
.report-hero__score {
  display: flex;
  align-items: baseline;
  gap: 4px;
  flex-shrink: 0;
}
.report-hero__num {
  font-size: 44px;
  font-weight: 700;
  line-height: 1;
  letter-spacing: -0.03em;
  color: var(--brand-700);
  font-variant-numeric: tabular-nums;
}
.report-hero__max { font-size: 14px; color: var(--text-3); }
.report-comment {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.8;
  color: var(--text-2);
}

.report-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  margin-top: 16px;
}
.report-panel {
  border-radius: var(--r-md);
  padding: 14px 16px;
  border: 1px solid var(--border);
}
.report-panel--good { background: var(--ok-bg); border-color: rgba(22, 163, 74, 0.16); }
.report-panel--todo { background: var(--brand-50); border-color: var(--brand-100); }
.report-panel h4 {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0 0 8px;
  font-size: 13px;
  font-weight: 620;
}
.report-panel--good h4 { color: #15803d; }
.report-panel--todo h4 { color: var(--brand-700); }
.report-panel ul {
  margin: 0;
  padding-left: 18px;
  font-size: 13px;
  line-height: 1.8;
  color: var(--text-2);
}

.dim-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}
.dim-item {
  padding: 12px 14px;
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg-subtle);
}
.dim-item__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}
.dim-item__name { font-size: 12.5px; color: var(--text-2); }
.dim-item__score {
  font-size: 17px;
  font-weight: 700;
  color: var(--brand-700);
  font-variant-numeric: tabular-nums;
}
.dim-item__comment {
  margin: 8px 0 0;
  font-size: 11.5px;
  line-height: 1.6;
  color: var(--text-3);
}

.report-next {
  margin-top: 18px;
  padding: 16px 18px;
  border-radius: var(--r-md);
  background: var(--bg-subtle);
}
.report-next p {
  margin: 0 0 10px;
  font-size: 13px;
  line-height: 1.8;
  color: var(--text-2);
}
.report-topics { display: flex; flex-wrap: wrap; gap: 8px; }

.report-foot {
  margin-top: 22px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
}

@media (max-width: 900px) {
  .dim-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .report-grid { grid-template-columns: 1fr; }
  .report-hero { flex-direction: column; align-items: flex-start; gap: 12px; }
}
</style>
