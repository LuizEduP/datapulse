import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({
    plugins: [react()],
    server: {
        port: 5173,
        // Recomendado pelo Google para o botão de login em http://localhost.
        headers: {
            "Referrer-Policy": "no-referrer-when-downgrade",
            "Cross-Origin-Opener-Policy": "same-origin-allow-popups",
        },
        proxy: {
            "/api": {
                target: "http://localhost:8000",
                changeOrigin: true,
                rewrite: function (path) { return path.replace(/^\/api/, ""); },
            },
        },
    },
});
