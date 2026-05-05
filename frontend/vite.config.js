import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      // 백엔드 API 프록시 (CORS 우회 옵션 — 풀스택 분리 운용 시에도 가능)
      '/api':    { target: 'http://localhost:8000', changeOrigin: true },
      '/frames': { target: 'http://localhost:8000', changeOrigin: true },
      '/media':  { target: 'http://localhost:8000', changeOrigin: true },
    },
  },
});
