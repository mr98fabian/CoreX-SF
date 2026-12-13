import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Suspense, lazy } from "react";
import LandingGate from "@/features/landing/LandingGate";
import ErrorBoundary from "@/features/error/ErrorBoundary";

// Route-level code splitting: visitors on the landing page don't download
// the dashboard bundle (recharts, forms, etc.) and vice versa.
const DashboardLayout = lazy(() => import("@/layouts/DashboardLayout"));
const AccountsPage = lazy(() => import("@/features/accounts/AccountsPage"));
const ActionPlanPage = lazy(() => import("@/features/actionplan/ActionPlanPage"));
const AnalyticsPage = lazy(() => import("@/features/analytics/AnalyticsPage"));
const RankingsPage = lazy(() => import("@/features/rankings/RankingsPage"));
const JudgePage = lazy(() => import("@/features/judge/JudgePage"));
const MoneyClockPage = lazy(() => import("@/features/moneyclock/MoneyClockPage"));
const GoalsPage = lazy(() => import("@/features/goals/GoalsPage"));
const HomePage = lazy(() => import("@/features/home/HomePage"));
const CalendarPage = lazy(() => import("@/features/home/CalendarPage"));
const AccountsStagePage = lazy(() => import("@/features/accounts/AccountsStagePage"));
const ActivityPage = lazy(() => import("@/features/activity/ActivityPage"));
const SubscriptionsPage = lazy(() => import("@/features/subscriptions/SubscriptionsPage"));
const AttackPage = lazy(() => import("@/features/attack/AttackPage"));
const SettingsHome = lazy(() => import("@/features/settings/SettingsHome"));
const PlansPage = lazy(() => import("@/features/settings/PlansPage"));
const IAGuidePage = lazy(() => import("@/features/settings/IAGuidePage"));
const SettingsPage = lazy(() => import("@/features/settings/SettingsPage"));
const LoginPage = lazy(() => import("@/features/auth/LoginPage"));
const ResetPasswordPage = lazy(() => import("@/features/auth/ResetPasswordPage"));
const TermsOfServicePage = lazy(() => import("@/features/legal/TermsOfServicePage"));
const CalculadoraPage = lazy(() => import("@/features/calculadora/CalculadoraPage"));
const PrivacyPolicyPage = lazy(() => import("@/features/legal/PrivacyPolicyPage"));
const NotFoundPage = lazy(() => import("@/features/error/NotFoundPage"));
const ConsentPage = lazy(() => import("@/features/oauth/ConsentPage"));
const ConectaPage = lazy(() => import("@/features/oauth/ConectaPage"));
const MyAccountPage = lazy(() => import("@/features/settings/MyAccountPage"));
const DeleteAccountInfoPage = lazy(() => import("@/features/account/DeleteAccountInfoPage"));
import LoadingScreen from "@/components/LoadingScreen";
import { AuthProvider } from "@/features/auth/AuthContext";
import ProtectedRoute from "@/features/auth/ProtectedRoute";
import RecoveryGate from "@/features/auth/RecoveryGate";
import { LanguageProvider } from "@/contexts/LanguageContext";
import { ThemeProvider } from "@/contexts/ThemeContext";
import { NotificationProvider } from "@/contexts/NotificationContext";

import { Toaster } from "@/components/ui/toaster";
import { Opening } from "@/components/kx/Opening";
import { useCapacitor } from "@/hooks/useCapacitor";
import { useVersionCheck } from "@/hooks/useVersionCheck";
import { ApkUpdateBanner } from "@/components/ApkUpdateBanner";
import { PlayPurchaseWatcher } from "@/components/PlayPurchaseWatcher";
import { PushSetup } from "@/components/PushSetup";

/** Inner shell — lives inside BrowserRouter so hooks like useNavigate work */
function AppShell() {
  // Initialize native Capacitor behavior (no-op on web)
  useCapacitor();

  // Poll for new app versions and prompt reload when stale (prod only)
  useVersionCheck();

  return (
    <ThemeProvider>
      <LanguageProvider>
        <AuthProvider>
          <NotificationProvider>
            <PlayPurchaseWatcher />
            <PushSetup />
            <Suspense fallback={<LoadingScreen />}>
              <RecoveryGate>
              <Routes>
                {/* Landing page — web only, redirects native/auth users */}
                <Route path="/" element={<LandingGate />} />
                {/* Shareable pricing URL: the landing, scrolled to its plans (own OG/canonical, src/seo/pages.ts) */}
                <Route path="/planes" element={<LandingGate signedInTo="/dashboard/settings/plans" />} />

                {/* Public routes */}
                <Route path="/login" element={<LoginPage />} />
                <Route path="/reset-password" element={<ResetPasswordPage />} />
                <Route path="/terms" element={<TermsOfServicePage />} />
                {/* Public debt calculator — funnel trust step (misión 37) */}
                <Route path="/calculadora" element={<CalculadoraPage />} />
                <Route path="/privacy" element={<PrivacyPolicyPage />} />
                {/* Connect an assistant by link (remote MCP + OAuth) */}
                <Route path="/conecta" element={<ConectaPage />} />
                <Route path="/oauth/consent" element={<ConsentPage />} />
                {/* How to delete the account (the URL declared in Play Console) */}
                <Route path="/eliminar-cuenta" element={<DeleteAccountInfoPage />} />

                {/* Protected dashboard routes */}
                <Route
                  path="/dashboard"
                  element={
                    <ProtectedRoute>
                      <DashboardLayout />
                    </ProtectedRoute>
                  }
                >
                  <Route index element={<HomePage />} />
                  <Route path="calendar" element={<CalendarPage />} />
                  <Route path="panel" element={<Navigate to="/dashboard" replace />} />
                  <Route path="action-plan" element={<AttackPage />} />
                  <Route path="action-plan/full" element={<ActionPlanPage />} />
                  <Route path="accounts" element={<AccountsStagePage />} />
                  <Route path="accounts/manage" element={<AccountsPage />} />
                  <Route path="subscriptions" element={<SubscriptionsPage />} />
                  <Route path="activity" element={<ActivityPage />} />
                  <Route path="analytics" element={<AnalyticsPage />} />
                  <Route path="rankings" element={<RankingsPage />} />
                  <Route path="judge" element={<JudgePage />} />
                  <Route path="money-clock" element={<MoneyClockPage />} />
                  <Route path="goals" element={<GoalsPage />} />
                  <Route path="settings" element={<SettingsHome />} />
                  <Route path="settings/plans" element={<PlansPage />} />
                  <Route path="settings/cuenta" element={<MyAccountPage />} />
                  <Route path="settings/ia" element={<IAGuidePage />} />
                  <Route path="settings/advanced" element={<SettingsPage />} />
                </Route>

                {/* 404 — Raccoon says hi 🦝 */}
                <Route path="*" element={<NotFoundPage />} />
              </Routes>
              </RecoveryGate>
            </Suspense>
            <Toaster />
            {/* Misión 18: the 1 s opening over the app, which is already mounted underneath */}
            <Opening pathname={window.location.pathname} />
            <ApkUpdateBanner />
          </NotificationProvider>
        </AuthProvider>
      </LanguageProvider>
    </ThemeProvider>
  );
}

function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <AppShell />
      </BrowserRouter>
    </ErrorBoundary>
  );
}

export default App;
