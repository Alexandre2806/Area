import { svelte } from '@sveltejs/vite-plugin-svelte'
import { defineConfig } from 'vite'
import { proxy } from '../shared/vite.ts'

export default defineConfig({ plugins: [svelte()], server: { proxy }, preview: { proxy } })
