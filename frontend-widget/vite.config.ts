import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const rootDir = fileURLToPath(new URL(".", import.meta.url));

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5174,
    host: "0.0.0.0"
  },
  build: {
    lib: {
      entry: resolve(rootDir, "src/embed.tsx"),
      name: "AICSWidget",
      formats: ["iife"],
      fileName: () => "widget.iife.js"
    },
    cssCodeSplit: false,
    rollupOptions: {
      output: {
        assetFileNames: (assetInfo) => (assetInfo.name === "style.css" ? "style.css" : "assets/[name]-[hash][extname]")
      }
    }
  }
});
