/**
 * «Continuar con Apple» (pedido 2026-12-12; App Review 4.8: si hay Google, debe haber Apple).
 * iOS: the native sheet → supabase.auth.signInWithIdToken with the RAW nonce (Apple got its
 * SHA-256). The name arrives apart from the token, first login only: it must be kept.
 * Android (Play build): the button does not exist. Web (korexf.com): hidden by default until
 * the Supabase Apple provider exists (VITE_APPLE_WEB_LOGIN=true). Closing the sheet shows no error.
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { MemoryRouter } from 'react-router-dom';

const env = vi.hoisted(() => ({ native: true, platform: 'ios' }));
vi.mock('@capacitor/core', () => ({
    Capacitor: { isNativePlatform: () => env.native, getPlatform: () => env.platform },
    registerPlugin: () => ({}),
}));
vi.mock('@capacitor/app', () => ({
    App: { getLaunchUrl: vi.fn(async () => null), addListener: vi.fn(async () => ({ remove: async () => undefined })) },
}));
type AppleAuthorize = (opts: { clientId: string; redirectURI: string; scopes: string; nonce: string }) =>
    Promise<{ response: { identityToken: string; authorizationCode: string; user: string | null; email: string | null; givenName: string | null; familyName: string | null } }>;
const apple = vi.hoisted(() => ({ authorize: vi.fn<AppleAuthorize>() }));
vi.mock('@capacitor-community/apple-sign-in', () => ({ SignInWithApple: apple }));
const sb = vi.hoisted(() => ({
    getSession: vi.fn(async () => ({ data: { session: null as unknown } })),
    onAuthStateChange: vi.fn(() => ({ data: { subscription: { unsubscribe: () => undefined } } })),
    signInWithIdToken: vi.fn<(opts: { provider: string; token: string; nonce: string }) =>
        Promise<{ data: { user: { user_metadata: Record<string, unknown> } }; error: null }>>()
        .mockResolvedValue({ data: { user: { user_metadata: {} } }, error: null }),
    signInWithOAuth: vi.fn(async () => ({ data: { url: null }, error: null })),
    updateUser: vi.fn(async () => ({ error: null })),
}));
vi.mock('@/lib/supabase', () => ({ supabase: { auth: sb } }));
vi.mock('@/lib/preloadRoutes', () => ({ preloadDashboard: () => undefined }));
// The page's own copy comes from LOGIN_COPY (real); useLanguage only feeds the page title
vi.mock('@/contexts/LanguageContext', () => ({ useLanguage: () => ({ language: 'es', t: (k: string) => k, setLanguage: vi.fn() }) }));

import { AuthProvider } from './AuthContext';
import LoginPage from './LoginPage';
import { sha256Hex, appleFullName, isAppleCanceled, isAppleLoginOffered } from '@/lib/appleAuth';

(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
vi.stubGlobal('__APP_VERSION__', 'test');

let root: Root | null = null;
async function settle() { for (let i = 0; i < 4; i++) await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); }
async function render() {
    const host = document.createElement('div');
    document.body.appendChild(host);
    root = createRoot(host);
    await act(async () => root!.render(<MemoryRouter><AuthProvider><LoginPage /></AuthProvider></MemoryRouter>));
    await settle();
}
const appleBtn = () => document.querySelector('[data-testid="login-apple"]') as HTMLButtonElement | null;
const googleBtn = () => [...document.querySelectorAll('button')].some((b) => b.textContent?.includes('Continuar con Google'));
const emailForm = () => !!document.querySelector('input[type="email"]') && !!document.querySelector('input[type="password"]');
async function click(el: HTMLElement | null) { expect(el).toBeTruthy(); await act(async () => el!.click()); await settle(); }

beforeEach(() => {
    env.native = true; env.platform = 'ios';
    localStorage.clear();
    apple.authorize.mockResolvedValue({ response: {
        identityToken: 'jwt-apple', authorizationCode: 'code', user: 'apple-user',
        email: 'abc123@privaterelay.appleid.com', givenName: 'Fabián', familyName: 'M.',
    } });
});
afterEach(() => {
    if (root) act(() => root!.unmount());
    root = null;
    document.body.replaceChildren();
    vi.clearAllMocks();
    vi.unstubAllEnvs();
});

describe('Continuar con Apple', () => {
    it('iOS: both buttons exist and Apple goes through the native sheet with the hashed nonce', async () => {
        await render();
        expect(appleBtn()!.textContent).toContain('Continuar con Apple');
        expect(googleBtn()).toBe(true);
        expect(emailForm()).toBe(true);
        await click(appleBtn());
        const opts = apple.authorize.mock.calls[0][0];
        expect(opts.clientId).toBe('com.korexf.app');
        expect(opts.scopes).toBe('email name');
        const raw = sb.signInWithIdToken.mock.calls[0][0].nonce;
        expect(await sha256Hex(raw)).toBe(opts.nonce); // Apple got the hash, Supabase the raw
        expect(sb.signInWithIdToken).toHaveBeenCalledWith({ provider: 'apple', token: 'jwt-apple', nonce: raw });
        // Private-relay email: fine, nothing extra to do. The name only exists now: kept.
        expect(sb.updateUser).toHaveBeenCalledWith({ data: { full_name: 'Fabián M.' } });
    });

    it('a repeat login (no name from Apple) never overwrites the stored name', async () => {
        apple.authorize.mockResolvedValue({ response: { identityToken: 'jwt-apple', authorizationCode: 'c', user: 'u', email: null, givenName: null, familyName: null } });
        await render();
        await click(appleBtn());
        expect(sb.signInWithIdToken).toHaveBeenCalled();
        expect(sb.updateUser).not.toHaveBeenCalled();
    });

    it('closing Apple\'s sheet is not an error: nothing is shown, nothing signed in', async () => {
        apple.authorize.mockRejectedValue(Object.assign(new Error('The operation was canceled'), { code: '1001' }));
        await render();
        await click(appleBtn());
        expect(sb.signInWithIdToken).not.toHaveBeenCalled();
        expect(document.body.textContent).not.toContain('No se pudo iniciar sesión con Apple');
    });

    it('web (korexf.com): NO Apple button by default — Google and correo stay', async () => {
        // The Supabase Apple provider is not configured yet: a web button would be broken.
        env.native = false; env.platform = 'web';
        await render();
        expect(appleBtn()).toBeNull();
        expect(googleBtn()).toBe(true);
        expect(emailForm()).toBe(true);
        expect(sb.signInWithOAuth).not.toHaveBeenCalled();
    });

    it('web: only VITE_APPLE_WEB_LOGIN=true turns it on, and then it is Supabase OAuth (no native sheet)', async () => {
        // Intent of the web flow, kept for the day Supabase → Providers → Apple exists.
        // This proves the wiring only — the real OAuth round-trip is NOT tested (no provider).
        vi.stubEnv('VITE_APPLE_WEB_LOGIN', 'true');
        env.native = false; env.platform = 'web';
        await render();
        await click(appleBtn());
        expect(sb.signInWithOAuth).toHaveBeenCalledWith({ provider: 'apple', options: { redirectTo: window.location.origin } });
        expect(apple.authorize).not.toHaveBeenCalled();
    });

    it('Android (Play build): no Apple button, Google stays', async () => {
        env.native = true; env.platform = 'android';
        await render();
        expect(appleBtn()).toBeNull();
        expect(googleBtn()).toBe(true);
        expect(emailForm()).toBe(true);
    });

    it('Android ignores the web flag: still no Apple button', async () => {
        vi.stubEnv('VITE_APPLE_WEB_LOGIN', 'true');
        env.native = true; env.platform = 'android';
        await render();
        expect(appleBtn()).toBeNull();
    });
});

describe('appleAuth helpers', () => {
    it('isAppleLoginOffered: native iOS yes, Android never, web only with the flag exactly "true"', () => {
        expect(isAppleLoginOffered(true, 'ios', undefined)).toBe(true);
        expect(isAppleLoginOffered(true, 'android', 'true')).toBe(false);
        expect(isAppleLoginOffered(false, 'web', undefined)).toBe(false);
        expect(isAppleLoginOffered(false, 'web', '')).toBe(false);
        expect(isAppleLoginOffered(false, 'web', '1')).toBe(false);
        expect(isAppleLoginOffered(false, 'web', 'true')).toBe(true);
    });
    it('appleFullName joins what exists and returns null when Apple sent nothing', () => {
        expect(appleFullName('Fabián', 'Murillo')).toBe('Fabián Murillo');
        expect(appleFullName('Fabián', null)).toBe('Fabián');
        expect(appleFullName(null, null)).toBeNull();
    });
    it('isAppleCanceled knows the 1001 code and cancel messages', () => {
        expect(isAppleCanceled({ code: '1001' })).toBe(true);
        expect(isAppleCanceled(new Error('ASAuthorizationError canceled'))).toBe(true);
        expect(isAppleCanceled(new Error('network down'))).toBe(false);
    });
});
