<template>
  <div class="md-body" v-html="rendered" />
</template>

<script setup lang="ts">
import { computed } from 'vue'
import MarkdownIt from 'markdown-it'
import hljs from 'highlight.js'

const props = defineProps<{ content: string }>()

const md: MarkdownIt = new MarkdownIt({
  html: false,
  linkify: true,
  typographer: true,
  highlight(str: string, lang: string): string {
    if (lang && hljs.getLanguage(lang)) {
      try {
        return (
          '<pre class="hljs"><code>' +
          hljs.highlight(str, { language: lang, ignoreIllegals: true }).value +
          '</code></pre>'
        )
      } catch { /* ignore */ }
    }
    return '<pre class="hljs"><code>' + md.utils.escapeHtml(str) + '</code></pre>'
  },
})

const rendered = computed(() => md.render(props.content))
</script>

<!-- 正文样式统一由 styles/theme.css 的 .md-body 提供，此处只处理代码块的溢出 -->
<style scoped>
.md-body :deep(pre.hljs) { tab-size: 2; }
.md-body :deep(pre.hljs code) { white-space: pre; }
</style>
