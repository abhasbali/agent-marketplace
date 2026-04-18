import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/auth': 'http://localhost:8000',
      '/orchestrator': 'http://localhost:8010',
      '/agent/planner': 'http://localhost:8001',
      '/agent/research': 'http://localhost:8002',
      '/agent/code': 'http://localhost:8003',
      '/agent/data': 'http://localhost:8004',
      '/agent/execution': 'http://localhost:8005',
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
  },
});
