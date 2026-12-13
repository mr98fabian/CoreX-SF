// Misión SEO (2026-12-12): lo que ven los buscadores y las vistas previas antes de que corra JS.
// Si alguien vuelve a poner el catch-all en vercel.json (soft 404), deja una ruta pública sin su
// HTML/canonical, rompe el hash CSP del script inline o mete un rating inventado, esto falla en CI.
// Sin node:fs: el build (tsc -b) compila los tests sin tipos de Node, así que se lee con Vite.
import { describe, expect, it } from 'vitest';
import {
    APP_SHELL, NOT_FOUND, SEO_END, SEO_PAGES, SEO_START, SITE,
    applySeoHead, buildSeoFiles, renderRobots, renderSeoHead, renderSitemap, structuredData,
} from './pages';

const raw = (files: Record<string, string>) => Object.values(files)[0] ?? '';
const indexHtml = raw(import.meta.glob<string>('../../index.html', { eager: true, query: '?raw', import: 'default' }));
const vercel = JSON.parse(raw(import.meta.glob<string>('../../../vercel.json', { eager: true, query: '?raw', import: 'default' }))) as {
    rewrites: Array<{ source: string; destination: string }>;
    headers: Array<{ source: string; headers: Array<{ key: string; value: string }> }>;
};
const appTsx = raw(import.meta.glob<string>('../App.tsx', { eager: true, query: '?raw', import: 'default' }));
const ogFiles = Object.keys(import.meta.glob('../../public/og/*.png', { eager: true, query: '?url', import: 'default' }))
    .map((f) => f.replace('../../public', ''));

const rewriteFor = (path: string) => vercel.rewrites.find((r) => r.source === path)?.destination;

describe('index.html', () => {
    it('declara el idioma por defecto (español) y tiene los marcadores seo', () => {
        expect(indexHtml).toContain('<html lang="es"');
        expect(indexHtml).toContain(SEO_START);
        expect(indexHtml).toContain(SEO_END);
        // Nada de metadatos fijos fuera del bloque: los daría duplicados en cada ruta
        const outside = indexHtml.replace(/<!-- seo:start -->[\s\S]*?<!-- seo:end -->/, '');
        expect(outside).not.toMatch(/<title>|og:|twitter:|name="description"/);
    });

    it('el script inline sigue teniendo el hash que permite la CSP de vercel.json', async () => {
        const inline = [...indexHtml.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
        expect(inline).toHaveLength(1);
        const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(inline[0]));
        const hash = btoa(String.fromCharCode(...new Uint8Array(digest)));
        const csp = vercel.headers.flatMap((h) => h.headers).find((h) => h.key === 'Content-Security-Policy')!.value;
        expect(csp).toContain(`'sha256-${hash}'`);
    });
});

describe('páginas públicas', () => {
    it('cada ruta tiene archivo, título y descripción propios', () => {
        const all = [...SEO_PAGES, APP_SHELL, NOT_FOUND];
        for (const key of ['file', 'title', 'description', 'path'] as const) {
            expect(new Set(all.map((p) => p[key])).size).toBe(all.length);
        }
    });

    it('inicio, calculadora, planes y login tienen su propia tarjeta OG, y todas existen', () => {
        const byPath = Object.fromEntries(SEO_PAGES.map((p) => [p.path, p.image]));
        const cards = ['/', '/calculadora', '/planes', '/login'].map((p) => byPath[p]);
        expect(new Set(cards).size).toBe(4);
        for (const p of [...SEO_PAGES, APP_SHELL, NOT_FOUND]) expect(ogFiles).toContain(p.image);
    });

    it.each(SEO_PAGES.map((p) => [p.path, p] as const))('%s lleva canonical, og:url y robots index', (path, page) => {
        const head = renderSeoHead(page);
        const url = path === '/' ? `${SITE}/` : `${SITE}${path}`;
        expect(head).toContain(`<link rel="canonical" href="${url}" />`);
        expect(head).toContain(`<meta property="og:url" content="${url}" />`);
        expect(head).toContain(`<meta property="og:image" content="${SITE}${page.image}" />`);
        expect(head).toContain('content="index, follow"');
    });

    it('la app privada y el 404 no se indexan ni declaran canonical', () => {
        for (const page of [APP_SHELL, NOT_FOUND]) {
            const head = renderSeoHead(page);
            expect(head).toContain('content="noindex, follow"');
            expect(head).not.toContain('rel="canonical"');
        }
    });

    it('applySeoHead sustituye el bloque una sola vez y conserva el resto', () => {
        const html = applySeoHead(indexHtml, SEO_PAGES[1]);
        expect(html.match(/<title>/g)).toHaveLength(1);
        expect(html).toContain('<title>Calculadora para salir de deudas — KoreX</title>');
        expect(html).toContain('<div id="root"></div>');
        expect(() => applySeoHead('<html></html>', SEO_PAGES[0])).toThrow(/markers/);
    });

    it('el build emite cada HTML, el sitemap y robots', () => {
        const files = buildSeoFiles(indexHtml, '2026-12-12').map(([f]) => f);
        expect(files).toEqual(expect.arrayContaining([
            'index.html', 'calculadora.html', 'planes.html', 'login.html', 'app.html', '404.html', 'sitemap.xml', 'robots.txt',
        ]));
    });
});

describe('datos estructurados', () => {
    it('Organization + SoftwareApplication, sin ratings ni reseñas inventados', () => {
        const json = JSON.stringify(structuredData());
        expect(structuredData().map((d) => (d as { '@type': string })['@type'])).toEqual(['Organization', 'SoftwareApplication']);
        expect(json).not.toMatch(/aggregateRating|review|ratingValue|ratingCount/i);
        expect(renderSeoHead(SEO_PAGES[0])).toContain('application/ld+json');
        expect(SEO_PAGES.filter((p) => p.structuredData)).toHaveLength(1);
    });
});

describe('sitemap y robots', () => {
    it('el sitemap lista solo las rutas indexables', () => {
        const xml = renderSitemap('2026-12-12');
        for (const p of SEO_PAGES) expect(xml).toContain(`<loc>${p.path === '/' ? `${SITE}/` : SITE + p.path}</loc>`);
        expect(xml).not.toContain('/dashboard');
        expect(xml).not.toContain('/404');
    });

    it('robots apunta al sitemap y cierra el área privada', () => {
        const robots = renderRobots();
        expect(robots).toContain(`Sitemap: ${SITE}/sitemap.xml`);
        expect(robots).toContain('Disallow: /dashboard');
        expect(robots).toContain('Disallow: /api/');
    });
});

describe('vercel.json: 404 real', () => {
    it('no hay catch-all que convierta cualquier URL en 200 (soft 404)', () => {
        for (const r of vercel.rewrites) expect(r.source).not.toMatch(/^\/\(\.\*\)$|^\/:path\*$|^\/\(\.\+\)$/);
    });

    it('cada página pública se sirve con su propio HTML (con y sin barra final)', () => {
        for (const p of SEO_PAGES.filter((p) => p.path !== '/')) {
            expect(rewriteFor(p.path)).toBe(`/${p.file}`);
            expect(rewriteFor(`${p.path}/`)).toBe(`/${p.file}`);
        }
    });

    it('cada ruta de primer nivel de App.tsx tiene destino en vercel.json', () => {
        const routes = [...appTsx.matchAll(/<Route\s+path="(\/[^"]*)"/g)].map((m) => m[1]).filter((p) => p !== '/');
        expect(routes.length).toBeGreaterThan(8);
        const sources = vercel.rewrites.map((r) => r.source);
        for (const route of routes) {
            const covered = sources.includes(route) || sources.some((s) => s.endsWith('/:path*') && route.startsWith(s.slice(0, -'/:path*'.length) + '/'));
            expect(covered, `${route} sin rewrite: daría 404`).toBe(true);
        }
    });
});
