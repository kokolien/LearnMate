<template>
  <div class="login-page">
    <!-- 背景光斑，制造纵深 -->
    <div class="glow glow--a" aria-hidden="true" />
    <div class="glow glow--b" aria-hidden="true" />

    <div class="login-shell">
      <!-- 左侧品牌叙事 -->
      <section class="login-hero">
        <BrandLogo tone="dark" tagline="AI 学习助手" />
        <h1 class="hero-title">
          把零散的知识，<br />变成可复用的能力
        </h1>
        <p class="hero-sub">
          统一入口的智能助手，围绕知识问答、简历诊断与面试模拟，
          为你的学习路径提供即时反馈。
        </p>
        <ul class="hero-points">
          <li v-for="p in points" :key="p.title">
            <span class="hero-points__icon"><el-icon><component :is="p.icon" /></el-icon></span>
            <span>
              <b>{{ p.title }}</b>
              <em>{{ p.desc }}</em>
            </span>
          </li>
        </ul>
      </section>

      <!-- 右侧登录卡 -->
      <section class="login-card">
        <header class="login-card__head">
          <h2>登录</h2>
          <p>使用你的账号继续学习</p>
        </header>

        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-position="top"
          @submit.prevent="handleLogin"
        >
          <el-form-item label="用户名" prop="username">
            <el-input
              v-model="form.username"
              placeholder="请输入用户名"
              size="large"
              :prefix-icon="User"
              autocomplete="username"
            />
          </el-form-item>
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="请输入密码"
              size="large"
              :prefix-icon="Lock"
              show-password
              autocomplete="current-password"
              @keyup.enter="handleLogin"
            />
          </el-form-item>

          <el-button
            type="primary"
            size="large"
            class="login-submit"
            :loading="loading"
            @click="handleLogin"
          >
            {{ loading ? '正在登录…' : '登录' }}
          </el-button>
        </el-form>

        <p class="login-tip">账号由管理员分配，若无法登录请联系管理员重置密码。</p>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { User, Lock, ChatDotRound, DocumentChecked, Microphone } from '@element-plus/icons-vue'
import { authApi } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'
import BrandLogo from '@/components/layout/BrandLogo.vue'

const router = useRouter()
const auth = useAuthStore()

const points = [
  { icon: ChatDotRound, title: '知识问答', desc: '混合检索 + 精排，回答带来源' },
  { icon: DocumentChecked, title: '简历诊断', desc: '六维度评审，问题可定位' },
  { icon: Microphone, title: '面试模拟', desc: '原理追问与项目深挖' },
]

const formRef = ref<FormInstance>()
const loading = ref(false)
const form = reactive({ username: '', password: '' })

const rules: FormRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function handleLogin() {
  await formRef.value?.validate()
  loading.value = true
  try {
    const { data } = await authApi.login({
      username: form.username,
      password: form.password,
    })
    auth.login(data.access_token, {
      userId: data.user_id,
      role: data.role as 'student' | 'teacher' | 'admin',
      tenantId: '',
      username: form.username,
    })
    router.push('/dashboard')
  } catch {
    ElMessage.error('用户名或密码错误，请确认后重试')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  position: relative;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 24px;
  overflow: hidden;
  background: radial-gradient(1200px 600px at 15% 0%, #1e1b4b 0%, #0b1020 55%, #080b16 100%);
}

/* 背景光斑 */
.glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(90px);
  pointer-events: none;
}
.glow--a {
  width: 520px; height: 520px;
  top: -180px; left: -120px;
  background: rgba(99, 102, 241, 0.34);
}
.glow--b {
  width: 460px; height: 460px;
  bottom: -200px; right: -100px;
  background: rgba(124, 58, 237, 0.26);
}

.login-shell {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 940px;
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  gap: 56px;
  align-items: center;
}

/* ── 左侧 ───────────────────────────────────────────────────────── */
.login-hero { color: #fff; }
.hero-title {
  margin: 34px 0 14px;
  font-size: 34px;
  line-height: 1.34;
  font-weight: 680;
  letter-spacing: -0.02em;
  color: #fff;
}
.hero-sub {
  margin: 0;
  font-size: 14px;
  line-height: 1.8;
  color: rgba(255, 255, 255, 0.62);
  max-width: 400px;
}
.hero-points {
  list-style: none;
  margin: 30px 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.hero-points li {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}
.hero-points__icon {
  width: 30px;
  height: 30px;
  border-radius: 9px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  font-size: 15px;
  color: #c7d2fe;
  background: rgba(99, 102, 241, 0.18);
  border: 1px solid rgba(129, 140, 248, 0.28);
}
.hero-points b {
  display: block;
  font-size: 13.5px;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.92);
}
.hero-points em {
  display: block;
  margin-top: 2px;
  font-style: normal;
  font-size: 12.5px;
  color: rgba(255, 255, 255, 0.45);
}

/* ── 右侧卡片 ───────────────────────────────────────────────────── */
.login-card {
  padding: 34px 32px 28px;
  border-radius: var(--r-xl);
  background: rgba(255, 255, 255, 0.97);
  border: 1px solid rgba(255, 255, 255, 0.5);
  box-shadow: 0 24px 64px rgba(6, 10, 25, 0.45), 0 2px 8px rgba(6, 10, 25, 0.2);
  backdrop-filter: blur(10px);
}
.login-card__head { margin-bottom: 22px; }
.login-card__head h2 {
  margin: 0 0 6px;
  font-size: 21px;
  font-weight: 680;
  letter-spacing: -0.02em;
}
.login-card__head p {
  margin: 0;
  font-size: 13px;
  color: var(--text-3);
}

.login-card :deep(.el-form-item__label) {
  font-size: 12.5px;
  font-weight: 550;
  color: var(--text-2);
  padding-bottom: 6px;
}
.login-card :deep(.el-input__wrapper) {
  padding: 4px 12px;
  background: var(--bg-subtle);
}

.login-submit {
  width: 100%;
  margin-top: 6px;
  height: 44px;
  font-size: 14.5px;
  border-radius: 10px;
  box-shadow: var(--shadow-brand);
}

.login-tip {
  margin: 18px 0 0;
  text-align: center;
  font-size: 11.5px;
  line-height: 1.6;
  color: var(--text-3);
}

/* ── 响应式 ─────────────────────────────────────────────────────── */
@media (max-width: 880px) {
  .login-shell {
    grid-template-columns: 1fr;
    max-width: 420px;
    gap: 28px;
  }
  .login-hero { display: none; }
}
</style>
