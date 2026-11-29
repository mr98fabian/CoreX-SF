/** Misión 26: leaving the demo and signing in for real must work in the same run, without restarting. */
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { act, useEffect } from 'react';
import { createRoot } from 'react-dom/client';

type Listener = (event: string, session: unknown) => void;
const h = vi.hoisted(() => ({
    listener: null as ((event: string, session: unknown) => void) | null,
    subscribed: 0,
    unsubscribed: 0,
    getSession: vi.fn(async () => ({ data: { session: null as unknown } })),
}));
vi.mock('@/lib/supabase', () => ({
    supabase: {
        auth: {
            getSession: h.getSession,
            onAuthStateChange: (cb: Listener) => {
                h.listener = cb;
                h.subscribed += 1;
                return { data: { subscription: { unsubscribe: () => { h.unsubscribed += 1; if (h.listener === cb) h.listener = null; } } } };
            },
        },
    },
}));

import { AuthProvider, useAuth } from './AuthContext';

(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const DEMO_TOKEN = 'demo-stress-test-token';
const DEMO_USER_ID = '00000000-0000-4000-a000-000000000001';
const REAL = { user: { id: 'real-user-1', email: 'real@example.com' } };

const probe: { api: ReturnType<typeof useAuth> | null; renders: Array<{ id?: string; loading: boolean }> } = { api: null, renders: [] };
function Probe() {
    const a = useAuth();
    probe.renders.push({ id: a.user?.id, loading: a.loading });
    useEffect(() => { probe.api = a; });
    return null;
}

async function mount() {
    const root = createRoot(document.createElement('div'));
    await act(async () => root.render(<AuthProvider><Probe /></AuthProvider>));
    return root;
}

beforeEach(() => {
    localStorage.clear();
    h.listener = null; h.subscribed = 0; h.unsubscribed = 0;
    h.getSession.mockClear();
    probe.api = null; probe.renders = [];
    vi.stubGlobal('fetch', vi.fn(async () => new Response('{}')));  // demo re-seed on sign-out
});

describe('AuthProvider: demo → real sign-in in one run', () => {
    it('starts in demo synchronously, without touching Supabase', async () => {
        localStorage.setItem('korex_demo_token', DEMO_TOKEN);
        const root = await mount();
        expect(probe.renders[0]).toEqual({ id: DEMO_USER_ID, loading: false });
        expect(h.getSession).not.toHaveBeenCalled();
        expect(h.listener).toBeNull();
        act(() => root.unmount());
    });

    it('after leaving a demo the app started in, a real SIGNED_IN reaches the context', async () => {
        localStorage.setItem('korex_demo_token', DEMO_TOKEN);
        const root = await mount();
        expect(probe.api!.isDemo).toBe(true);

        await act(async () => probe.api!.signOut());
        expect(probe.api!.isDemo).toBe(false);
        expect(probe.api!.user).toBeNull();
        expect(h.listener).not.toBeNull();  // the bug: nobody was listening here

        await act(async () => h.listener!('SIGNED_IN', REAL));
        expect(probe.api!.user?.id).toBe('real-user-1');
        expect(probe.api!.loading).toBe(false);
        act(() => root.unmount());
    });

    it('entering the demo drops the Supabase listener; leaving it subscribes again', async () => {
        const root = await mount();
        expect(h.subscribed).toBe(1);

        await act(async () => probe.api!.signInAsDemo());
        expect(h.unsubscribed).toBe(1);
        expect(h.listener).toBeNull();
        expect(probe.api!.user?.id).toBe(DEMO_USER_ID);

        await act(async () => probe.api!.signOut());
        expect(h.subscribed).toBe(2);
        await act(async () => h.listener!('SIGNED_IN', REAL));
        expect(probe.api!.user?.id).toBe('real-user-1');
        expect(probe.api!.isDemo).toBe(false);
        act(() => root.unmount());
    });
});
