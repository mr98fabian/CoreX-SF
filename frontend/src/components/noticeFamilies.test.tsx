/**
 * Notice families in Ajustes: two switches (plan, progreso) that read and save the preference
 * (GET/PUT /api/push/families), Spanish first. Real LanguageProvider.
 */
import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest';
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';

const apiFetch = vi.fn();
vi.mock('@/lib/api', () => ({ apiFetch: (...a: unknown[]) => apiFetch(...a) }));

import { LanguageProvider } from '@/contexts/LanguageContext';
import { NoticeFamiliesRow } from './NoticeFamiliesRow';

let root: Root | null = null;
let host: HTMLDivElement | null = null;
const flush = () => act(async () => { await new Promise((r) => setTimeout(r, 0)); });

function mount() {
    host = document.createElement('div');
    document.body.appendChild(host);
    root = createRoot(host);
    act(() => root!.render(<LanguageProvider><NoticeFamiliesRow /></LanguageProvider>));
}

beforeEach(() => {
    localStorage.clear();
    apiFetch.mockReset();
});
afterEach(() => {
    act(() => root?.unmount());
    host?.remove();
    root = host = null;
});

describe('NoticeFamiliesRow', () => {
    it('shows both saved families in Spanish and saves only the one that changed', async () => {
        let saved = { plan: true, progreso: true };
        apiFetch.mockImplementation(async (_url: string, init?: { method?: string; body?: string }) => {
            if (init?.method === 'PUT') saved = { ...saved, ...JSON.parse(init.body!) };
            return saved;
        });
        mount();
        await flush();
        expect(host!.textContent).toContain('Tu plan');
        expect(host!.textContent).toContain('Tu progreso');
        const plan = host!.querySelector('[data-testid="family-plan"]') as HTMLButtonElement;
        const progreso = host!.querySelector('[data-testid="family-progreso"]') as HTMLButtonElement;
        expect(plan.getAttribute('aria-checked')).toBe('true');
        await act(async () => { progreso.click(); });
        await flush();
        expect(apiFetch).toHaveBeenCalledWith('/api/push/families', { method: 'PUT', body: JSON.stringify({ progreso: false }) });
        expect(progreso.getAttribute('aria-checked')).toBe('false');
        expect(plan.getAttribute('aria-checked')).toBe('true');
    });

    it('stays hidden when the server cannot answer', async () => {
        apiFetch.mockRejectedValue(new Error('offline'));
        mount();
        await flush();
        expect(host!.querySelector('[data-testid="notice-families"]')).toBeNull();
    });
});
