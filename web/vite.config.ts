import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

// The build goes into the Python package. The server serves it.
// In dev, start the backend with ELF_DEV_ORIGIN=localhost:5173 and run `npm run dev`.
export default defineConfig({
  plugins: [react()],
  build: { outDir: "../src/elf/static", emptyOutDir: true, chunkSizeWarningLimit: 4000 },
  server: {
    proxy: {
      "/api": { target: "http://localhost:8125", ws: true },
    },
  },
  test: { include: ["src/**/*.test.ts"] },
});
