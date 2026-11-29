import type { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from './AuthContext';

export const RESET_PASSWORD_PATH = '/reset-password';

/**
 * A password-reset link signs the user in. Until the new password is saved, every route leads to
 * the reset screen — wherever Supabase sent them back (`/login`, or the Site URL `/` when
 * `/reset-password` is not in the Redirect URLs list).
 */
export default function RecoveryGate({ children }: { children: ReactNode }) {
    const { isRecovery } = useAuth();
    const { pathname } = useLocation();
    if (isRecovery && pathname !== RESET_PASSWORD_PATH) return <Navigate to={RESET_PASSWORD_PATH} replace />;
    return <>{children}</>;
}
