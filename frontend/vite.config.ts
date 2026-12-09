import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
    },
  },
  server: {
    port: 3000,
    // 0.0.0.0：本机 127.0.0.1 与局域网 IP 都能访问
    host: '0.0.0.0',
    proxy: {
      '/api': {
        // 后端地址：默认本机 8000，可用环境变量 VITE_PROXY_TARGET 覆盖
        target: process.env.VITE_PROXY_TARGET ?? 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
