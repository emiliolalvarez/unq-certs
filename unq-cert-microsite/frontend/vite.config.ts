import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  base: '/',
  build: {
    outDir: '../dist',
    emptyOutDir: true,
  },
  server: {
    proxy: {
      '/v1/templates': {
        target: 'https://localhost:8004',
        secure: false,
        changeOrigin: true,
      },
      '/v1/certificates/batch': {
        target: 'https://localhost:8004',
        secure: false,
        changeOrigin: true,
      },
      '/v1/certificates/issued': {
        target: 'https://localhost:8005',
        secure: false,
        changeOrigin: true,
      },
      '/v1/transactions': {
        target: 'https://localhost:8005',
        secure: false,
        changeOrigin: true,
      },
      '/v1/email': {
        target: 'http://localhost:8011',
        changeOrigin: true,
      },
    },
  },
})
