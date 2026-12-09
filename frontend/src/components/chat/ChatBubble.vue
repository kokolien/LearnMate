<template>
  <div class="chat-bubble" :class="role">
    <div class="avatar" :class="{ 'avatar--brand': role === 'assistant' }">
      <el-icon v-if="role === 'assistant'"><MagicStick /></el-icon>
      <span v-else class="avatar__initial">{{ initial }}</span>
    </div>

    <div class="bubble-body">
      <div class="bubble-content">
        <slot />
      </div>

      <div v-if="role === 'assistant' && sources?.length" class="sources">
        <el-collapse>
          <el-collapse-item :title="`参考来源 · ${sources.length}`" name="sources">
            <ul>
              <li v-for="(src, i) in sources" :key="i">{{ src }}</li>
            </ul>
          </el-collapse-item>
        </el-collapse>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { MagicStick } from '@element-plus/icons-vue'

const props = withDefaults(
  defineProps<{
    role: 'user' | 'assistant'
    sources?: string[]
    initial?: string
  }>(),
  { initial: '我' }
)

const initial = computed(() => props.initial?.charAt(0)?.toUpperCase() || '我')
</script>

<style scoped>
.chat-bubble {
  display: flex;
  gap: 10px;
  margin-bottom: 18px;
  animation: bubble-in 0.28s var(--ease) both;
}
.chat-bubble.user { flex-direction: row-reverse; }

@keyframes bubble-in {
  from { opacity: 0; transform: translateY(6px); }
  to   { opacity: 1; transform: none; }
}

.avatar {
  width: 32px;
  height: 32px;
  border-radius: 10px;
  flex-shrink: 0;
  display: grid;
  place-items: center;
  font-size: 13px;
  font-weight: 600;
  color: #fff;
  background: linear-gradient(135deg, #94a3b8, #64748b);
  box-shadow: var(--shadow-xs);
}
.avatar--brand {
  background: var(--grad-brand);
  font-size: 16px;
  box-shadow: 0 3px 10px rgba(79, 70, 229, 0.28);
}

.bubble-body {
  max-width: 78%;
  min-width: 0;
}
.bubble-content {
  padding: 12px 16px;
  border-radius: 14px;
  font-size: 14px;
  line-height: 1.7;
  word-break: break-word;
}
.user .bubble-content {
  background: var(--brand-600);
  color: #fff;
  border-bottom-right-radius: 5px;
  box-shadow: 0 2px 10px rgba(79, 70, 229, 0.22);
}
.assistant .bubble-content {
  background: var(--bg-surface);
  border: 1px solid var(--border);
  border-bottom-left-radius: 5px;
  box-shadow: var(--shadow-xs);
}

/* 来源折叠 */
.sources {
  margin-top: 8px;
  padding: 0 4px;
  font-size: 12px;
}
.sources :deep(.el-collapse) { border: none; }
.sources :deep(.el-collapse-item__header) {
  height: 28px;
  line-height: 28px;
  border-bottom: none;
  font-size: 12px;
  color: var(--text-3);
  background: transparent;
  padding-left: 2px;
}
.sources :deep(.el-collapse-item__wrap) {
  border-bottom: none;
  background: transparent;
}
.sources :deep(.el-collapse-item__content) { padding-bottom: 4px; }
.sources ul {
  margin: 0;
  padding-left: 16px;
  color: var(--text-2);
  line-height: 1.7;
}
</style>
