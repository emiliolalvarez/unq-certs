import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  base: '/microsite/',
  build: {
    outDir: '../microsite_static',
    emptyOutDir: true,
  },
  server: {
    proxy: {
      '/v1': {
        target: 'https://localhost:8005',
        secure: false,
        changeOrigin: true,
      },
    },
  },
})
