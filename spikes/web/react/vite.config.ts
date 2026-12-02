import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { proxy } from '../shared/vite.ts'

export default defineConfig({ plugins: [react()], server: { proxy }, preview: { proxy } })
