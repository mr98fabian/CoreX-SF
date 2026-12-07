import { describe, it, expect, afterEach } from 'vitest';
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { UserAvatar } from './UserAvatar';

(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
let host: HTMLDivElement; let root: Root;
const $ = (id: string) => host.querySelector(`[data-testid="${id}"]`) as HTMLElement | null;
async function render(url: string | null) {
    host = document.createElement('div'); document.body.appendChild(host); root = createRoot(host);
    await act(async () => { root.render(<UserAvatar url={url} email="fabian@example.com" />); });
}
afterEach(() => { act(() => root.unmount()); host.remove(); });

describe('UserAvatar', () => {
    it('shows the photo while it loads', async () => {
        await render('https://lh3.googleusercontent.com/a/photo');
        expect($('user-avatar-img')).not.toBeNull();
    });
    it('an expired photo URL falls back to the initial, not a broken image', async () => {
        await render('https://lh3.googleusercontent.com/a/expired');
        await act(async () => { $('user-avatar-img')!.dispatchEvent(new Event('error')); });
        expect($('user-avatar-img')).toBeNull();
        expect($('user-avatar-initial')!.textContent).toBe('F');
    });
    it('without a photo: the initial', async () => {
        await render(null);
        expect($('user-avatar-initial')!.textContent).toBe('F');
    });
});
