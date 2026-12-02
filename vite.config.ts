import path from 'path';
import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import cesium from 'vite-plugin-cesium';

export default defineConfig(({ mode }) => {
    const env = loadEnv(mode, '.', '');
    return {
      server: {
        port: 3001,
        host: '0.0.0.0',
        proxy: {
          '/v1': {
            target: env.ALBERTA_LIDAR_API || 'http://127.0.0.1:8080',
            changeOrigin: true,
          },
          '/health': {
            target: env.ALBERTA_LIDAR_API || 'http://127.0.0.1:8080',
            changeOrigin: true,
          },
        },
      },
      plugins: [react(), cesium()],
      define: {
        'process.env.API_KEY': JSON.stringify(env.GEMINI_API_KEY),
        'process.env.GEMINI_API_KEY': JSON.stringify(env.GEMINI_API_KEY),
        'process.env.REACT_APP_GOOGLE_MAPS_API_KEY': JSON.stringify(env.REACT_APP_GOOGLE_MAPS_API_KEY),
        'process.env.CESIUM_ION_TOKEN': JSON.stringify(env.CESIUM_ION_TOKEN)
      },
      resolve: {
        alias: {
          '@': path.resolve(__dirname, '.'),
          '@zip.js/zip.js/lib/zip-no-worker.js': '@zip.js/zip.js'
        }
      },
      optimizeDeps: {
        include: ['cesium']
      }
    };
});
