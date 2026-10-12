import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Mini App Django'ning /static/miniapp/ ostidan beriladi (build → ../staticfiles orqali).
export default defineConfig({
  plugins: [react()],
  base: "/static/miniapp/",
  build: { outDir: "dist", assetsDir: "assets", emptyOutDir: true },
  server: {
    host: true,
    proxy: { "/api": "http://localhost:8000" },
    allowedHosts: true,
  },
});
