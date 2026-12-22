/**
 * The single source for what crawlers and link previews see before JavaScript runs.
 *
 * KoreX is an SPA: WhatsApp, Facebook, LinkedIn and most crawlers read only the raw HTML, so the
 * head of every public route has to exist as a real file (and, where `body` is set, its text too). At build time the `seo-pages` Vite plugin
 * (vite.config.ts) takes the built index.html and writes one HTML file per entry below
 * (title, description, canonical, Open Graph, robots), plus sitemap.xml, robots.txt and 404.html.
 * vercel.json rewrites each public path to its file; anything unknown gets the real 404.
 *
 * Copy rules: Spanish first (the default language), no promised results, no ratings or reviews.
 * Runs in Node (Vite config) and in Vitest: keep it free of browser and React imports.
 */
import { ANNUAL_PRICE, TAX_QUALIFIER, TRIAL_DAYS } from '../lib/pricing';
import { deleteAccountHtml } from './deleteAccount';
import { faqStructuredData } from './faq';

export const SITE = 'https://korexf.com';
const PLAY_URL = 'https://play.google.com/store/apps/details?id=com.korexf.app';

export interface SeoPage {
    /** URL path, without trailing slash ('/' for home). */
    path: string;
    /** File written into dist/ and targeted by the vercel.json rewrite. */
    file: string;
    title: string;
    description: string;
    /** Absolute path of the 1200×630 Open Graph card (frontend/public/og/). */
    image: string;
    imageAlt: string;
    /** Tab title and description when the visitor switches to English (usePageSeo). */
    en?: { title: string; description: string };
    /** false → noindex, no canonical, kept out of the sitemap. */
    index: boolean;
    /** false → indexable but not worth a search result of its own (login): kept out of the sitemap. */
    sitemap?: boolean;
    priority?: number;
    /** Organization + SoftwareApplication JSON-LD (home only). */
    structuredData?: boolean;
    /** FAQPage JSON-LD. Only for pages that show FaqSection. */
    faq?: boolean;
    /** Static HTML written inside #root. React replaces it on mount, so it must say the same as the page. */
    body?: () => string;
}

const OG_DEFAULT = '/og/inicio.png';

export const SEO_PAGES: SeoPage[] = [
    {
        path: '/',
        file: 'index.html',
        title: 'KoreX — Plan para salir de deudas con velocity banking',
        description:
            'Tu deuda, pintada en el tiempo: KoreX la ordena en un calendario y te dice qué pagar hoy para salir de deudas. Calculadora gratis, cifras estimadas.',
        en: {
            title: 'KoreX — A plan to get out of debt with velocity banking',
            description:
                'Your debt, painted on time: KoreX lays it out on a calendar and tells you what to pay today to get out of debt. Free calculator, estimated figures.',
        },
        image: OG_DEFAULT,
        imageAlt: 'KoreX: tu deuda, pintada en el tiempo',
        index: true,
        priority: 1.0,
        structuredData: true,
        faq: true,
    },
    {
        path: '/calculadora',
        file: 'calculadora.html',
        title: 'Calculadora para salir de deudas: velocity banking en español | KoreX',
        description:
            'Escribe tus deudas y cuánto puedes pagar al mes. Ves tu fecha estimada libre de deudas y el interés frente a pagar solo mínimos. Gratis, sin registro.',
        en: {
            title: 'Debt payoff calculator — KoreX',
            description:
                'Enter your debts and what you can pay per month. See your estimated debt-free date and the interest vs paying only minimums. Free, no signup.',
        },
        image: '/og/calculadora.png',
        imageAlt: 'Calculadora gratis de KoreX para salir de deudas',
        index: true,
        priority: 0.9,
        faq: true,
    },
    {
        path: '/planes',
        file: 'planes.html',
        title: 'Planes y precio de KoreX, la app para salir de deudas',
        description: `Empieza gratis. KoreX Anual cuesta $${ANNUAL_PRICE} USD al año ${TAX_QUALIFIER.es}, con ${TRIAL_DAYS} días de prueba, deudas ilimitadas y tu IA conectada. Cancela cuando quieras.`,
        en: {
            title: 'KoreX plans and pricing, the app to get out of debt',
            description: `Start free. KoreX Annual costs $${ANNUAL_PRICE} USD a year ${TAX_QUALIFIER.en}, with a ${TRIAL_DAYS}-day trial, unlimited debts and your AI connected. Cancel anytime.`,
        },
        image: '/og/planes.png',
        imageAlt: `Planes de KoreX: gratis o $${ANNUAL_PRICE} al año`,
        index: true,
        priority: 0.8,
    },
    {
        path: '/login',
        file: 'login.html',
        title: 'Entrar — KoreX',
        description: 'Entra a tu cuenta de KoreX o prueba el demo sin registrarte.',
        image: '/og/login.png',
        imageAlt: 'Entra a KoreX',
        index: true,
        sitemap: false,
    },
    {
        path: '/terms',
        file: 'terms.html',
        title: 'Términos de servicio — KoreX',
        description: 'Las reglas de uso de KoreX: qué hace la herramienta, por qué no es asesoría financiera, tus responsabilidades y cómo se cancela una cuenta.',
        en: { title: 'Terms of Service — KoreX', description: 'The rules for using KoreX: what the tool does, why it is not financial advice, your responsibilities and how an account is terminated.' },
        image: OG_DEFAULT,
        imageAlt: 'KoreX',
        index: true,
        priority: 0.2,
    },
    {
        path: '/privacy',
        file: 'privacy.html',
        title: 'Política de privacidad — KoreX',
        description: 'Qué datos guarda KoreX, para qué los usa, cómo los protege y cómo puedes pedir que se borren.',
        en: { title: 'Privacy Policy — KoreX', description: 'What data KoreX keeps, what it is used for, how it is protected and how to ask for its deletion.' },
        image: OG_DEFAULT,
        imageAlt: 'KoreX',
        index: true,
        priority: 0.2,
    },
    {
        path: '/eliminar-cuenta',
        file: 'eliminar-cuenta.html',
        title: 'Eliminar tu cuenta — KoreX',
        description: 'Cómo eliminar tu cuenta de KoreX en tres pasos, qué datos se borran, qué pasa con tu suscripción y qué hacer si no puedes entrar.',
        en: { title: 'Delete your account — KoreX', description: 'How to delete your KoreX account in three steps, what data is erased, what happens to your subscription and what to do if you can\'t sign in.' },
        image: OG_DEFAULT,
        imageAlt: 'KoreX',
        index: true,
        priority: 0.1,
        body: deleteAccountHtml,
    },
];

/** Private SPA routes (dashboard, OAuth, password reset): real app, never indexed. */
export const APP_SHELL: SeoPage = {
    path: '/app',
    file: 'app.html',
    title: 'KoreX',
    description: 'KoreX — plan para salir de deudas.',
    image: OG_DEFAULT,
    imageAlt: 'KoreX',
    index: false,
};

/** Served by Vercel with status 404 for any path no rewrite or file matches. */
export const NOT_FOUND: SeoPage = {
    path: '/404',
    file: '404.html',
    title: 'Página no encontrada — KoreX',
    description: 'Esta página no existe. Vuelve al inicio o prueba la calculadora gratis para salir de deudas.',
    image: OG_DEFAULT,
    imageAlt: 'KoreX',
    index: false,
};

export const SEO_START = '<!-- seo:start -->';
export const SEO_END = '<!-- seo:end -->';
const EMPTY_ROOT = '<div id="root"></div>';

const esc = (s: string) =>
    s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export const absoluteUrl = (path: string) => (path === '/' ? `${SITE}/` : `${SITE}${path}`);

/** Organization + SoftwareApplication. Facts only: no aggregateRating, no reviews. */
export function structuredData(): object[] {
    return [
        {
            '@context': 'https://schema.org',
            '@type': 'Organization',
            name: 'KoreX',
            url: `${SITE}/`,
            logo: `${SITE}/korex-app-icon-512.png`,
            sameAs: [PLAY_URL],
        },
        {
            '@context': 'https://schema.org',
            '@type': 'SoftwareApplication',
            name: 'KoreX',
            url: `${SITE}/`,
            applicationCategory: 'FinanceApplication',
            operatingSystem: 'Web, Android',
            inLanguage: ['es', 'en'],
            description: SEO_PAGES[0].description,
            offers: [
                { '@type': 'Offer', name: 'Gratis', price: '0', priceCurrency: 'USD' },
                {
                    '@type': 'Offer',
                    name: 'KoreX Anual',
                    description: `${TRIAL_DAYS} días de prueba, luego $${ANNUAL_PRICE} USD al año ${TAX_QUALIFIER.es}.`,
                    price: ANNUAL_PRICE.toFixed(2),
                    priceCurrency: 'USD',
                    url: `${SITE}/planes`,
                    priceSpecification: {
                        '@type': 'UnitPriceSpecification',
                        price: ANNUAL_PRICE.toFixed(2),
                        priceCurrency: 'USD',
                        valueAddedTaxIncluded: false,
                        referenceQuantity: { '@type': 'QuantitativeValue', value: 1, unitCode: 'ANN' },
                    },
                },
            ],
        },
    ];
}

/** The <head> block that goes between the seo markers of index.html. */
export function renderSeoHead(page: SeoPage): string {
    const url = absoluteUrl(page.path);
    const image = `${SITE}${page.image}`;
    const lines = [
        SEO_START,
        `<title>${esc(page.title)}</title>`,
        `<meta name="description" content="${esc(page.description)}" />`,
        `<meta name="robots" content="${page.index ? 'index, follow' : 'noindex, follow'}" />`,
    ];
    if (page.index) lines.push(`<link rel="canonical" href="${url}" />`);
    lines.push(
        `<meta property="og:type" content="website" />`,
        `<meta property="og:site_name" content="KoreX" />`,
        `<meta property="og:locale" content="es_US" />`,
        `<meta property="og:locale:alternate" content="en_US" />`,
        `<meta property="og:title" content="${esc(page.title)}" />`,
        `<meta property="og:description" content="${esc(page.description)}" />`,
        `<meta property="og:image" content="${image}" />`,
        `<meta property="og:image:type" content="image/png" />`,
        `<meta property="og:image:width" content="1200" />`,
        `<meta property="og:image:height" content="630" />`,
        `<meta property="og:image:alt" content="${esc(page.imageAlt)}" />`,
        `<meta name="twitter:card" content="summary_large_image" />`,
        `<meta name="twitter:title" content="${esc(page.title)}" />`,
        `<meta name="twitter:description" content="${esc(page.description)}" />`,
        `<meta name="twitter:image" content="${image}" />`,
    );
    if (page.index) lines.push(`<meta property="og:url" content="${url}" />`);
    const jsonLd = [...(page.structuredData ? structuredData() : []), ...(page.faq ? [faqStructuredData()] : [])];
    if (jsonLd.length) {
        // Data block, not executable: the CSP script hash for the SW registration is unaffected.
        const json = JSON.stringify(jsonLd).replace(/</g, '\\u003c');
        lines.push(`<script type="application/ld+json">${json}</script>`);
    }
    lines.push(SEO_END);
    return lines.join('\n  ');
}

/** Replace the seo block of an index.html with the one for `page`. Throws if the markers are gone. */
export function applySeoHead(html: string, page: SeoPage): string {
    const start = html.indexOf(SEO_START);
    const end = html.indexOf(SEO_END);
    if (start < 0 || end < start) throw new Error('seo-pages: index.html lost its <!-- seo:start/end --> markers');
    return html.slice(0, start) + renderSeoHead(page) + html.slice(end + SEO_END.length);
}

/** Fill #root with the page's static HTML, if it has one. Throws if index.html lost its empty #root. */
export function applySeoBody(html: string, page: SeoPage): string {
    if (!page.body) return html;
    if (!html.includes(EMPTY_ROOT)) throw new Error('seo-pages: index.html lost its empty #root');
    const body = page.body();
    return html.replace(EMPTY_ROOT, () => `<div id="root">${body}</div>`);
}

export function renderSitemap(lastmod: string): string {
    const urls = SEO_PAGES.filter((p) => p.index && p.sitemap !== false).map(
        (p) =>
            `  <url>\n    <loc>${absoluteUrl(p.path)}</loc>\n    <lastmod>${lastmod}</lastmod>\n` +
            `    <priority>${(p.priority ?? 0.5).toFixed(1)}</priority>\n  </url>`,
    );
    return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.join('\n')}\n</urlset>\n`;
}

export function renderRobots(): string {
    return [
        'User-agent: *',
        'Allow: /',
        'Disallow: /dashboard',
        'Disallow: /api/',
        'Disallow: /oauth/',
        '',
        `Sitemap: ${SITE}/sitemap.xml`,
        '',
    ].join('\n');
}

/** Every file the build must emit: [file name, contents]. */
export function buildSeoFiles(indexHtml: string, lastmod: string): Array<[string, string]> {
    return [
        ...[...SEO_PAGES, APP_SHELL, NOT_FOUND].map((p): [string, string] => [p.file, applySeoBody(applySeoHead(indexHtml, p), p)]),
        ['sitemap.xml', renderSitemap(lastmod)],
        ['robots.txt', renderRobots()],
    ];
}
