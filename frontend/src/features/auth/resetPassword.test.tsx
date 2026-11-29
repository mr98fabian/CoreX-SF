/**
 * Misión 22: the password-reset link lands on a screen that sets the new password (H-1 of M13).
 */
import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest';
import { act, type ReactNode } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { MemoryRouter, Routes, Route, useLocation } from 'react-router-dom';

let lang: 'es' | 'en' = 'es';
const auth = {
    session: { user: { id: 'u1' } } as unknown,
    loading: false,
    isRecovery: false,
    updatePassword: vi.fn(async (password: string) => void password),
};
vi.mock('@/contexts/LanguageContext', () => ({ useLanguage: () => ({ language: lang, t: (k: string) => k }) }));
vi.mock('@/hooks/usePageTitle', () => ({ usePageTitle: () => undefined }));
vi.mock('./AuthContext', () => ({ useAuth: () => auth }));

import ResetPasswordPage from './ResetPasswordPage';
import RecoveryGate from './RecoveryGate';
import { RESET_PASSWORD_COPY } from './resetPasswordCopy';
import { isRecoveryHash } from '@/lib/recoveryLink';
import appSrc from '@/App.tsx?raw';
import authSrc from './AuthContext.tsx?raw';
import supabaseSrc from '@/lib/supabase.ts?raw';
import pageSrc from './ResetPasswordPage.tsx?raw';

(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let host: HTMLDivElement | null = null;
let root: Root | null = null;

function Where() {
    const { pathname } = useLocation();
    return <span data-testid="where">{pathname}</span>;
}

async function render(node: ReactNode, path = '/reset-password') {
    host = document.createElement('div');
    document.body.appendChild(host);
    root = createRoot(host);
    await act(async () => root!.render(
        <MemoryRouter initialEntries={[path]}>
            <Routes>
                <Route path="/reset-password" element={node} />
                <Route path="*" element={<Where />} />
            </Routes>
            <Where />
        </MemoryRouter>,
    ));
    return host;
}
const where = () => host!.querySelectorAll('[data-testid="where"]')[host!.querySelectorAll('[data-testid="where"]').length - 1].textContent;

function type(id: string, value: string) {
    const input = host!.querySelector<HTMLInputElement>(`#${id}`)!;
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!;
    setter.call(input, value);
    input.dispatchEvent(new Event('input', { bubbles: true }));
}
async function submit() {
    await act(async () => {
        host!.querySelector<HTMLFormElement>('[data-testid="reset-form"]')!
            .dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));
    });
}

beforeEach(() => {
    lang = 'es';
    auth.session = { user: { id: 'u1' } };
    auth.loading = false;
    auth.isRecovery = false;
    auth.updatePassword = vi.fn(async (password: string) => void password);
});
afterEach(() => {
    if (root) act(() => root!.unmount());
    if (host) document.body.removeChild(host);
    root = null; host = null;
});

describe('route wiring (criterio 1, 7)', () => {
    it('/reset-password is a public lazy route', () => {
        expect(appSrc).toContain('const ResetPasswordPage = lazy(() => import("@/features/auth/ResetPasswordPage"));');
        expect(appSrc).toContain('<Route path="/reset-password" element={<ResetPasswordPage />} />');
        // declared before the protected /dashboard block, not inside it
        expect(appSrc.indexOf('path="/reset-password"')).toBeLessThan(appSrc.indexOf('<ProtectedRoute>'));
    });
    it('the reset e-mail points at /reset-password', () => {
        expect(authSrc).toContain('redirectTo: `${window.location.origin}/reset-password`');
        expect(authSrc).not.toContain('redirectTo: `${window.location.origin}/login`');
    });
});

describe('recovery detection (criterio 2)', () => {
    it('reads type=recovery from the hash', () => {
        expect(isRecoveryHash('#access_token=x&expires_in=3600&type=recovery')).toBe(true);
        expect(isRecoveryHash('#access_token=x&type=signup')).toBe(false);
        expect(isRecoveryHash('')).toBe(false);
    });
    it('the hash is read before createClient clears it, and PASSWORD_RECOVERY is handled', () => {
        expect(supabaseSrc.indexOf("import './recoveryLink'")).toBeGreaterThan(-1);
        expect(supabaseSrc.indexOf("import './recoveryLink'")).toBeLessThan(supabaseSrc.indexOf('createClient('));
        expect(authSrc).toContain("useState(arrivedFromRecoveryLink)");
        expect(authSrc).toContain("if (event === 'PASSWORD_RECOVERY') setIsRecovery(true);");
        expect(appSrc).toMatch(/<RecoveryGate>\s*<Routes>/);
    });
});

describe('RecoveryGate (criterio 3)', () => {
    it('in recovery, /login goes to /reset-password instead of the dashboard', async () => {
        auth.isRecovery = true;
        host = document.createElement('div');
        document.body.appendChild(host);
        root = createRoot(host);
        await act(async () => root!.render(
            <MemoryRouter initialEntries={['/login']}>
                <RecoveryGate>
                    <Routes>
                        <Route path="/login" element={<span>LOGIN</span>} />
                        <Route path="/reset-password" element={<span>RESET</span>} />
                    </Routes>
                </RecoveryGate>
            </MemoryRouter>,
        ));
        expect(host.textContent).toBe('RESET');
    });
    it('outside recovery, routes render as usual', async () => {
        host = document.createElement('div');
        document.body.appendChild(host);
        root = createRoot(host);
        await act(async () => root!.render(
            <MemoryRouter initialEntries={['/']}>
                <RecoveryGate>
                    <Routes><Route path="/" element={<span>HOME</span>} /></Routes>
                </RecoveryGate>
            </MemoryRouter>,
        ));
        expect(host.textContent).toBe('HOME');
    });
});

describe('form (criterio 4)', () => {
    const c = RESET_PASSWORD_COPY.es;
    it('rejects short or mismatched passwords without calling Supabase', async () => {
        await render(<ResetPasswordPage />);
        await act(async () => { type('new-password', 'abc'); type('confirm-password', 'abc'); });
        await submit();
        expect(host!.textContent).toContain(c.errPasswordMin);
        await act(async () => { type('new-password', 'Secreta-123'); type('confirm-password', 'Secreta-124'); });
        await submit();
        expect(host!.textContent).toContain(c.errPasswordsMismatch);
        expect(auth.updatePassword).not.toHaveBeenCalled();
    });
    it('saves the new password once and goes to the dashboard', async () => {
        await render(<ResetPasswordPage />);
        await act(async () => { type('new-password', 'Secreta-123'); type('confirm-password', 'Secreta-123'); });
        await submit();
        expect(auth.updatePassword).toHaveBeenCalledTimes(1);
        expect(auth.updatePassword).toHaveBeenCalledWith('Secreta-123');
        expect(where()).toBe('/dashboard');
    });
    it('shows a clear message when Supabase rejects the same password', async () => {
        auth.updatePassword = vi.fn(async () => { throw { code: 'same_password', message: 'New password should be different from the old password.' }; });
        await render(<ResetPasswordPage />);
        await act(async () => { type('new-password', 'Secreta-123'); type('confirm-password', 'Secreta-123'); });
        await submit();
        expect(host!.querySelector('[data-testid="reset-error"]')!.textContent).toBe(c.errSamePassword);
        expect(where()).toBe('/reset-password');
    });
});

describe('expired link (criterio 5)', () => {
    it('without a session shows the expired-link state and a way to ask again', async () => {
        auth.session = null;
        await render(<ResetPasswordPage />);
        expect(host!.textContent).toContain(RESET_PASSWORD_COPY.es.invalidTitle);
        expect(host!.querySelector('[data-testid="reset-invalid"] a')!.getAttribute('href')).toBe('/login');
        expect(host!.querySelector('[data-testid="reset-form"]')).toBeNull();
    });
});

describe('copy ES/EN (criterio 6)', () => {
    it('renders Spanish first and English when the app is in English', async () => {
        await render(<ResetPasswordPage />);
        expect(host!.textContent).toContain(RESET_PASSWORD_COPY.es.title);
        expect(host!.textContent).toContain(RESET_PASSWORD_COPY.es.save);
        expect(host!.textContent!.replace('/reset-password', '')).not.toMatch(/\b(password|save|your|new)\b/i);
        act(() => root!.unmount()); document.body.removeChild(host!); root = null; host = null;
        lang = 'en';
        await render(<ResetPasswordPage />);
        expect(host!.textContent).toContain(RESET_PASSWORD_COPY.en.title);
        expect(host!.textContent).toContain(RESET_PASSWORD_COPY.en.save);
    });
    it('both languages have the same keys and no empty strings', () => {
        const { es, en } = RESET_PASSWORD_COPY;
        expect(Object.keys(en).sort()).toEqual(Object.keys(es).sort());
        for (const v of [...Object.values(es), ...Object.values(en)]) expect(v.trim()).not.toBe('');
    });
});

describe('brand (criterio 8)', () => {
    it('no gradients, no emoji, lucide icons, kx tokens', () => {
        expect(pageSrc).not.toMatch(/gradient/i);
        expect(pageSrc).not.toMatch(/\p{Extended_Pictographic}/u);
        expect(pageSrc).toContain("from 'lucide-react'");
        expect(pageSrc).toContain('bg-kx-raised border border-kx-line rounded-2xl');
    });
});
