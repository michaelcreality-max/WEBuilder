import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: process.env.VITE_API_BASE_URL || "http://localhost:3000",
        changeOrigin: true
      },
      "/health": {
        target: process.env.VITE_API_BASE_URL || "http://localhost:3000",
        changeOrigin: true
      },
      "/published": {
        target: process.env.VITE_API_BASE_URL || "http://localhost:3000",
        changeOrigin: true
      },
      "/ws": {
        target: process.env.VITE_WS_BASE_URL || "ws://localhost:3000",
        ws: true,
        changeOrigin: true
      }
    }
  }
});

