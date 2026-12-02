import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ mode }) => {
  // loadEnv reads frontend/.env as well as the shell environment.
  const env = loadEnv(mode, process.cwd(), "VITE_");
  const backendUrl = env.VITE_BACKEND_URL || "http://localhost:8000";

  return {
    plugins: [react()],
    server: {
      // Local dev: browser calls same-origin /api and /health, Vite forwards them.
      proxy: {
        "/api": backendUrl,
        "/health": backendUrl,
      },
    },
  };
});
