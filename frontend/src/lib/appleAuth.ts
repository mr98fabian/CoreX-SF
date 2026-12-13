/**
 * Sign in with Apple (pedido 2026-12-12; App Review 4.8 exige ofrecerlo si hay login de
 * Google). Two doors:
 *   iOS nativo  the system sheet (@capacitor-community/apple-sign-in, imported lazily so the
 *               web/Android bundles never load it) → supabase.auth.signInWithIdToken. No
 *               browser, no redirect: this is the flow Apple approves without friction.
 *   web         supabase.auth.signInWithOAuth({ provider: 'apple' }), like Google — only
 *               offered when VITE_APPLE_WEB_LOGIN=true (see isAppleLoginOffered).
 *
 * Nonce: Apple's request takes SHA-256(rawNonce); Supabase verifies the RAW nonce against
 * the token's hashed claim — mixing them up fails the sign-in.
 *
 * MANUAL (Supabase → Authentication → Providers → Apple), when the Developer account exists:
 * Services ID + .p8 key + Team ID for the web flow, and com.korexf.app in "Client IDs" for
 * the native token. See the mission report.
 */

/**
 * Who sees «Continuar con Apple» (fix 2026-12-13, PR #44):
 *   - iOS nativo: always (App Review 4.8).
 *   - Android (Play build): never.
 *   - web (korexf.com): OFF by default. The web flow needs the Apple provider configured in
 *     Supabase (Services ID + Team ID + Key ID + .p8), which does not exist yet; without it
 *     the button would be broken. To turn it on, once Supabase → Providers → Apple is
 *     enabled and tested, set VITE_APPLE_WEB_LOGIN=true in the web build (Vercel) and
 *     redeploy. Any other value (or unset) keeps it hidden.
 */
export function isAppleLoginOffered(
    isNative: boolean,
    platform: string,
    webFlag: string | undefined = import.meta.env.VITE_APPLE_WEB_LOGIN as string | undefined,
): boolean {
    if (isNative) return platform === 'ios';
    return webFlag === 'true';
}

/** Native flow: the app's own bundle id is the token audience Apple issues. */
export const APPLE_BUNDLE_ID = 'com.korexf.app';

export interface AppleNativeCredential {
    identityToken: string;
    /** Nonce Supabase verifies (the raw one, not the hash Apple got) */
    rawNonce: string;
    /** Apple sends the name ONLY on the FIRST authorization; afterwards it's null */
    fullName: string | null;
}

export function makeRawNonce(): string {
    const bytes = new Uint8Array(32);
    crypto.getRandomValues(bytes);
    return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
}

export async function sha256Hex(value: string): Promise<string> {
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(value));
    return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, '0')).join('');
}

/** "name" scope: Apple hands givenName/familyName apart from the token, first login only. */
export function appleFullName(given: string | null, family: string | null): string | null {
    const name = [given, family].filter(Boolean).join(' ').trim();
    return name || null;
}

/** The user closed Apple's sheet: not an error, nothing to show. */
export function isAppleCanceled(e: unknown): boolean {
    const err = e as { code?: string | number; message?: string } | null;
    return String(err?.code ?? '') === '1001' || /canceled|cancelled/i.test(err?.message ?? '');
}

/** Apple's native sheet. Throws on failure; cancel is detectable with isAppleCanceled. */
export async function nativeAppleAuthorize(): Promise<AppleNativeCredential> {
    const { SignInWithApple } = await import('@capacitor-community/apple-sign-in');
    const rawNonce = makeRawNonce();
    const { response } = await SignInWithApple.authorize({
        clientId: APPLE_BUNDLE_ID,
        redirectURI: 'https://korexf.com/login', // unused by the native sheet; required by the API
        scopes: 'email name',
        nonce: await sha256Hex(rawNonce),
    });
    if (!response?.identityToken) throw new Error('Apple returned no identity token');
    return {
        identityToken: response.identityToken,
        rawNonce,
        fullName: appleFullName(response.givenName, response.familyName),
    };
}
