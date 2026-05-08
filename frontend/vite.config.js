import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import fs from 'fs'
import path from 'path'

// ── Read ports from .ports.json (written by root run.py) ─────────────────
const PORTS_FILE = path.resolve(__dirname, '../.ports.json')

function readPorts() {
  try {
    if (fs.existsSync(PORTS_FILE)) {
      return JSON.parse(fs.readFileSync(PORTS_FILE, 'utf-8'))
    }
  } catch (_) {}
  return {}
}

const ports       = readPorts()
const backendPort = process.env.BACKEND_PORT  ?? ports.backend  ?? 8000
const frontendPort= process.env.FRONTEND_PORT ?? ports.frontend ?? 5173
const backendURL  = `http://127.0.0.1:${backendPort}`

console.log(`[vite] Backend proxy  → ${backendURL}`)
console.log(`[vite] Frontend port  → ${frontendPort}`)

export default defineConfig({
  plugins: [react()],

  server: {
    port: Number(frontendPort),
    strictPort: false,   // auto-increment if port still somehow busy
    open: false,         // run.py controls when to open
    proxy: {
      '/ats-score': { target: backendURL, changeOrigin: true },
      '/api':       { target: backendURL, changeOrigin: true },
    },
  },
})
