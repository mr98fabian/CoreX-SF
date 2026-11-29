/**
 * "Acerca de" shows the installed version: in the Android app App.getInfo() (same source as the
 * menu), on the web the bundle's __APP_VERSION__ (package.json, which never moves: it showed
 * v1.0.0 on 1.0.10).
 */
import { describe, it, expect, vi, afterEach } from 'vitest';
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';

const env = vi.hoisted(() => ({ native: true }));
vi.mock('@capacitor/core', () => ({ Capacitor: { isNativePlatform: () => env.native } }));
const getInfo = vi.hoisted(() => vi.fn(async () => ({ version: '1.0.11', build: '12' })));
vi.mock('@capacitor/app', () => ({ App: { getInfo } }));
vi.stubGlobal('__APP_VERSION__', '1.0.0');

import { useInstalledVersion } from './useInstalledVersion';

(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
let host: HTMLDivElement; let root: Root;
function Probe() { return <span data-testid="v">{useInstalledVersion()}</span>; }
async function render() {
    host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
    await act(async () => { root.render(<Probe />); });
    await act(async () => { await new Promise((r) => setTimeout(r, 0)); });
    return host.querySelector('[data-testid="v"]')!.textContent;
}
afterEach(() => { act(() => root.unmount()); host.remove(); getInfo.mockClear(); });

describe('useInstalledVersion', () => {
    it('in the Android app: the installed versionName, not package.json', async () => {
        env.native = true;
        expect(await render()).toBe('1.0.11');
    });
    it('on the web: the bundle version, without asking the native side', async () => {
        env.native = false;
        expect(await render()).toBe('1.0.0');
        expect(getInfo).not.toHaveBeenCalled();
    });
    it('if App.getInfo fails, it keeps the bundle version instead of breaking', async () => {
        env.native = true;
        getInfo.mockImplementationOnce(async () => { throw new Error('no plugin'); });
        expect(await render()).toBe('1.0.0');
    });
});
