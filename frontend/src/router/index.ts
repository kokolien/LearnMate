import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { public: true },
    },
    {
      path: '/',
      component: () => import('@/components/layout/AppLayout.vue'),
      meta: { requiresAuth: true },
      children: [
        {
          path: '',
          redirect: '/dashboard',
        },
        {
          path: 'dashboard',
          name: 'dashboard',
          meta: { title: '工作台' },
          component: () => import('@/views/DashboardView.vue'),
        },
        // AI 助手（统一入口）
        {
          path: 'chat',
          name: 'chat',
          meta: { title: 'AI 助手' },
          component: () => import('@/views/UnifiedChatView.vue'),
        },
        // QA 问答
        {
          path: 'qa',
          name: 'qa',
          meta: { title: '知识问答' },
          component: () => import('@/views/qa/QAChatView.vue'),
        },
        // 练习批改
        {
          path: 'exam',
          name: 'exam',
          meta: { title: '练习批改' },
          component: () => import('@/views/exam/ExamSubmitView.vue'),
        },
        {
          path: 'exam/:submissionId',
          name: 'exam-result',
          meta: { title: '批改结果' },
          component: () => import('@/views/exam/ExamResultView.vue'),
        },
        // 简历诊断
        {
          path: 'resume',
          name: 'resume',
          meta: { title: '简历诊断' },
          component: () => import('@/views/resume/ResumeUploadView.vue'),
        },
        {
          path: 'resume/:reviewId',
          name: 'resume-report',
          meta: { title: '诊断报告' },
          component: () => import('@/views/resume/ResumeReportView.vue'),
        },
        // 模拟面试
        {
          path: 'interview',
          name: 'interview',
          meta: { title: '面试模拟' },
          component: () => import('@/views/interview/InterviewSetupView.vue'),
        },
        {
          path: 'interview/:sessionId',
          name: 'interview-chat',
          meta: { title: '面试进行中' },
          component: () => import('@/views/interview/InterviewChatView.vue'),
        },
        // 管理端（需要 teacher/admin 角色）
        {
          path: 'teacher/exam-review',
          name: 'teacher-exam-review',
          meta: { title: '批改复核', requiresTeacher: true },
          component: () => import('@/views/teacher/ExamReviewView.vue'),
        },
        {
          path: 'teacher/knowledge-pending',
          name: 'teacher-knowledge-pending',
          meta: { title: '知识待补充', requiresTeacher: true },
          component: () => import('@/views/teacher/KnowledgePendingView.vue'),
        },
      ],
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/dashboard',
    },
  ],
})

router.beforeEach((to, _from, next) => {
  const auth = useAuthStore()

  if (to.meta.public) {
    if (auth.isLoggedIn && to.name === 'login') return next('/dashboard')
    return next()
  }

  if (!auth.isLoggedIn) return next('/login')

  if (to.meta.requiresTeacher && !auth.isTeacher) return next('/dashboard')

  next()
})

export default router
