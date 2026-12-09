<template>
  <div class="chat-page">
    <div class="chat-panel">
      <!-- 顶部说明 -->
      <div class="chat-header-hint">
        <span class="chat-header-hint__dot" />
        自动识别需求，并交由最合适的处理流程
      </div>

      <!-- 消息区 -->
      <div class="chat-messages" ref="messagesEl">
        <div v-if="messages.length === 0 && !isStreaming" class="chat-empty">
          <span class="chat-empty__mark"><el-icon><MagicStick /></el-icon></span>
          <h3>你好，我是 LearnMate</h3>
          <p>直接描述你想解决的事，我会判断该走哪条流程。试试下面这些：</p>
          <div class="chat-empty__chips">
            <button
              v-for="q in exampleQueries"
              :key="q"
              type="button"
              class="chat-empty__chip"
              @click="sendExample(q)"
            >{{ q }}</button>
          </div>
        </div>

        <template v-for="(msg, i) in messages" :key="i">
          <!-- 路由决策卡片（仅 assistant 消息有） -->
          <RoutingDecisionCard
            v-if="msg.routingDecision"
            :agent-type="msg.routingDecision.agent_type"
            :agent-display="msg.routingDecision.agent_display"
            :confidence="msg.routingDecision.confidence"
            :reason="msg.routingDecision.reason"
            :execution-mode="msg.routingDecision.execution_mode"
          />

          <!-- 多 Agent 协同管道计划卡片 -->
          <PipelinePlanCard
            v-if="msg.pipelinePlan"
            :title="msg.pipelinePlan.title"
            :intro="msg.pipelinePlan.intro"
            :steps="msg.pipelinePlan.steps"
          />

          <!-- 普通气泡（pipeline_plan 消息无需气泡） -->
          <ChatBubble v-if="!msg.pipelinePlan" :role="msg.role" :sources="msg.sources">
            <!-- 引导消息：带跳转按钮 -->
            <template v-if="msg.guidance">
              <p style="margin: 0 0 10px">{{ msg.guidance.message }}</p>
              <el-button
                v-if="msg.guidance.action_label"
                type="primary"
                size="small"
                @click="router.push(msg.guidance.action_url)"
              >
                {{ msg.guidance.action_label }} →
              </el-button>
            </template>
            <MarkdownRenderer v-else :content="msg.content" />
          </ChatBubble>
        </template>

        <!-- 流式气泡 -->
        <template v-if="isStreaming">
          <RoutingDecisionCard
            v-if="streamingRouting"
            :agent-type="streamingRouting.agent_type"
            :agent-display="streamingRouting.agent_display"
            :confidence="streamingRouting.confidence"
            :reason="streamingRouting.reason"
            :execution-mode="streamingRouting.execution_mode"
          />
          <ChatBubble role="assistant">
            <template v-if="streamingText">
              <MarkdownRenderer :content="streamingText" />
            </template>
            <span v-else-if="progressStage" class="progress-hint">
              <span class="dot" /><span class="dot" /><span class="dot" />
              {{ progressStage }}
            </span>
            <span v-else class="thinking">
              <span class="dot" /><span class="dot" /><span class="dot" />
            </span>
          </ChatBubble>
        </template>
      </div>

      <!-- 输入区 -->
      <div class="chat-input-area">
        <el-input
          ref="inputRef"
          v-model="inputText"
          type="textarea"
          :rows="3"
          placeholder="描述你想解决的事…"
          resize="none"
          :disabled="isStreaming"
          @keydown="handleKeydown"
        />
        <div class="input-actions">
          <span class="input-hint">Enter 发送 · Shift + Enter 换行</span>
          <el-tag v-if="lastAnswerMode" size="small" :type="answerModeTagType">
            {{ answerModeLabel }}
          </el-tag>
          <el-button
            type="primary"
            :loading="isStreaming"
            :disabled="!inputText.trim() || isStreaming"
            @click="sendMessage"
          >
            发送
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { MagicStick } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import ChatBubble from '@/components/chat/ChatBubble.vue'
import MarkdownRenderer from '@/components/chat/MarkdownRenderer.vue'
import RoutingDecisionCard from '@/components/chat/RoutingDecisionCard.vue'
import PipelinePlanCard from '@/components/chat/PipelinePlanCard.vue'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()

interface RoutingDecision {
  agent_type: string
  agent_display: string
  confidence: number
  reason: string
  execution_mode: string
}

interface GuidanceInfo {
  message: string
  action_label: string
  action_url: string
}

interface PipelineStep {
  step: number
  agent_type: string
  label: string
  desc: string
  action_label: string
  action_url: string
  tip: string
}

interface PipelinePlan {
  title: string
  intro: string
  steps: PipelineStep[]
}

interface Message {
  role: 'user' | 'assistant'
  content: string
  sources?: string[]
  routingDecision?: RoutingDecision
  guidance?: GuidanceInfo
  pipelinePlan?: PipelinePlan
}

const messages = ref<Message[]>([])
const inputText = ref('')
const messagesEl = ref<HTMLElement>()
// 固定 session：同一用户始终复用同一 thread，避免 MemorySaver 无限累积
const sessionId = ref(`unified_${auth.user?.userId ?? 'guest'}`)

const isStreaming = ref(false)
const streamingText = ref('')
const streamingRouting = ref<RoutingDecision | null>(null)
const progressStage = ref('')
const lastAnswerMode = ref('')
const lastConfidence = ref(0)
const lastSources = ref<string[]>([])

const exampleQueries = [
  'Python 中的 GIL 是什么？',
  '帮我批改这次练习',
  '帮我看看简历有什么问题',
  '我想模拟一次面试',
  '帮我规划一下学习节奏',
]

const answerModeTagType = computed(() => {
  if (lastAnswerMode.value === 'rag') return 'success'
  if (lastAnswerMode.value === 'general') return 'warning'
  return 'info'
})

const answerModeLabel = computed(() => {
  const map: Record<string, string> = {
    rag: `RAG ${lastConfidence.value}%`,
    general: '通用回答',
    llm_direct: 'LLM直答',
  }
  return map[lastAnswerMode.value] ?? lastAnswerMode.value
})

function sendExample(q: string) {
  inputText.value = q
  sendMessage()
}

function handleKeydown(e: KeyboardEvent) {
  if (e.isComposing) return
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendMessage()
  }
}

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || isStreaming.value) return

  inputText.value = ''
  messages.value.push({ role: 'user', content: text })
  await scrollToBottom()

  isStreaming.value = true
  streamingText.value = ''
  streamingRouting.value = null
  progressStage.value = ''
  lastAnswerMode.value = ''
  lastSources.value = []

  let pendingRouting: RoutingDecision | null = null
  let pendingGuidance: GuidanceInfo | null = null
  let pendingPipelinePlan: PipelinePlan | null = null

  try {
    const apiBase = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000'
    const resp = await fetch(`${apiBase}/api/v1/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${auth.token}`,
      },
      body: JSON.stringify({
        session_id: sessionId.value,
        message: text,
      }),
    })

    if (resp.status === 401) {
      localStorage.removeItem('learnmate-token')
      localStorage.removeItem('learnmate-user')
      router.push('/login')
      return
    }
    if (!resp.ok || !resp.body) throw new Error(`HTTP ${resp.status}`)

    const reader = resp.body.getReader()
    const decoder = new TextDecoder()
    let buf = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buf += decoder.decode(value, { stream: true })
      const lines = buf.split('\n')
      buf = lines.pop() ?? ''

      for (const line of lines) {
        if (!line.startsWith('data:')) continue
        const raw = line.slice(5).trim()
        if (!raw) continue

        try {
          const evt = JSON.parse(raw)

          if (evt.type === 'routing_decision') {
            pendingRouting = {
              agent_type:     evt.agent_type,
              agent_display:  evt.agent_display,
              confidence:     evt.confidence,
              reason:         evt.reason,
              execution_mode: evt.execution_mode,
            }
            // 立刻显示路由卡片（流式气泡上方）
            streamingRouting.value = pendingRouting
            await scrollToBottom()

          } else if (evt.type === 'progress') {
            progressStage.value = evt.stage

          } else if (evt.type === 'token') {
            progressStage.value = ''
            streamingText.value += evt.content
            await scrollToBottom()

          } else if (evt.type === 'guidance') {
            pendingGuidance = {
              message:      evt.message,
              action_label: evt.action_label ?? '',
              action_url:   evt.action_url ?? '',
            }

          } else if (evt.type === 'pipeline_plan') {
            pendingPipelinePlan = {
              title: evt.title,
              intro: evt.intro,
              steps: evt.steps ?? [],
            }
            await scrollToBottom()

          } else if (evt.type === 'meta') {
            lastAnswerMode.value = evt.answer_mode ?? ''
            lastConfidence.value = Math.round((evt.confidence ?? 0) * 100)
            lastSources.value    = evt.sources ?? []

          } else if (evt.type === 'error') {
            throw new Error(evt.message ?? 'SSE error')
          }
        } catch {
          // 忽略非 JSON 行
        }
      }
    }

    // 流结束：将流式内容固化为消息
    if (pendingPipelinePlan) {
      messages.value.push({
        role:            'assistant',
        content:         '',
        routingDecision: pendingRouting ?? undefined,
        pipelinePlan:    pendingPipelinePlan,
      })
    } else if (pendingGuidance) {
      messages.value.push({
        role:            'assistant',
        content:         pendingGuidance.message,
        routingDecision: pendingRouting ?? undefined,
        guidance:        pendingGuidance,
      })
    } else if (streamingText.value) {
      messages.value.push({
        role:            'assistant',
        content:         streamingText.value,
        sources:         lastSources.value,
        routingDecision: pendingRouting ?? undefined,
      })
    }

  } catch (err) {
    ElMessage.error('请求失败，请重试')
    console.error('[UnifiedChat SSE]', err)
  } finally {
    isStreaming.value = false
    streamingText.value = ''
    streamingRouting.value = null
    progressStage.value = ''
    await scrollToBottom()
  }
}

async function scrollToBottom() {
  await nextTick()
  if (messagesEl.value) {
    messagesEl.value.scrollTop = messagesEl.value.scrollHeight
  }
}
</script>

<style scoped>
.chat-page {
  display: flex;
  height: calc(100vh - var(--header-h) - 52px);
  max-width: var(--content-max);
  margin: 0 auto;
}
.chat-panel {
  flex: 1;
  min-width: 0;
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--r-lg);
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.chat-header-hint {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 11px 20px;
  font-size: 12.5px;
  color: var(--text-3);
  border-bottom: 1px solid var(--border);
  background: var(--bg-subtle);
  flex-shrink: 0;
}
.chat-header-hint__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #22c55e;
  box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.15);
  flex-shrink: 0;
}
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px 22px;
  scroll-behavior: smooth;
}

/* 空状态 */
.chat-empty {
  max-width: 560px;
  margin: 8vh auto 0;
  text-align: center;
}
.chat-empty__mark {
  width: 52px;
  height: 52px;
  margin: 0 auto 16px;
  border-radius: 15px;
  display: grid;
  place-items: center;
  font-size: 24px;
  color: #fff;
  background: var(--grad-brand);
  box-shadow: var(--shadow-brand);
}
.chat-empty h3 {
  margin: 0 0 8px;
  font-size: 19px;
  font-weight: 660;
  letter-spacing: -0.02em;
}
.chat-empty p {
  margin: 0 0 20px;
  font-size: 13.5px;
  line-height: 1.7;
  color: var(--text-3);
}
.chat-empty__chips {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
}
.chat-empty__chip {
  padding: 7px 13px;
  font-size: 12.5px;
  font-family: inherit;
  color: var(--text-2);
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--r-pill);
  cursor: pointer;
  transition: all 0.18s var(--ease);
}
.chat-empty__chip:hover {
  color: var(--brand-700);
  border-color: var(--brand-300);
  background: var(--brand-50);
  transform: translateY(-1px);
}
.chat-input-area {
  border-top: 1px solid var(--border);
  padding: 14px 16px 12px;
  background: var(--bg-surface);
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
  justify-content: flex-end;
  align-items: center;
  gap: 10px;
  margin-top: 10px;
}
.input-hint {
  margin-right: auto;
  font-size: 11.5px;
  color: var(--text-3);
}
.thinking, .progress-hint {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 0;
  font-size: 13px;
  color: var(--text-3);
}
.dot {
  width: 7px; height: 7px;
  border-radius: 50%;
  background: var(--brand-300);
  animation: bounce 1.2s infinite ease-in-out;
}
.dot:nth-child(2) { animation-delay: 0.2s; }
.dot:nth-child(3) { animation-delay: 0.4s; }
@keyframes bounce {
  0%, 80%, 100% { transform: scale(0.7); opacity: 0.4; }
  40%            { transform: scale(1.1); opacity: 1; }
}
</style>
