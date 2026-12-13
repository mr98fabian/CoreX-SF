import { createContext, useContext, useEffect, useState, useCallback, type ReactNode } from 'react';
import type { User, Session } from '@supabase/supabase-js';
import { supabase } from '@/lib/supabase';
import { setDemoToken, clearDemoToken, getDemoToken } from '@/lib/api';
import { Capacitor } from '@capacitor/core';
import { App as CapApp } from '@capacitor/app';
import { NATIVE_AUTH_REDIRECT, completeNativeOAuth } from '@/lib/nativeAuth';
import { dismissKeyboard } from '@/lib/keyboard';
import { arrivedFromRecoveryLink } from '@/lib/recoveryLink';

// Demo mode constants — must match backend
const DEMO_TOKEN = 'demo-stress-test-token';
const DEMO_USER_ID = '00000000-0000-4000-a000-000000000001';
const API_BASE = import.meta.env.VITE_API_URL || (import.meta.env.DEV ? 'http://localhost:8001' : '');

interface AuthContextType {
    user: User | null;
    session: Session | null;
    loading: boolean;
    isDemo: boolean;
    /** Signed in through a password-reset link: the new password is still to be set. */
    isRecovery: boolean;
    signInWithGoogle: () => Promise<void>;
    signInWithApple: () => Promise<void>;
    signInWithPassword: (email: string, password: string) => Promise<void>;
    signUp: (email: string, password: string, fullName: string) => Promise<{ confirmEmail: boolean }>;
    resetPassword: (email: string) => Promise<void>;
    updatePassword: (password: string) => Promise<void>;
    signInAsDemo: () => Promise<void>;
    signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

/**
 * Seeds the demo sandbox with the relatable example persona (María, ~$35K debt).
 * Uses raw fetch (not apiFetch) to avoid circular dependency issues
 * and because we need to call this before auth state is fully set.
 */
async function seedDemoData(): Promise<void> {
    try {
        await fetch(`${API_BASE}/api/demo/seed`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${DEMO_TOKEN}`,
                'Content-Type': 'application/json',
            },
        });
    } catch (err) {
        // Seed failure is non-blocking — user can still explore with existing data
        console.warn('[KoreX] Demo seed failed (non-blocking):', err);
    }
}

/**
 * Restore demo session from localStorage — instant, no re-seed.
 * Seed only happens on login (LoginPage) and signOut (cleanup).
 */
function restoreDemoUser(): User | null {
    if (getDemoToken() !== DEMO_TOKEN) return null;
    return {
        id: DEMO_USER_ID,
        email: 'maria@demo.korex.io',
        user_metadata: { full_name: 'María González (Demo)' },
    } as unknown as User;
}

export function AuthProvider({ children }: { children: ReactNode }) {
    // Demo session restores synchronously via lazy initializers (no flash, no extra render)
    const [user, setUser] = useState<User | null>(restoreDemoUser);
    const [session, setSession] = useState<Session | null>(null);
    const [isDemo, setIsDemo] = useState(() => getDemoToken() === DEMO_TOKEN);
    const [loading, setLoading] = useState(() => getDemoToken() !== DEMO_TOKEN);
    const [isRecovery, setIsRecovery] = useState(arrivedFromRecoveryLink);

    // Supabase auth wiring, live only outside the demo: it re-runs when the user leaves the demo,
    // so a real sign-in in the same run reaches the app (misión 26). The demo itself stays the
    // synchronous fast path above, with no Supabase listener.
    useEffect(() => {
        if (isDemo) return;
        let cancelled = false;

        supabase.auth.getSession().then(({ data: { session: currentSession } }) => {
            if (cancelled) return;  // entered the demo before this resolved: don't clobber it
            setSession(currentSession);
            setUser(currentSession?.user ?? null);
            setLoading(false);
        });

        const { data: { subscription } } = supabase.auth.onAuthStateChange(
            (event, newSession) => {
                if (event === 'PASSWORD_RECOVERY') setIsRecovery(true);
                if (event === 'SIGNED_OUT') setIsRecovery(false);
                setSession(newSession);
                setUser(newSession?.user ?? null);
                setLoading(false);
            }
        );

        return () => { cancelled = true; subscription.unsubscribe(); };
    }, [isDemo]);

    // APK: Google returns to korex://auth-callback (AndroidManifest intent-filter);
    // finish the session here so the user lands back in the app, signed in.
    useEffect(() => {
        if (!Capacitor.isNativePlatform()) return;
        const finish = (url?: string | null) => {
            if (url) completeNativeOAuth(url, supabase.auth).catch((e) => console.error('Google sign-in failed:', e));
        };
        CapApp.getLaunchUrl().then((r) => finish(r?.url)).catch(() => undefined); // cold start from the link
        const sub = CapApp.addListener('appUrlOpen', ({ url }) => finish(url));
        return () => { sub.then((h) => h.remove()).catch(() => undefined); };
    }, []);

    const signInWithGoogle = useCallback(async () => {
        if (Capacitor.isNativePlatform()) {
            // The WebView can't receive the redirect: ask for the URL and open it in the
            // system browser; Google comes back through the korex:// deep link.
            const { data, error } = await supabase.auth.signInWithOAuth({
                provider: 'google',
                options: { redirectTo: NATIVE_AUTH_REDIRECT, skipBrowserRedirect: true },
            });
            if (error) throw error;
            dismissKeyboard(); // leaving for the system browser: close the keyboard first
            if (data?.url) window.location.href = data.url; // external https → Capacitor hands it to the browser
            return;
        }
        const { error } = await supabase.auth.signInWithOAuth({
            provider: 'google',
            options: {
                redirectTo: window.location.origin,
            },
        });
        if (error) throw error;
    }, []);

    // Sign in with Apple (App Review 4.8: ofrecer Google obliga a ofrecer Apple). iOS: the
    // native sheet + signInWithIdToken — no browser, no redirect. Web: OAuth like Google, only
    // reachable when VITE_APPLE_WEB_LOGIN=true (LoginPage hides it otherwise).
    const signInWithApple = useCallback(async () => {
        if (Capacitor.isNativePlatform() && Capacitor.getPlatform() === 'ios') {
            const { nativeAppleAuthorize } = await import('@/lib/appleAuth');
            const cred = await nativeAppleAuthorize();
            const { data, error } = await supabase.auth.signInWithIdToken({
                provider: 'apple', token: cred.identityToken, nonce: cred.rawNonce,
            });
            if (error) throw error;
            // Apple sends the name ONLY on the first authorization and it's not inside the
            // token (a private-relay email says nothing useful): keep it or it's lost forever.
            if (cred.fullName && !data.user?.user_metadata?.full_name) {
                await supabase.auth.updateUser({ data: { full_name: cred.fullName } }).catch(() => undefined);
            }
            return;
        }
        const { error } = await supabase.auth.signInWithOAuth({
            provider: 'apple',
            options: { redirectTo: window.location.origin },
        });
        if (error) throw error;
    }, []);

    const signInWithPassword = useCallback(async (email: string, password: string) => {
        const { error } = await supabase.auth.signInWithPassword({ email, password });
        if (error) throw error;
    }, []);

    const signUp = useCallback(async (email: string, password: string, fullName: string) => {
        const { data, error } = await supabase.auth.signUp({
            email,
            password,
            options: {
                data: { full_name: fullName },
                emailRedirectTo: window.location.origin,
            },
        });
        if (error) throw error;

        // Supabase returns a user with identities = [] if email already exists
        // but confirmation is required. Check if we need email confirmation.
        const confirmEmail = !data.session;
        return { confirmEmail };
    }, []);

    const resetPassword = useCallback(async (email: string) => {
        const { error } = await supabase.auth.resetPasswordForEmail(email, {
            redirectTo: `${window.location.origin}/reset-password`,
        });
        if (error) throw error;
    }, []);

    const updatePassword = useCallback(async (password: string) => {
        const { error } = await supabase.auth.updateUser({ password });
        if (error) throw error;
        setIsRecovery(false);
    }, []);

    // ── Demo Mode: 1-click login with pre-loaded test data ──
    const signInAsDemo = useCallback(async () => {
        // Set the demo token in localStorage so apiFetch uses it
        setDemoToken(DEMO_TOKEN);

        // Create a synthetic user object for the frontend
        const demoUser = {
            id: DEMO_USER_ID,
            email: 'maria@demo.korex.io',
            user_metadata: { full_name: 'María González (Demo)' },
        } as unknown as User;

        setUser(demoUser);
        setIsDemo(true);
        setLoading(false);
    }, []);

    const signOut = useCallback(async () => {
        // If demo mode: clear state instantly, re-seed in background
        if (isDemo) {
            clearDemoToken();
            setIsDemo(false);
            setUser(null);
            setSession(null);
            // Fire-and-forget: restore original data for the next demo visitor
            seedDemoData().catch(() => { });
            return;
        }
        // This phone stops receiving the user's push notices (needs the session, so first)
        await import('@/lib/push').then((m) => m.clearPushToken()).catch(() => undefined);
        const { error } = await supabase.auth.signOut();
        if (error) throw error;
    }, [isDemo]);

    return (
        <AuthContext.Provider value={{
            user, session, loading, isDemo, isRecovery,
            signInWithGoogle, signInWithApple, signInWithPassword, signUp, resetPassword, updatePassword,
            signInAsDemo, signOut,
        }}>
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
}
