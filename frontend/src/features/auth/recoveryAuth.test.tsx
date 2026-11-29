/** Misión 22: the real AuthProvider turns recovery on with PASSWORD_RECOVERY and off after saving. */
import { describe, it, expect, vi } from 'vitest';
import { act, useEffect } from 'react';
import { createRoot } from 'react-dom/client';

type Listener = (event: string, session: unknown) => void;
const h = vi.hoisted(() => ({
    listener: null as ((event: string, session: unknown) => void) | null,
    updateUser: vi.fn(async (attrs: { password: string }) => ({ data: { attrs }, error: null as unknown })),
}));
vi.mock('@/lib/supabase', () => ({
    supabase: {
        auth: {
            getSession: async () => ({ data: { session: null } }),
            onAuthStateChange: (cb: Listener) => { h.listener = cb; return { data: { subscription: { unsubscribe: () => undefined } } }; },
            updateUser: h.updateUser,
        },
    },
}));

import { AuthProvider, useAuth } from './AuthContext';

(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const probe: { api: ReturnType<typeof useAuth> | null } = { api: null };
function Probe({ onApi }: { onApi: (a: ReturnType<typeof useAuth>) => void }) {
    const a = useAuth();
    useEffect(() => onApi(a));
    return null;
}
const keep = (a: ReturnType<typeof useAuth>) => { probe.api = a; };

describe('AuthProvider recovery state', () => {
    it('PASSWORD_RECOVERY → isRecovery; updatePassword calls updateUser({ password }) and clears it', async () => {
        const host = document.createElement('div');
        const root = createRoot(host);
        await act(async () => root.render(<AuthProvider><Probe onApi={keep} /></AuthProvider>));
        expect(probe.api!.isRecovery).toBe(false);

        await act(async () => h.listener!('PASSWORD_RECOVERY', { user: { id: 'u1' } }));
        expect(probe.api!.isRecovery).toBe(true);

        await act(async () => probe.api!.updatePassword('Secreta-123'));
        expect(h.updateUser).toHaveBeenCalledWith({ password: 'Secreta-123' });
        expect(probe.api!.isRecovery).toBe(false);
        act(() => root.unmount());
    });

    it('a rejected update keeps the user in recovery', async () => {
        h.updateUser.mockResolvedValueOnce({ data: { attrs: { password: 'x' } }, error: { code: 'same_password' } });
        const host = document.createElement('div');
        const root = createRoot(host);
        await act(async () => root.render(<AuthProvider><Probe onApi={keep} /></AuthProvider>));
        await act(async () => h.listener!('PASSWORD_RECOVERY', { user: { id: 'u1' } }));
        await act(async () => { await expect(probe.api!.updatePassword('x')).rejects.toEqual({ code: 'same_password' }); });
        expect(probe.api!.isRecovery).toBe(true);
        act(() => root.unmount());
    });
});
