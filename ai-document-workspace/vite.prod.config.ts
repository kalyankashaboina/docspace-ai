import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [react()],

  build: {
    outDir: 'dist',
    sourcemap: false,
    minify: 'oxc',
    emptyOutDir: true,

    rollupOptions: {
      output: {
        manualChunks(id) {
          if (
            id.includes('/node_modules/react/') ||
            id.includes('/node_modules/react-dom/') ||
            id.includes('/node_modules/react-router-dom/')
          ) {
            return 'react-vendor';
          }
          if (
            id.includes('/node_modules/@mui/material/') ||
            id.includes('/node_modules/@mui/icons-material/')
          ) {
            return 'mui-vendor';
          }
          if (
            id.includes('/node_modules/@reduxjs/toolkit/') ||
            id.includes('/node_modules/react-redux/')
          ) {
            return 'redux-vendor';
          }
        },
      },
    },
  },
});
