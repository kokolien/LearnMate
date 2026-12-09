<template>
  <el-container class="app-layout">
    <el-aside width="232px" class="sidebar-aside">
      <Sidebar />
    </el-aside>

    <el-container direction="vertical" class="app-body">
      <el-header class="app-header">
        <div class="header-left">
          <h1 class="header-title">{{ pageTitle }}</h1>
        </div>

        <div class="header-right">
          <el-dropdown trigger="click" @command="handleCommand">
            <button class="user-chip" type="button">
              <span class="user-chip__avatar">{{ initial }}</span>
              <span class="user-chip__meta">
                <span class="user-chip__name">{{ auth.user?.username ?? auth.user?.userId }}</span>
                <span class="user-chip__role">{{ roleLabel }}</span>
              </span>
              <el-icon class="user-chip__caret"><ArrowDown /></el-icon>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="logout">
                  <el-icon><SwitchButton /></el-icon>退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 路由懒加载进度条：点击菜单项后立即可见，消除"没反应"假象 -->
      <div class="nav-progress-bar" :class="{ active: navigating }" />

      <el-main class="app-main">
        <!-- keep-alive 仅保留 QAChatView 状态，导航离开时冻结而非销毁，
             保证会话列表和消息记录在切换功能后完整保留。
             routerViewKey 变化（错误恢复）时会销毁缓存，这是可接受的折中。 -->
        <router-view v-slot="{ Component }" :key="routerViewKey">
          <keep-alive :include="['QAChatView']">
            <component :is="Component" />
          </keep-alive>
        </router-view>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed, ref, onErrorCaptured } from 'vue'
import { ArrowDown, SwitchButton } from '@element-plus/icons-vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import Sidebar from './Sidebar.vue'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const pageTitle = computed(() => (route.meta?.title as string) ?? '工作台')

const roleLabel = computed(() => {
  const r = auth.user?.role
  if (r === 'admin') return '管理员'
  if (r === 'teacher') return '管理端'
  return '学习者'
})

const initial = computed(() => {
  const name = auth.user?.username ?? auth.user?.userId ?? '?'
  return name.charAt(0).toUpperCase()
})

// 路由切换期间（含懒加载 JS chunk 下载）显示顶部进度条
const navigating = ref(false)
router.beforeEach(() => { navigating.value = true })
router.afterEach(() => { navigating.value = false })

// 错误边界：捕获 RouterView 及所有子组件的渲染崩溃。
// 当 RouterView 的 componentUpdateFn 因 DOM 状态异常（el = null）抛出时，
// 通过更换 key 强制 RouterView 重新挂载，使其渲染当前正确路由，避免页面永久卡死。
const routerViewKey = ref(0)
let lastRecoveryAt = 0
onErrorCaptured((_err, _instance, _info) => {
  const now = Date.now()
  // 500ms 冷却，防止同一错误循环触发
  if (now - lastRecoveryAt > 500) {
    lastRecoveryAt = now
    routerViewKey.value++
  }
  return false // 阻止错误继续向上冒泡
})

function handleCommand(cmd: string) {
  if (cmd === 'logout') {
    auth.logout()
    router.push('/login')
  }
}
</script>

<style scoped>
.app-layout {
  height: 100vh;
  background: var(--bg-page);
}

.sidebar-aside {
  overflow: hidden;
  transition: width 0.2s var(--ease);
}

.app-body { min-width: 0; }

/* ── 顶栏 ───────────────────────────────────────────────────────── */
.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  height: var(--header-h);
  padding: 0 26px;
  background: rgba(255, 255, 255, 0.86);
  backdrop-filter: saturate(180%) blur(12px);
  border-bottom: 1px solid var(--border);
  position: relative;
  z-index: 10;
}
.header-title {
  margin: 0;
  font-size: 15px;
  font-weight: 620;
  letter-spacing: -0.01em;
  color: var(--text-1);
}

/* ── 用户胶囊 ───────────────────────────────────────────────────── */
.user-chip {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 5px 10px 5px 6px;
  border: 1px solid transparent;
  border-radius: var(--r-pill);
  background: transparent;
  cursor: pointer;
  font-family: inherit;
  transition: background-color 0.18s var(--ease), border-color 0.18s var(--ease);
}
.user-chip:hover {
  background: var(--bg-subtle);
  border-color: var(--border);
}
.user-chip__avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 12px;
  font-weight: 650;
  color: #fff;
  background: var(--grad-brand);
  flex-shrink: 0;
}
.user-chip__meta {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  line-height: 1.2;
}
.user-chip__name {
  font-size: 12.5px;
  font-weight: 550;
  color: var(--text-1);
  max-width: 130px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.user-chip__role {
  font-size: 10.5px;
  color: var(--text-3);
}
.user-chip__caret {
  font-size: 11px;
  color: var(--text-3);
  margin-left: 2px;
}

/* ── 路由进度条 ─────────────────────────────────────────────────── */
.nav-progress-bar {
  height: 2px;
  background: transparent;
  overflow: hidden;
  flex-shrink: 0;
}
.nav-progress-bar.active { background: var(--brand-50); }
.nav-progress-bar.active::after {
  content: "";
  display: block;
  height: 100%;
  width: 40%;
  background: var(--grad-brand);
  animation: nav-scan 0.9s ease-in-out infinite;
}
@keyframes nav-scan {
  0%   { transform: translateX(-100%); }
  100% { transform: translateX(350%); }
}

/* ── 内容区 ─────────────────────────────────────────────────────── */
.app-main {
  background: var(--bg-page);
  overflow-y: auto;
  padding: 26px;
}
</style>
