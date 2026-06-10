import react from '@vitejs/plugin-react';
import path from 'node:path';
import { defineConfig } from 'vitest/config';

// Отдельный конфиг для тестов (vitest предпочитает его vite.config.ts).
// Вынесен из vite.config.ts, чтобы не тянуть тип-конфликт vite/vitest в `tsc`-сборку.
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { '@': path.resolve(__dirname, './src') },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.ts',
  },
});
