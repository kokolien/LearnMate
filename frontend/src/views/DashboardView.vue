<template>
  <div class="page dashboard">
    <header class="page-head">
      <div class="page-head__main">
        <h2 class="page-head__title">{{ greeting }}，{{ displayName }}</h2>
        <p class="page-head__sub">{{ today }} · 从下面挑一个方向继续推进</p>
      </div>
    </header>

    <!-- AI 助手入口 -->
    <section class="hero-card" @click="router.push('/chat')">
      <div class="hero-card__glow" aria-hidden="true" />
      <div class="hero-card__body">
        <div class="hero-card__left">
          <span class="hero-card__badge">
            <el-icon><MagicStick /></el-icon>
            统一入口
          </span>
          <h3>一次描述，交给对的那个助手</h3>
          <p>
            直接用自然语言说明需求，系统会识别意图并路由到最合适的处理流程，
            多个步骤之间可以连续追问。
          </p>
          <el-button type="primary" class="hero-card__btn" @click.stop="router.push('/chat')">
            立即体验
            <el-icon class="el-icon--right"><Right /></el-icon>
          </el-button>
        </div>
        <div class="hero-card__art" aria-hidden="true">
          <span class="node"><el-icon><ChatLineRound /></el-icon></span>
          <span class="link" />
          <span class="node node--alt"><el-icon><Cpu /></el-icon></span>
          <span class="link" />
          <span class="node"><el-icon><Finished /></el-icon></span>
        </div>
      </div>
    </section>

    <!-- 功能入口 -->
    <section class="feature-grid">
      <article
        v-for="card in featureCards"
        :key="card.route"
        class="feature-card"
        @click="router.push(card.route)"
      >
        <span class="feature-card__icon" :style="{ background: card.tint, color: card.color }">
          <el-icon><component :is="card.icon" /></el-icon>
        </span>
        <h4>{{ card.title }}</h4>
        <p>{{ card.desc }}</p>
        <span class="feature-card__cta">
          {{ card.action }}
          <el-icon><Right /></el-icon>
        </span>
      </article>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import {
  ChatDotRound, Document, Postcard, Microphone,
  MagicStick, Right, ChatLineRound, Cpu, Finished,
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()

const displayName = computed(() => auth.user?.username ?? auth.user?.userId ?? '同学')

const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 6) return '夜深了'
  if (h < 11) return '早上好'
  if (h < 14) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

const today = computed(() =>
  new Intl.DateTimeFormat('zh-CN', { month: 'long', day: 'numeric', weekday: 'long' }).format(new Date())
)

const featureCards = [
  {
    icon: ChatDotRound,
    title: '知识问答',
    desc: '基于学习知识库的即时答疑，多轮追问不丢上下文',
    action: '开始问答',
    route: '/qa',
    tint: 'rgba(79, 70, 229, 0.10)',
    color: '#4f46e5',
  },
  {
    icon: Document,
    title: '练习批改',
    desc: '自动批改与薄弱点分析，结果可人工复核后发布',
    action: '提交练习',
    route: '/exam',
    tint: 'rgba(14, 165, 233, 0.12)',
    color: '#0284c7',
  },
  {
    icon: Postcard,
    title: '简历诊断',
    desc: '六维度评审，逐条给出可定位到原文的修改建议',
    action: '上传简历',
    route: '/resume',
    tint: 'rgba(22, 163, 74, 0.12)',
    color: '#15803d',
  },
  {
    icon: Microphone,
    title: '面试模拟',
    desc: '原理追问与项目深挖双轨考察，输出结构化反馈',
    action: '开始模拟',
    route: '/interview',
    tint: 'rgba(217, 119, 6, 0.12)',
    color: '#b45309',
  },
]
</script>

<style scoped>
.dashboard { gap: 22px; }

/* ── 主推卡片 ───────────────────────────────────────────────────── */
.hero-card {
  position: relative;
  overflow: hidden;
  cursor: pointer;
  border-radius: var(--r-xl);
  padding: 30px 32px;
  background: linear-gradient(120deg, #1e1b4b 0%, #312e81 45%, #4338ca 100%);
  box-shadow: var(--shadow-md);
  transition: transform 0.25s var(--ease), box-shadow 0.25s var(--ease);
}
.hero-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-lg);
}
.hero-card__glow {
  position: absolute;
  width: 420px; height: 420px;
  right: -110px; top: -180px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(129, 140, 248, 0.55), transparent 62%);
  pointer-events: none;
}
.hero-card__body {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 28px;
}
.hero-card__left { max-width: 560px; color: #fff; }
.hero-card__badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: var(--r-pill);
  font-size: 11.5px;
  font-weight: 550;
  color: #c7d2fe;
  background: rgba(255, 255, 255, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.16);
}
.hero-card h3 {
  margin: 14px 0 8px;
  font-size: 22px;
  font-weight: 680;
  letter-spacing: -0.02em;
  color: #fff;
}
.hero-card p {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.75;
  color: rgba(255, 255, 255, 0.66);
}
.hero-card__btn {
  margin-top: 20px;
  background: #fff;
  border-color: #fff;
  color: var(--brand-700);
  font-weight: 600;
  height: 38px;
  padding: 0 18px;
}
.hero-card__btn:hover {
  background: #eef2ff;
  border-color: #eef2ff;
  color: var(--brand-800);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.18);
}

/* 右侧示意图 */
.hero-card__art {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
  padding-right: 8px;
}
.hero-card__art .node {
  width: 44px;
  height: 44px;
  border-radius: 13px;
  display: grid;
  place-items: center;
  font-size: 18px;
  color: #e0e7ff;
  background: rgba(255, 255, 255, 0.10);
  border: 1px solid rgba(255, 255, 255, 0.18);
  backdrop-filter: blur(4px);
}
.hero-card__art .node--alt {
  color: #fff;
  background: rgba(255, 255, 255, 0.20);
}
.hero-card__art .link {
  width: 22px;
  height: 1px;
  background: linear-gradient(90deg, rgba(255, 255, 255, 0.35), rgba(255, 255, 255, 0.1));
}

/* ── 功能卡片 ───────────────────────────────────────────────────── */
.feature-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}
.feature-card {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-radius: var(--r-lg);
  padding: 20px;
  cursor: pointer;
  box-shadow: var(--shadow-xs);
  transition: transform 0.22s var(--ease), box-shadow 0.22s var(--ease),
              border-color 0.22s var(--ease);
}
.feature-card:hover {
  transform: translateY(-3px);
  box-shadow: var(--shadow-md);
  border-color: var(--brand-200);
}
.feature-card__icon {
  width: 38px;
  height: 38px;
  border-radius: 11px;
  display: grid;
  place-items: center;
  font-size: 19px;
}
.feature-card h4 {
  margin: 14px 0 6px;
  font-size: 15px;
  font-weight: 620;
  letter-spacing: -0.01em;
}
.feature-card p {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.7;
  color: var(--text-3);
  min-height: 42px;
}
.feature-card__cta {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-top: 14px;
  font-size: 12.5px;
  font-weight: 550;
  color: var(--brand-600);
}
.feature-card:hover .feature-card__cta { gap: 7px; }

@media (max-width: 1180px) {
  .feature-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .hero-card__art { display: none; }
}
@media (max-width: 640px) {
  .feature-grid { grid-template-columns: 1fr; }
  .hero-card { padding: 24px 22px; }
}
</style>
