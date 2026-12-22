// Misión 38: Google ejecuta JavaScript. El título y el FAQ que quedan en pantalla tienen que ser los
// mismos del HTML del build; un usePageTitle a mano en la portada ya borró una vez las búsquedas.
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, type ReactNode } from 'react';
import { createRoot, type Root } from 'react-dom/client';

const lang = vi.hoisted(() => ({ current: 'es' as 'es' | 'en' }));
vi.mock('@/contexts/LanguageContext', () => ({ useLanguage: () => ({ language: lang.current }) }));

import { FaqSection } from '@/components/kx/FaqSection';
import { FAQ, faqStructuredData } from './faq';
import { NOT_FOUND, SEO_PAGES, renderSeoHead } from './pages';
import { usePageSeo } from './usePageSeo';

(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let root: Root | null = null;
const host = document.createElement('div');
document.body.appendChild(host);
function render(node: ReactNode) {
    root ??= createRoot(host);
    act(() => root!.render(node));
}
afterEach(() => { act(() => root?.unmount()); root = null; lang.current = 'es'; });

const visibleFaq = () => [...host.querySelectorAll('details')].map((d) => ({
    q: d.querySelector('summary')!.textContent, a: d.querySelector('p')!.textContent,
}));
const Page = ({ path }: { path: string }) => { usePageSeo(path, lang.current); return null; };
const head = () => ({
    title: document.title,
    metas: [...document.head.querySelectorAll('meta, link')].map((e) => e.outerHTML),
});

describe('FAQ visible', () => {
    it('coincide exacto con el JSON-LD FAQPage', () => {
        render(<FaqSection />);
        const ld = faqStructuredData() as { mainEntity: Array<{ name: string; acceptedAnswer: { text: string } }> };
        expect(visibleFaq()).toEqual(ld.mainEntity.map((m) => ({ q: m.name, a: m.acceptedAnswer.text })));
    });

    it('cambia a inglés con el idioma', () => {
        lang.current = 'en';
        render(<FaqSection />);
        expect(visibleFaq()).toEqual(FAQ.en);
    });
});

describe('usePageSeo', () => {
    it.each(SEO_PAGES.filter((p) => p.path !== '/login').map((p) => [p.path, p] as const))(
        '%s: tras correr React el head es el del HTML de esa ruta, aunque se llegue navegando desde otra', (path, page) => {
            document.head.innerHTML = renderSeoHead(page);
            const built = head();
            render(<Page path={path} />);
            expect(head()).toEqual(built);

            document.head.innerHTML = renderSeoHead(SEO_PAGES.find((p) => p.path !== path)!);
            render(<Page path={path === '/' ? '/planes' : '/'} />);
            render(<Page path={path} />);
            expect(head()).toEqual(built);
        });

    it('en inglés usa el título y la descripción en inglés; una ruta desconocida no toca nada', () => {
        document.head.innerHTML = renderSeoHead(NOT_FOUND);
        render(<Page path="/no-existe" />);
        expect(document.title).toBe(NOT_FOUND.title);
        lang.current = 'en';
        render(<Page path="/calculadora" />);
        expect(document.title).toBe('Debt payoff calculator — KoreX');
    });
});
