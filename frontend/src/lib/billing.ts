/**
 * Who charges on this platform (decisión de pagos, 2026-12-12). Each store build MUST use
 * its own billing for digital goods — in those builds no path to the web checkout (Stripe)
 * may exist (no checkout call, no link, no window.open):
 *   android  Google Play Billing (lib/playBilling)
 *   ios      Apple In-App Purchase via RevenueCat (lib/appleBilling) — NEVER Stripe in-app
 *   web      Stripe Managed Payments
 */
import { Capacitor } from '@capacitor/core';

export type BillingProvider = 'google_play' | 'apple_iap' | 'stripe';

export function getBillingProvider(): BillingProvider {
    if (!Capacitor.isNativePlatform()) return 'stripe';
    if (Capacitor.getPlatform() === 'android') return 'google_play';
    if (Capacitor.getPlatform() === 'ios') return 'apple_iap';
    return 'stripe';
}

/** True in a store build (Play or App Store): the UI buys through the store, never Stripe. */
export function isStoreBilling(): boolean {
    return getBillingProvider() !== 'stripe';
}
