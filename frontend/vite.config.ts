import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The browser calls same-origin /api/...; Vite forwards it to FastAPI without the
// /api prefix, so the backend needs no CORS. `vite preview` reuses this proxy.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: process.env.API_URL ?? 'http://localhost:8000',
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
