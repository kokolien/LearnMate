<template>
  <aside class="sidebar">
    <div class="sidebar__head">
      <RouterLink to="/dashboard" class="sidebar__brand">
        <BrandLogo tone="dark" tagline="AI 学习助手" />
      </RouterLink>
    </div>

    <nav class="nav">
      <p class="nav__group">概览</p>
      <RouterLink
        v-for="item in primaryNav"
        :key="item.to"
        :to="item.to"
        class="nav__item"
        :class="{ 'is-active': isActive(item.to) }"
      >
        <span class="nav__icon"><el-icon><component :is="item.icon" /></el-icon></span>
        <span class="nav__label">{{ item.label }}</span>
      </RouterLink>

      <template v-if="auth.isTeacher">
        <p class="nav__group nav__group--spaced">管理</p>
        <RouterLink
          v-for="item in manageNav"
          :key="item.to"
          :to="item.to"
          class="nav__item"
          :class="{ 'is-active': isActive(item.to) }"
        >
          <span class="nav__icon"><el-icon><component :is="item.icon" /></el-icon></span>
          <span class="nav__label">{{ item.label }}</span>
        </RouterLink>
      </template>
    </nav>

    <div class="sidebar__foot">
      <span class="sidebar__dot" />
      <span>服务运行中</span>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'
import {
  House, ChatDotRound, Document, Postcard,
  Microphone, EditPen, Collection,
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import BrandLogo from './BrandLogo.vue'

const auth = useAuthStore()
const route = useRoute()

const primaryNav = [
  { to: '/dashboard', label: '工作台', icon: House },
  { to: '/qa',        label: '知识问答', icon: ChatDotRound },
  { to: '/exam',      label: '练习批改', icon: Document },
  { to: '/resume',    label: '简历诊断', icon: Postcard },
  { to: '/interview', label: '面试模拟', icon: Microphone },
]

const manageNav = [
  { to: '/teacher/exam-review',       label: '批改复核', icon: EditPen },
  { to: '/teacher/knowledge-pending', label: '知识待补充', icon: Collection },
]

// 仅用于子路由高亮（纯视觉反馈，不参与导航逻辑）
function isActive(prefix: string) {
  return route.path === prefix || route.path.startsWith(prefix + '/')
}
</script>

<style scoped>
.sidebar {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: linear-gradient(180deg, #131a2b 0%, #0d1322 60%, #0b1020 100%);
  border-right: 1px solid rgba(255, 255, 255, 0.06);
}

/* 顶部品牌区 */
.sidebar__head {
  height: var(--header-h);
  display: flex;
  align-items: center;
  padding: 0 18px;
  flex-shrink: 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.07);
}
.sidebar__brand { display: block; text-decoration: none; }

/* 导航 */
.nav {
  flex: 1;
  overflow-y: auto;
  padding: 14px 12px 8px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav__group {
  margin: 4px 0 8px;
  padding-left: 12px;
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: rgba(255, 255, 255, 0.32);
}
.nav__group--spaced { margin-top: 18px; }

.nav__item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border-radius: 9px;
  color: rgba(255, 255, 255, 0.62);
  font-size: 13.5px;
  font-weight: 500;
  text-decoration: none;
  cursor: pointer;
  user-select: none;
  transition: background-color 0.18s var(--ease), color 0.18s var(--ease);
}
.nav__item:hover {
  background: rgba(255, 255, 255, 0.06);
  color: #fff;
}

.nav__icon {
  width: 26px;
  height: 26px;
  border-radius: 7px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  background: rgba(255, 255, 255, 0.06);
  color: inherit;
  transition: background-color 0.18s var(--ease), color 0.18s var(--ease);
}
.nav__icon .el-icon { font-size: 15px; }

.nav__label {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 激活态：柔和底 + 左侧指示条 */
.nav__item.is-active {
  background: rgba(99, 102, 241, 0.18);
  color: #fff;
}
.nav__item.is-active::before {
  content: "";
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  width: 3px;
  height: 16px;
  border-radius: 0 3px 3px 0;
  background: var(--brand-400);
}
.nav__item.is-active .nav__icon {
  background: rgba(99, 102, 241, 0.9);
  color: #fff;
  box-shadow: 0 2px 8px rgba(79, 70, 229, 0.35);
}

/* 底部状态 */
.sidebar__foot {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 12px 20px 16px;
  font-size: 11.5px;
  color: rgba(255, 255, 255, 0.35);
}
.sidebar__dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #22c55e;
  box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.16);
}
</style>
