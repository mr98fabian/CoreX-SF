import { describe, it, expect, vi, afterEach } from 'vitest';
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';

const lang = vi.hoisted(() => ({ current: 'es' as 'es' | 'en' }));
vi.mock('@/contexts/LanguageContext', () => ({ useLanguage: () => ({ language: lang.current, setLanguage: vi.fn() }) }));
vi.mock('@/hooks/usePageTitle', () => ({ usePageTitle: () => undefined }));
vi.mock('@/components/MoneyAmount', () => ({ MoneyAmount: ({ value }: { value: number }) => <span>${value.toFixed(2)}</span> }));
vi.mock('./VelocityCalculatorModal', () => ({ VelocityCalculatorModal: () => null }));

import KxLanding from './KxLanding';

(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let host: HTMLDivElement | null = null;
let root: Root;
afterEach(() => { lang.current = 'es'; if (host) { act(() => root.unmount()); document.body.removeChild(host); host = null; } });

async function renderLanding(language: 'es' | 'en' = 'es'): Promise<HTMLDivElement> {
    lang.current = language;
    host = document.createElement('div');
    document.body.appendChild(host);
    root = createRoot(host);
    await act(async () => root.render(<QueryClientProvider client={new QueryClient()}><MemoryRouter><KxLanding /></MemoryRouter></QueryClientProvider>));
    return host;
}

const sectionOf = (el: HTMLElement, label: string): HTMLElement =>
    [...el.querySelectorAll('p.kx-label')].find((p) => p.textContent === label)!.closest('section')!;

// Misión 25: no competitors by name, no "2 months free" (annual-only), $0 at closing is a goal (rule D2).
describe('Landing · copy sin competencia (misión 25)', () => {
    it.each(['es', 'en'] as const)('Nuestra historia sin competidores (%s)', async (language) => {
        const el = await renderLanding(language);
        const story = sectionOf(el, language === 'es' ? 'Nuestra historia' : 'Our story');
        expect(story.textContent).toContain(language === 'es' ? 'Sin gurús ni programas de miles de dólares' : 'No gurus, no thousand-dollar programs');
        expect(story.textContent).not.toMatch(/United First|\$3,500|2019/);
        expect(story.querySelectorAll('p')).toHaveLength(3);
        expect(el.textContent).not.toMatch(/United First Financial|\bUFF\b|Money ?Max/i);
    });

    it.each([
        ['es', 'Un solo pago al año. Cancela cuando quieras.', /2 meses gratis/],
        ['en', 'One payment a year. Cancel anytime.', /2 months free/i],
    ] as const)('Planes: un solo pago al año (%s)', async (language, line, banned) => {
        const el = await renderLanding(language);
        expect(sectionOf(el, language === 'es' ? 'Planes' : 'Plans').textContent).toContain(line);
        expect(el.textContent).not.toMatch(banned);
    });

    it.each([
        ['es', 'Apunta a $0 en cada corte', 'Método avalancha: primero la deuda de interés más alto, y el cierre a $0 siempre que el efectivo del mes lo cubra.'],
        ['en', 'Aiming for $0 at every statement', "Avalanche method: highest interest first, and a $0 closing whenever the month's cash covers it."],
    ] as const)('Hecho: el cero en cada corte es una meta (%s)', async (language, title, desc) => {
        const el = await renderLanding(language);
        const heading = [...el.querySelectorAll('h3, h2, p, dt, b, strong')].find((n) => n.textContent === title);
        expect(heading).toBeTruthy();
        expect(el.textContent).toContain(desc);
    });
});

describe('Landing · Google Play badge (misión lanzamiento-play)', () => {
    it.each(['es', 'en'] as const)('shows Google Play link with correct href (%s)', async (language) => {
        const el = await renderLanding(language);
        const badge = el.querySelector('[data-testid="play-badge"]') as HTMLAnchorElement | null;
        expect(badge).not.toBeNull();
        expect(badge!.href).toContain('play.google.com/store/apps/details?id=com.korexf.app');
        expect(badge!.textContent).toContain(language === 'es' ? 'Google Play' : 'Google Play');
    });
});

describe('Landing · María', () => {
    it('quotes her daily interest as pinned by the engine test (13.12 → 2.95 at month 12)', async () => {
        host = document.createElement('div');
        document.body.appendChild(host);
        root = createRoot(host);
        await act(async () => root.render(<QueryClientProvider client={new QueryClient()}><MemoryRouter><KxLanding /></MemoryRouter></QueryClientProvider>));
        const line = host.querySelector('[data-testid="maria-daily"]')!.textContent;
        // Same figures as backend/tests/test_demo_persona.py MARIA_DAILY_BEFORE / MARIA_DAILY_MONTH12
        expect(line).toContain('$13.12');
        expect(line).toContain('$2.95');
        expect(host.textContent).toContain('María, persona ficticia');
    });
});
