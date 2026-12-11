import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// Dev: /api được proxy sang FastAPI (cổng 8010). Production: Vercel rewrite /api/* sang project API.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy: { '/api': { target: process.env.API_URL ?? 'http://localhost:8010', changeOrigin: true } } },
})
