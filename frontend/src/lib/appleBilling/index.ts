/**
 * TS side of Apple In-App Purchase in the iOS build, through the RevenueCat SDK
 * (@revenuecat/purchases-capacitor). StoreKit shows Apple's own purchase sheet; RevenueCat
 * validates the receipt with Apple. Nothing here grants a plan: after every purchase or
 * restore the app calls POST /api/subscriptions/apple/verify and the SERVER reads the
 * subscriber from RevenueCat and grants (routers/apple_iap.py) — same rule as Play.
 *
 * The SDK is imported lazily so the web and Android bundles never load it.
 */
import { apiFetch } from '@/lib/api';

/** Auto-renewable annual subscription in App Store Connect (trial de 7 días como oferta
 * introductoria). Keep in sync with backend routers/apple_iap.py APPLE_PRODUCT_ID. */
export const APPLE_PRODUCT_ID = 'com.korexf.app.anual';
/** Apple's own subscription management page (Settings → Apple ID → Subscriptions). */
export const APPLE_MANAGE_URL = 'https://apps.apple.com/account/subscriptions';

/** RevenueCat public SDK key for the App Store app (safe to ship; grants nothing).
 * Read at call time so a missing key fails closed per attempt, not per bundle. */
const rcKey = (): string | undefined => import.meta.env.VITE_REVENUECAT_IOS_KEY as string | undefined;

export interface AppleProduct {
    productId: string;
    /** Apple's localized recurring price (e.g. "$99.99"): the only price shown in the iOS flow */
    formattedPrice: string | null;
    /** ISO 8601 period of the free intro offer ("P7D") when the user is eligible */
    trialPeriod: string | null;
}

/** Error codes the flow distinguishes. USER_CANCELED is not a failure; PENDING means Ask to
 * Buy / deferred payment: Apple will confirm later. */
export type AppleErrorCode = 'USER_CANCELED' | 'PENDING' | 'UNAVAILABLE' | 'ERROR';

type RCModule = typeof import('@revenuecat/purchases-capacitor');

let rcModule: Promise<RCModule> | null = null;
let configuredFor: string | null = null;

async function rc(): Promise<RCModule> {
    rcModule ??= import('@revenuecat/purchases-capacitor');
    return rcModule;
}

/** Configures the SDK once per signed-in user. appUserID = the KoreX user id, so RevenueCat's
 * subscriber IS our user and the server can read it by id. No key → the plan card says the
 * store isn't available yet (fail closed, like the backend without config). */
export async function configureApple(userId: string): Promise<void> {
    const apiKey = rcKey();
    if (!apiKey) throw Object.assign(new Error('VITE_REVENUECAT_IOS_KEY is not set'), { code: 'UNAVAILABLE' });
    if (configuredFor === userId) return;
    const { Purchases } = await rc();
    await Purchases.configure({ apiKey, appUserID: userId });
    configuredFor = userId;
}

function annualPackage(offerings: { current: { availablePackages: { product: { identifier: string } }[] } | null }) {
    const packages = offerings.current?.availablePackages ?? [];
    return packages.find((p) => p.product.identifier === APPLE_PRODUCT_ID) ?? packages[0] ?? null;
}

export async function getAppleProduct(userId: string): Promise<AppleProduct> {
    await configureApple(userId);
    const { Purchases } = await rc();
    const offerings = await Purchases.getOfferings();
    const pkg = annualPackage(offerings);
    if (!pkg) throw Object.assign(new Error('no package'), { code: 'UNAVAILABLE' });
    const product = (pkg as { product: { identifier: string; priceString: string; introPrice: { price: number; period: string } | null } }).product;
    return {
        productId: product.identifier,
        formattedPrice: product.priceString || null,
        trialPeriod: product.introPrice && product.introPrice.price === 0 ? product.introPrice.period : null,
    };
}

export function appleErrorCode(e: unknown): AppleErrorCode {
    const err = e as { code?: string | number; message?: string } | null;
    const code = String(err?.code ?? '');
    if (code === 'UNAVAILABLE') return 'UNAVAILABLE';
    if (code === '1') return 'USER_CANCELED';   // PURCHASES_ERROR_CODE.PURCHASE_CANCELLED_ERROR
    if (code === '20') return 'PENDING';        // PURCHASES_ERROR_CODE.PAYMENT_PENDING_ERROR (Ask to Buy)
    return 'ERROR';
}

export interface AppleVerifyResult {
    granted: boolean;
    status: string;
    plan: string | null;
    current_period_end: string | null;
    store_source: 'apple';
}

/** The server decides: it reads the subscriber from RevenueCat and writes the row. */
export async function verifyAppleSubscription(): Promise<AppleVerifyResult> {
    return apiFetch<AppleVerifyResult>('/api/subscriptions/apple/verify', { method: 'POST' });
}

/** Apple's purchase sheet only (the caller verifies on the server afterwards). Throws with
 * code USER_CANCELED / PENDING / ERROR (appleErrorCode) when the purchase doesn't complete. */
export async function purchaseApple(userId: string): Promise<void> {
    await configureApple(userId);
    const { Purchases } = await rc();
    const offerings = await Purchases.getOfferings();
    const pkg = annualPackage(offerings);
    if (!pkg) throw Object.assign(new Error('no package'), { code: 'UNAVAILABLE' });
    await Purchases.purchasePackage({ aPackage: pkg as Parameters<typeof Purchases.purchasePackage>[0]['aPackage'] });
}

/** Restore Purchases (Apple requires the button): StoreKit re-syncs with RevenueCat; the
 * caller then verifies on the server, which grants. */
export async function restoreApple(userId: string): Promise<void> {
    await configureApple(userId);
    const { Purchases } = await rc();
    await Purchases.restorePurchases();
}
