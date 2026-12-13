import path from "path"
import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'
import fs from 'fs'
import pkg from './package.json'
import { SEO_PAGES, buildSeoFiles, renderSeoHead } from './src/seo/pages'

// Auto-generated build metadata — updates on every deploy/build
const buildDate = new Date().toLocaleDateString('en-US', { month: 'short', year: 'numeric' })

/**
 * Vite plugin that writes `version.json` into the build output.
 * The useVersionCheck hook compares this against __APP_VERSION__
 * to detect stale client caches after a new deploy.
 */
function versionJsonPlugin(): Plugin {
  return {
    name: 'version-json',
    apply: 'build', // only runs during `vite build`, not dev
    closeBundle() {
      const versionData = {
        version: pkg.version,
        buildTime: new Date().toISOString(),
      }
      const outDir = path.resolve(__dirname, 'dist')
      // Ensure dist exists (Vite creates it, but just in case)
      if (!fs.existsSync(outDir)) {
        fs.mkdirSync(outDir, { recursive: true })
      }
      fs.writeFileSync(
        path.join(outDir, 'version.json'),
        JSON.stringify(versionData, null, 2),
      )
      console.log(`\n  ✅ version.json written → v${pkg.version}\n`)
    },
  }
}

/**
 * Per-route HTML for crawlers and link previews (src/seo/pages.ts is the source).
 * Dev/build: index.html gets the home head. After the build: one HTML per public route,
 * app.html (noindex shell for private routes), 404.html, sitemap.xml and robots.txt.
 */
function seoPagesPlugin(): Plugin {
  return {
    name: 'seo-pages',
    transformIndexHtml(html) {
      return html.replace(/<!-- seo:start -->[\s\S]*?<!-- seo:end -->/, renderSeoHead(SEO_PAGES[0]))
    },
    closeBundle() {
      const outDir = path.resolve(__dirname, 'dist')
      const indexFile = path.join(outDir, 'index.html')
      if (!fs.existsSync(indexFile)) return // dev server / non-build bundles
      const lastmod = new Date().toISOString().slice(0, 10)
      for (const [file, content] of buildSeoFiles(fs.readFileSync(indexFile, 'utf-8'), lastmod)) {
        fs.writeFileSync(path.join(outDir, file), content)
      }
      console.log(`  ✅ seo-pages: ${SEO_PAGES.length} public pages + app.html, 404.html, sitemap.xml, robots.txt`)
    },
  }
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    versionJsonPlugin(),
    seoPagesPlugin(),
  ],
  define: {
    __APP_VERSION__: JSON.stringify(pkg.version),
    __BUILD_DATE__: JSON.stringify(buildDate),
  },
  build: {
    sourcemap: false, // Security: don't expose source code in production
    rollupOptions: {
      output: {
        // Stable vendor chunks: these libs change only on dependency bumps,
        // so returning visitors keep them cached across app deploys.
        manualChunks: {
          'vendor-react': ['react', 'react-dom', 'react-router-dom'],
          'vendor-charts': ['recharts'],
          'vendor-motion': ['framer-motion', 'gsap'],
          'vendor-supabase': ['@supabase/supabase-js'],
          'vendor-forms': ['react-hook-form', '@hookform/resolvers', 'zod'],
        },
      },
    },
  },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    open: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
