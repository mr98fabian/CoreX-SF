/**
 * M4 (seguridad 2026-12-17): minting a kx_ token with an old sign-in → the server answers
 * 403 reauth_required; the app asks for the password and retries the SAME request with it.
 * A 403 never signs the user out (401 would).
 */
import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest';
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

const apiFetch = vi.fn();
const toast = vi.fn();
vi.mock('@/lib/api', () => ({ apiFetch: (...a: unknown[]) => apiFetch(...a) }));
vi.mock('@/contexts/LanguageContext', () => ({ useLanguage: () => ({ language: 'es', t: (k: string) => k }) }));
vi.mock('@/features/auth/AuthContext', () => ({ useAuth: () => ({ isDemo: false }) }));
vi.mock('@/components/ui/use-toast', () => ({ useToast: () => ({ toast }) }));

import { ConnectAI } from './ConnectAI';
import { isStepUpError } from '@/lib/aiKit';

(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
let host: HTMLDivElement; let root: Root;
const tick = () => act(async () => { await new Promise((r) => setTimeout(r, 0)); });
const err403 = (detail: string) => Object.assign(new Error(JSON.stringify({ detail })), { status: 403 });
const posts: Record<string, unknown>[] = [];

beforeEach(() => {
    posts.length = 0; toast.mockReset();
    apiFetch.mockReset().mockImplementation(async (url: string, opts?: { method?: string; body?: string }) => {
        if (url === '/api/tokens/access') return { allowed: true, reason: null };
        if (url === '/api/tokens' && opts?.method === 'POST') {
            const body = JSON.parse(opts.body!);
            posts.push(body);
            if (!body.password) throw err403('reauth_required');
            if (body.password !== 'right') throw err403('wrong_password');
            return { token: 'kx_new' };
        }
        if (url === '/api/tokens') return [];
        return null;
    });
});
afterEach(() => { act(() => root.unmount()); host.remove(); });

async function renderAndCreate() {
    host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
    await act(async () => root.render(<MemoryRouter><ConnectAI /></MemoryRouter>));
    await tick();
    await act(async () => [...host.querySelectorAll('button')].find((b) => b.textContent?.includes('Crear token'))!.click());
    await tick();
}

async function submitPassword(pw: string) {
    const input = host.querySelector<HTMLInputElement>('#token-step-up-password')!;
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!;
    await act(async () => { setter.call(input, pw); input.dispatchEvent(new Event('input', { bubbles: true })); });
    await act(async () => host.querySelector<HTMLFormElement>('[data-testid="token-step-up"]')!.requestSubmit());
    await tick();
}

describe('step-up before minting a token', () => {
    it('reauth_required → asks for the password, retries the same request with it, shows the token', async () => {
        await renderAndCreate();
        expect(host.querySelector('[data-testid="token-step-up"]')).not.toBeNull();
        expect(host.textContent).toContain('connect.stepup.social');
        expect(toast).not.toHaveBeenCalled();
        await submitPassword('right');
        expect(posts).toHaveLength(2);
        expect(posts[1]).toMatchObject({ name: posts[0].name, scopes: posts[0].scopes, password: 'right' });
        expect(host.textContent).toContain('kx_new');
        expect(host.querySelector('[data-testid="token-step-up"]')).toBeNull();
    });

    it('a wrong password says so and creates nothing', async () => {
        await renderAndCreate();
        await submitPassword('nope');
        expect(toast).toHaveBeenCalledWith(expect.objectContaining({ title: 'connect.stepup.wrong' }));
        expect(host.textContent).not.toContain('kx_new');
    });

    it('only the server codes count as a step-up', () => {
        expect(isStepUpError(err403('reauth_required'))).toBe('reauth');
        expect(isStepUpError(err403('wrong_password'))).toBe('wrong');
        expect(isStepUpError(err403('AI connection requires a paid plan'))).toBeNull();
        expect(isStepUpError(Object.assign(new Error('reauth_required'), { status: 401 }))).toBeNull();
    });
});
