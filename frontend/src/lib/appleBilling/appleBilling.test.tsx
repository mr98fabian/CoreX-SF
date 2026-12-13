/**
 * Apple IAP in the iOS build (decisión 2026-12-12: en iOS cobra Apple, NUNCA Stripe).
 * GUARDIAN: in native iOS no screen ever calls /api/subscriptions/checkout, opens a window,
 * renders a web-checkout (Stripe) URL or names Google Play (App Review 3.1.1 rejects the
 * first; naming the wrong store is a store-metadata rejection). The server grants, never the app.
 */
import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest';
import { act, type ReactNode } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';

const env = vi.hoisted(() => ({ native: true, platform: 'ios' }));
const rc = vi.hoisted(() => ({
    configure: vi.fn(async () => undefined),
    getOfferings: vi.fn(),
    purchasePackage: vi.fn(),
    restorePurchases: vi.fn(),
}));
vi.mock('@capacitor/core', () => ({
    Capacitor: { isNativePlatform: () => env.native, getPlatform: () => env.platform },
    registerPlugin: () => ({}),
}));
vi.mock('@revenuecat/purchases-capacitor', () => ({ Purchases: rc }));
const apiFetch = vi.fn();
vi.mock('@/lib/api', () => ({ apiFetch: (...a: unknown[]) => apiFetch(...a), API_BASE: '', ApiError: class extends Error {} }));
vi.mock('@/contexts/LanguageContext', () => ({ useLanguage: () => ({ language: 'es', t: (k: string) => k, setLanguage: vi.fn() }) }));
vi.mock('@/hooks/usePageTitle', () => ({ usePageTitle: () => undefined }));
vi.mock('@/hooks/useFormatMoney', () => ({ useFormatMoney: () => ({ formatMoney: (n: number) => `$${n.toFixed(2)}`, formatMoneyShort: (n: number) => `$${Math.round(n)}` }) }));
const toast = vi.fn();
vi.mock('@/components/ui/use-toast', () => ({ useToast: () => ({ toast }) }));
vi.mock('@/features/auth/AuthContext', () => ({ useAuth: () => ({ isDemo: false, user: { id: 'user-uuid-1', email: 'a@b.c', user_metadata: {} }, signOut: vi.fn() }) }));
vi.mock('@/hooks/useOnboarding', () => ({ useOnboarding: () => ({ restart: vi.fn() }) }));
vi.mock('@/lib/supabase', () => ({ supabase: { auth: { updateUser: vi.fn() } } }));
vi.mock('@/components/ConnectAI', () => ({ ConnectAI: () => null }));

import UpgradeModal from '@/components/UpgradeModal';
import PlansPage from '@/features/settings/PlansPage';
import SettingsPage from '@/features/settings/SettingsPage';
import { APPLE_MANAGE_URL, APPLE_PRODUCT_ID } from '@/lib/appleBilling';

(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
vi.stubGlobal('__APP_VERSION__', 'test');

const PACKAGE = {
    identifier: '$rc_annual', packageType: 'ANNUAL', offeringIdentifier: 'default',
    product: { identifier: APPLE_PRODUCT_ID, priceString: '$99.99', introPrice: { price: 0, period: 'P7D' } },
};
const GRANTED = { granted: true, status: 'active', plan: 'freedom', current_period_end: null, store_source: 'apple' };
let status: Record<string, unknown>;

let host: HTMLDivElement | null = null;
let root: Root | null = null;
let qc: QueryClient;
async function settle() { for (let i = 0; i < 4; i++) await act(async () => { await new Promise((r) => setTimeout(r, 0)); }); }
async function render(node: ReactNode) {
    host = document.createElement('div');
    document.body.appendChild(host);
    root = createRoot(host);
    qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    await act(async () => root!.render(<QueryClientProvider client={qc}><MemoryRouter>{node}</MemoryRouter></QueryClientProvider>));
    await settle();
    return document.body;
}
const byTestId = (id: string) => document.querySelector(`[data-testid="${id}"]`) as HTMLElement | null;
const buttonWith = (text: string) => [...document.querySelectorAll('button')].find((b) => b.textContent?.includes(text)) as HTMLButtonElement | undefined;
async function click(el: HTMLElement | undefined | null) { expect(el).toBeTruthy(); await act(async () => el!.click()); await settle(); }
const calls = (url: string) => apiFetch.mock.calls.filter((c) => c[0] === url);

beforeEach(() => {
    env.native = true; env.platform = 'ios';
    status = { plan: 'starter', status: 'active', accounts_limit: 2, source: 'none', grant_plan: null, grant_ends_at: null, checkout_hidden: false, store_source: null };
    rc.getOfferings.mockResolvedValue({ current: { availablePackages: [PACKAGE] } });
    rc.purchasePackage.mockResolvedValue({ customerInfo: {} });
    rc.restorePurchases.mockResolvedValue({ customerInfo: {} });
    apiFetch.mockImplementation(async (url: string) => {
        if (url === '/api/subscriptions/status') return status;
        if (url === '/api/subscriptions/apple/verify') return GRANTED;
        if (url === '/api/subscriptions/checkout') return { checkout_url: 'https://checkout.stripe.com/c/pay/cs_test_x' };
        if (url === '/api/subscriptions/savings-estimate') return { has_data: false, total_debt: 0, daily_interest_all: 0, plans: {}, social_proof: { total_accounts_monitored: 0, total_debt_tracked: 0 } };
        if (url === '/api/velocity/compare') throw new Error('none');
        return {};
    });
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => [{ plan: 'starter', debt_limit: 2 }, { plan: 'freedom', debt_limit: null }] })));
    vi.spyOn(window, 'open').mockImplementation(() => null);
});
afterEach(() => {
    if (root) act(() => root!.unmount());
    root = null; host = null;
    document.body.replaceChildren();
    vi.clearAllMocks();
    vi.unstubAllEnvs();
    window.history.pushState({}, '', '/');
});

function expectNoWebCheckoutPathAndNoPlay() {
    expect(calls('/api/subscriptions/checkout')).toHaveLength(0);
    expect(window.open).not.toHaveBeenCalled();
    expect(document.body.innerHTML.toLowerCase()).not.toMatch(/checkout\.stripe\.com|cs_test_x/);
    expect(document.body.textContent).not.toContain('Google Play'); // iOS never names the other store
}

describe('iOS build: Apple IAP', () => {
    it('UpgradeModal shows Apple\'s localized price, buys with StoreKit and the SERVER verifies/grants', async () => {
        await render(<UpgradeModal open onOpenChange={() => undefined} />);
        const card = byTestId('upgrade-paid')!;
        expect(card.textContent).toContain('$99.99');
        expect(card.textContent).not.toContain('$100');
        await click(buttonWith('billing.start'));
        expect(rc.configure).toHaveBeenCalledWith({ apiKey: 'appl_test_key', appUserID: 'user-uuid-1' });
        expect(rc.purchasePackage).toHaveBeenCalledWith({ aPackage: PACKAGE });
        expect(calls('/api/subscriptions/apple/verify')).toHaveLength(1);
        expect(calls('/api/subscriptions/status').length).toBeGreaterThan(0); // refetched after granting
        expect(toast).toHaveBeenCalledWith({ title: 'billing.active' });
        expectNoWebCheckoutPathAndNoPlay();
    });

    it('a canceled purchase is not an error and verifies nothing', async () => {
        rc.purchasePackage.mockRejectedValue(Object.assign(new Error('canceled'), { code: '1' }));
        await render(<UpgradeModal open onOpenChange={() => undefined} />);
        await click(buttonWith('billing.start'));
        expect(toast).toHaveBeenCalledWith({ title: 'billing.canceled', description: 'billing.canceledDesc' });
        expect(calls('/api/subscriptions/apple/verify')).toHaveLength(0);
        expectNoWebCheckoutPathAndNoPlay();
    });

    it('Ask to Buy (payment pending) says so and never grants locally', async () => {
        rc.purchasePackage.mockRejectedValue(Object.assign(new Error('pending'), { code: '20' }));
        await render(<PlansPage />);
        await click(buttonWith('billing.start'));
        expect(toast).toHaveBeenCalledWith({ title: 'billing.pending', description: 'billing.pendingDesc' });
        expect(calls('/api/subscriptions/apple/verify')).toHaveLength(0);
    });

    it('a store error fails softly without breaking the current plan', async () => {
        rc.purchasePackage.mockRejectedValue(Object.assign(new Error('boom'), { code: '2' }));
        await render(<PlansPage />);
        await click(buttonWith('billing.start'));
        expect(toast).toHaveBeenCalledWith({ title: 'billing.failed', description: 'billing.failedDesc', variant: 'destructive' });
        expect(calls('/api/subscriptions/apple/verify')).toHaveLength(0);
        expectNoWebCheckoutPathAndNoPlay();
    });

    it('Restaurar compras (Apple lo exige visible) re-syncs and the server grants', async () => {
        await render(<PlansPage />);
        await click(byTestId('play-restore'));
        expect(rc.restorePurchases).toHaveBeenCalledTimes(1);
        expect(calls('/api/subscriptions/apple/verify')).toHaveLength(1);
        expect(toast).toHaveBeenCalledWith({ title: 'billing.restored' });
        expectNoWebCheckoutPathAndNoPlay();
    });

    it('restore with nothing active says so, without granting', async () => {
        apiFetch.mockImplementation(async (url: string) => url === '/api/subscriptions/apple/verify'
            ? { granted: false, status: 'none', plan: null, current_period_end: null, store_source: 'apple' }
            : status);
        await render(<PlansPage />);
        await click(byTestId('play-restore'));
        expect(toast).toHaveBeenCalledWith({ title: 'billing.nothingToRestore' });
    });

    it('an App Store subscription shows "Gestionar" to Apple\'s page, never Play\'s or Stripe\'s', async () => {
        status = { ...status, plan: 'freedom', source: 'subscription', store_source: 'apple' };
        await render(<PlansPage />);
        const manage = byTestId('play-manage') as HTMLAnchorElement;
        expect(manage).toBeTruthy();
        expect(manage.href).toContain(APPLE_MANAGE_URL);
        expect(APPLE_MANAGE_URL).toBe('https://apps.apple.com/account/subscriptions');
        expectNoWebCheckoutPathAndNoPlay();
    });

    it('GUARDIAN: PlansPage and the Settings subscription tab buy through Apple, never the web (Stripe) checkout', async () => {
        await render(<PlansPage />);
        expect(document.body.textContent).toContain('$99.99');
        expect(document.body.textContent).not.toContain('Precios en USD');
        await click(buttonWith('billing.start'));
        expect(rc.purchasePackage).toHaveBeenCalledTimes(1);
        expectNoWebCheckoutPathAndNoPlay();
        act(() => root!.unmount()); root = null; document.body.replaceChildren();

        window.history.pushState({}, '', '/dashboard/settings?section=subscription');
        await render(<SettingsPage />);
        expect(byTestId('play-store-actions')).toBeTruthy();
        await click(buttonWith('billing.start'));
        expect(rc.purchasePackage).toHaveBeenCalledTimes(2);
        expectNoWebCheckoutPathAndNoPlay();
    });

    it('FAIL CLOSED: without VITE_REVENUECAT_IOS_KEY the SDK is never configured, nothing is sold and there is no Stripe fallback', async () => {
        vi.stubEnv('VITE_REVENUECAT_IOS_KEY', '');
        await render(<PlansPage />);
        expect(document.body.textContent).toContain('billing.unavailable'); // «El plan aún no está disponible en {store}»
        expect(document.body.textContent).not.toContain('$99.99');
        await click(buttonWith('billing.subscribe')); // no product → no trial line, plain label
        expect(rc.configure).not.toHaveBeenCalled();
        expect(rc.getOfferings).not.toHaveBeenCalled();
        expect(rc.purchasePackage).not.toHaveBeenCalled();
        expect(calls('/api/subscriptions/apple/verify')).toHaveLength(0);
        expect(toast).toHaveBeenCalledWith({ title: 'billing.failed', description: 'billing.failedDesc', variant: 'destructive' });
        expectNoWebCheckoutPathAndNoPlay();
    });

    it('founder / gift (checkout_hidden): nothing is sold, not even through Apple', async () => {
        status = { ...status, plan: 'founder', source: 'grant', checkout_hidden: true };
        await render(<PlansPage />);
        expect(buttonWith('billing.start')).toBeUndefined();
        expect(byTestId('play-store-actions')).toBeNull();
    });
});
