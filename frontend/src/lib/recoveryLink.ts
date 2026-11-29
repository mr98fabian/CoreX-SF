/**
 * Password-reset links come back as `…#access_token=…&type=recovery`. supabase-js reads and clears
 * that hash while it starts, and its PASSWORD_RECOVERY event can fire before React subscribes, so
 * the hash is read here, once, when the module loads (lib/supabase imports this before createClient).
 */
export function isRecoveryHash(hash: string): boolean {
    return new URLSearchParams(hash.replace(/^#/, '')).get('type') === 'recovery';
}

export const arrivedFromRecoveryLink: boolean =
    typeof window !== 'undefined' && isRecoveryHash(window.location.hash);
