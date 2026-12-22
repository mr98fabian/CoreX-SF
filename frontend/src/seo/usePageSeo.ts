import { useEffect } from 'react';
import { SEO_PAGES, SITE, absoluteUrl } from './pages';

/**
 * Keeps the <head> of a public page equal to its built HTML once React runs, and moves it along on
 * in-app navigation. Google renders JavaScript: a title set by hand here would replace the one in
 * seo/pages.ts (that is how the landing lost its search terms), so both read the same source.
 */
export function usePageSeo(path: string, language: 'es' | 'en') {
    useEffect(() => {
        const page = SEO_PAGES.find((p) => p.path === path);
        if (!page) return;
        const { title, description } = (language === 'en' && page.en) || page;
        const set = (selector: string, value: string, attr = 'content') =>
            document.head.querySelector(selector)?.setAttribute(attr, value);

        document.title = title;
        set('meta[name="description"]', description);
        set('link[rel="canonical"]', absoluteUrl(path), 'href');
        set('meta[property="og:url"]', absoluteUrl(path));
        for (const kind of ['meta[property="og:', 'meta[name="twitter:']) {
            set(`${kind}title"]`, title);
            set(`${kind}description"]`, description);
            set(`${kind}image"]`, `${SITE}${page.image}`);
        }
        set('meta[property="og:image:alt"]', page.imageAlt);
    }, [path, language]);
}
