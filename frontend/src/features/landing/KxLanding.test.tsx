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

// Misión 25: no competitors by name, no "2 months free" (annual-only). PR #45: strict avalanche, no "$0 at every cut".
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

    // Bug Amex (PR #45): the engine no longer aims every card at $0 at its cut.
    it.each([
        ['es', 'Avalancha estricta', 'Primero la deuda de interés más alto. Cada estado de cuenta se paga completo a su vencimiento, y el corte solo se adelanta si ahorra interés o baja un uso alto.'],
        ['en', 'Strict avalanche', 'Highest interest first. Each statement is paid in full by its due date, and a card is paid before it closes only if that saves interest or lowers high utilization.'],
    ] as const)('Hecho: avalancha estricta, el corte solo se adelanta si ahorra interés o baja el uso (%s)', async (language, title, desc) => {
        const el = await renderLanding(language);
        const heading = [...el.querySelectorAll('h3, h2, p, dt, b, strong')].find((n) => n.textContent === title);
        expect(heading).toBeTruthy();
        expect(el.textContent).toContain(desc);
        expect(el.textContent).not.toMatch(/\$0 en cada corte|cierre a \$0|\$0 at every statement|\$0 closing/);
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
    // Same figures as backend/tests/test_demo_persona.py (MARIA_INTEREST_AVOIDED, MARIA_DAILY_*).
    it.each([
        ['es', 'María, persona ficticia', 'Supone pagos a tiempo y sin deuda nueva; tus resultados dependen de tus ingresos y gastos. Estimaciones, no promesas.'],
        ['en', 'María, a fictional person', 'Assumes on-time payments and no new debt; your results depend on your income and spending. Estimates, not promises.'],
    ] as const)('engine figures, labeled as a fictional example with visible assumptions (%s)', async (language, label, note) => {
        const el = await renderLanding(language);
        const line = el.querySelector('[data-testid="maria-daily"]')!.textContent;
        expect(line).toContain('$13.12');
        expect(line).toContain('$2.81');
        const card = el.querySelector('[data-testid="maria-note"]')!.closest('section')!;
        expect(card.textContent).toContain(label);
        expect(card.textContent).toContain('$30774.00');
        expect(card.textContent).toContain(language === 'es' ? '15 meses' : '15 months');
        expect(el.querySelector('[data-testid="maria-note"]')!.textContent).toContain(note);
        expect(el.textContent).not.toMatch(/ahorrar[áa]s|you('ll| will) save|garantiz|guarantee/i);
    });
});
