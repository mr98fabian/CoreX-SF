// @vitest-environment jsdom
import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';

let native = false;
vi.mock('@capacitor/core', () => ({ Capacitor: { isNativePlatform: () => native } }));
vi.mock('@capacitor/app', () => ({ App: { getInfo: async () => ({ version: '1.0.9', build: '10' }) } }));
vi.stubGlobal('__APP_VERSION__', '1.0.0');
(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

import { useInstalledVersion } from './useInstalledVersion';

function Probe() { return <span data-testid="v">{useInstalledVersion()}</span>; }

async function renderProbe() {
    const host = document.createElement('div');
    document.body.appendChild(host);
    const root = createRoot(host);
    await act(async () => root.render(<Probe />));
    return { text: () => host.textContent, unmount: () => act(() => root.unmount()) };
}

afterEach(() => { native = false; document.body.innerHTML = ''; });

describe('useInstalledVersion', () => {
    it('native → versionName from App.getInfo (no build code)', async () => {
        native = true;
        const r = await renderProbe();
        expect(r.text()).toBe('1.0.9');
        await r.unmount();
    });
    it('web → build version (__APP_VERSION__)', async () => {
        const r = await renderProbe();
        expect(r.text()).toBe('1.0.0');
        await r.unmount();
    });
});
