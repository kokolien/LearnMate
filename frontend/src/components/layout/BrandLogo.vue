<template>
  <div class="brand" :class="[`brand--${tone}`, { 'brand--compact': compact }]">
    <span class="brand__mark" aria-hidden="true">
      <svg viewBox="0 0 64 64" width="100%" height="100%">
        <path
          d="M20 24.5c0-1.4 1.1-2.5 2.5-2.5h6.2c2.1 0 3.9 1 4.8 2.6.9-1.6 2.7-2.6 4.8-2.6h5.2c1.4 0 2.5 1.1 2.5 2.5v15c0 1.4-1.1 2.5-2.5 2.5h-5.8c-2.4 0-3.4 1-4.2 2-.8-1-1.8-2-4.2-2h-6.8c-1.4 0-2.5-1.1-2.5-2.5v-15z"
          fill="none" stroke="currentColor" stroke-width="4" stroke-linejoin="round"
        />
        <path d="M33.5 27v13" stroke="currentColor" stroke-width="4" stroke-linecap="round" />
      </svg>
    </span>
    <span v-if="!compact" class="brand__text">
      <span class="brand__name">LearnMate</span>
      <span class="brand__tag">{{ tagline }}</span>
    </span>
  </div>
</template>

<script setup lang="ts">
withDefaults(
  defineProps<{
    tone?: 'dark' | 'light'
    compact?: boolean
    tagline?: string
  }>(),
  {
    tone: 'dark',
    compact: false,
    tagline: 'AI 学习助手',
  }
)
</script>

<style scoped>
.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.brand__mark {
  width: 30px;
  height: 30px;
  border-radius: 9px;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  padding: 5px;
  background: var(--grad-brand);
  color: #fff;
  box-shadow: 0 4px 12px rgba(79, 70, 229, 0.28);
}
.brand__text {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
  min-width: 0;
}
.brand__name {
  font-size: 15px;
  font-weight: 700;
  letter-spacing: -0.02em;
}
.brand__tag {
  font-size: 10.5px;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  opacity: 0.55;
}

.brand--dark { color: #fff; }
.brand--light { color: var(--text-1); }
.brand--light .brand__mark { box-shadow: 0 4px 12px rgba(79, 70, 229, 0.24); }
</style>
