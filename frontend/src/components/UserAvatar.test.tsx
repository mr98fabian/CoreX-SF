import { describe, it, expect, afterEach } from 'vitest';
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { UserAvatar } from './UserAvatar';

(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let host: HTMLDivElement | null = null;
let root: Root;

async function render(props: React.ComponentProps<typeof UserAvatar>) {
    host = document.createElement('div');
    document.body.appendChild(host);
    root = createRoot(host);
    await act(async () => root.render(<UserAvatar {...props} />));
    return host;
}
function unmount() {
    if (host) { act(() => root.unmount()); document.body.removeChild(host); host = null; }
}

describe('UserAvatar', () => {
    afterEach(() => unmount());

    it('shows img when avatarUrl is provided', async () => {
        await render({ avatarUrl: 'https://example.com/avatar.jpg', name: 'Juan Pérez' });
        expect(host!.querySelector('[data-testid="user-avatar-img"]')).not.toBeNull();
        expect(host!.querySelector('[data-testid="user-avatar-fallback"]')).toBeNull();
    });

    it('shows initials fallback when no avatarUrl', async () => {
        await render({ name: 'Juan Pérez' });
        const fallback = host!.querySelector('[data-testid="user-avatar-fallback"]');
        expect(fallback).not.toBeNull();
        expect(fallback!.textContent).toBe('JP');
    });

    it('shows initials fallback when image fails to load (onError)', async () => {
        await render({ avatarUrl: 'https://expired.example.com/avatar.jpg', name: 'Ana García' });
        expect(host!.querySelector('[data-testid="user-avatar-img"]')).not.toBeNull();
        // Simulate image load error
        const img = host!.querySelector('img')!;
        await act(async () => img.dispatchEvent(new Event('error')));
        expect(host!.querySelector('[data-testid="user-avatar-fallback"]')).not.toBeNull();
        expect(host!.querySelector('[data-testid="user-avatar-fallback"]')!.textContent).toBe('AG');
        expect(host!.querySelector('[data-testid="user-avatar-img"]')).toBeNull();
    });

    it('single-word name uses first letter; email prefix works', async () => {
        await render({ name: 'fabian@test.com' });
        expect(host!.querySelector('[data-testid="user-avatar-fallback"]')!.textContent).toBe('F');
    });
});
