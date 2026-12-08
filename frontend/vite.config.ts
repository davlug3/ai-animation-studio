import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(({ command }) => ({
  base: command === "build" ? "/tools/" : "/",
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8088",
    },
  },
  build: {
    outDir: "../review",
    emptyOutDir: false,
    cssCodeSplit: false,
    assetsDir: "",
    rollupOptions: {
      input: "assisted.html",
      output: {
        entryFileNames: "assisted.js",
        chunkFileNames: "assisted-[name].js",
        assetFileNames: "assisted.[ext]",
      },
    },
  },
}));
