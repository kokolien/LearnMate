<template>
  <div class="page">
    <header class="page-head">
      <div class="page-head__main">
        <h2 class="page-head__title">知识待补充</h2>
        <p class="page-head__sub">未能从现有资料中获得满意答案的问题会汇总在这里，便于后续补齐内容</p>
      </div>
    </header>

    <section class="card placeholder">
      <span class="placeholder__icon"><el-icon><Collection /></el-icon></span>
      <h3>该模块尚未接入</h3>
      <p>后端接口还在规划中，队列数据已在数据库里正常积累，接入后即可在此查看与处理。</p>
    </section>
  </div>
</template>

<script setup lang="ts">
import { Collection } from '@element-plus/icons-vue'
</script>

<style scoped>
.placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 64px 24px;
  text-align: center;
}
.placeholder__icon {
  width: 54px;
  height: 54px;
  border-radius: 16px;
  display: grid;
  place-items: center;
  font-size: 24px;
  color: var(--brand-600);
  background: var(--brand-50);
  border: 1px solid var(--brand-100);
  margin-bottom: 6px;
}
.placeholder h3 {
  margin: 0;
  font-size: 16px;
  font-weight: 620;
}
.placeholder p {
  margin: 0;
  max-width: 420px;
  font-size: 13px;
  line-height: 1.75;
  color: var(--text-3);
}
</style>
