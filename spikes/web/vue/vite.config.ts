import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'
import { proxy } from '../shared/vite.ts'

export default defineConfig({ plugins: [vue()], server: { proxy }, preview: { proxy } })
