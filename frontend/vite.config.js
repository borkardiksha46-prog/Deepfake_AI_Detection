import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const apiTarget = (env.VITE_API_BASE_URL || "http://127.0.0.1:8002").replace(/\/+$/, "");
  return {
    plugins: [react()],
    server: {
      proxy: {
        "/health": { target: apiTarget, changeOrigin: true },
        "/model": { target: apiTarget, changeOrigin: true },
        "/predict": { target: apiTarget, changeOrigin: true },
        "/history": { target: apiTarget, changeOrigin: true },
        "/api": { target: apiTarget, changeOrigin: true },
        "/openapi.json": { target: apiTarget, changeOrigin: true },
        "/docs": { target: apiTarget, changeOrigin: true },
      },
    },
  };
});
