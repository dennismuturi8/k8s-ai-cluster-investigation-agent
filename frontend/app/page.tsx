/**
 * app/page.tsx — Premium dashboard
 */
'use client';

import { useState, useEffect } from 'react';
import { useAuth } from '../hooks/useAuth';
import { useInvestigation } from '../hooks/useInvestigation';
import { useHistory } from '../hooks/useHistory';
import { useClusters } from '../hooks/useClusters';

import AuthScreen from '../components/AuthScreen';
import ClusterSelector from '../components/ClusterSelector';
import ProgressPanel from '../components/ProgressPanel';
import DiagnosisCard from '../components/DiagnosisCard';
import HistoryTable from '../components/HistoryTable';

export default function Home() {
  const { user, loading: authLoading, signIn, signUp, signOut, verifyEmail, resendVerification } = useAuth();
  const { contexts, currentContext, loading: clustersLoading, error: clustersError } = useClusters();
  const { steps, diagnosis, running, error, investigate } = useInvestigation(user?.id ?? null);
  const { history, loading: historyLoading, refresh: refreshHistory } = useHistory(user?.id ?? null);

  const [selectedContext, setSelectedContext] = useState<string | null>(null);

  useEffect(() => {
    if (currentContext && selectedContext === null) {
      setSelectedContext(currentContext);
    }
  }, [currentContext, selectedContext]);

  // ── Auth loading ───────────────────────────────────────────────────────
  if (authLoading) {
    return (
      <main className="min-h-screen flex items-center justify-center bg-[#060912]">
        <div className="flex flex-col items-center gap-4">
          <div className="relative w-10 h-10">
            <div className="absolute inset-0 rounded-full border-2 border-blue-500/20" />
            <div className="absolute inset-0 rounded-full border-2 border-blue-500 border-t-transparent animate-spin" />
          </div>
          <p className="text-[var(--text-muted)] text-sm">Loading…</p>
        </div>
      </main>
    );
  }

  if (!user) return (
    <AuthScreen
      onSignIn={signIn}
      onSignUp={signUp}
      onVerifyEmail={verifyEmail}
      onResendVerification={resendVerification}
    />
  );

  const handleInvestigate = async () => {
    await investigate(null, selectedContext);
    refreshHistory();
  };

  return (
    <main className="min-h-screen bg-[#060912] relative">

      {/* ── Ambient background ─────────────────────────────────────────── */}
      <div className="pointer-events-none fixed inset-0 overflow-hidden">
        {/* Grid */}
        <div className="absolute inset-0 bg-grid opacity-100" />
        {/* Top-left glow orb */}
        <div
          className="absolute -top-40 -left-40 w-[600px] h-[600px] rounded-full opacity-[0.07]"
          style={{ background: 'radial-gradient(circle, #3b82f6 0%, transparent 70%)' }}
        />
        {/* Bottom-right glow orb */}
        <div
          className="absolute -bottom-60 -right-40 w-[700px] h-[700px] rounded-full opacity-[0.05]"
          style={{ background: 'radial-gradient(circle, #8b5cf6 0%, transparent 70%)' }}
        />
        {/* Subtle top line */}
        <div className="absolute top-0 inset-x-0 h-px bg-gradient-to-r from-transparent via-blue-500/30 to-transparent" />
      </div>

      {/* ── Layout ─────────────────────────────────────────────────────── */}
      <div className="relative z-10 max-w-3xl mx-auto px-4 pb-16">

        {/* ── Top nav bar ─────────────────────────────────────────────── */}
        <nav className="flex items-center justify-between py-5">
          <div className="flex items-center gap-3">
            {/* Logo mark */}
            <div className="relative w-9 h-9 rounded-xl flex items-center justify-center"
              style={{
                background: 'linear-gradient(135deg, rgba(59,130,246,0.2) 0%, rgba(139,92,246,0.2) 100%)',
                border: '1px solid rgba(59,130,246,0.3)',
                boxShadow: '0 0 20px rgba(59,130,246,0.15)',
              }}>
              <svg className="w-4.5 h-4.5 text-blue-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M8.25 3v1.5M4.5 8.25H3m18 0h-1.5M4.5 12H3m18 0h-1.5m-15 3.75H3m18 0h-1.5M8.25 19.5V21M12 3v1.5m0 15V21m3.75-18v1.5m0 15V21m-9-1.5h10.5a2.25 2.25 0 002.25-2.25V6.75a2.25 2.25 0 00-2.25-2.25H6.75A2.25 2.25 0 004.5 6.75v10.5a2.25 2.25 0 002.25 2.25zm.75-12h9v9h-9v-9z" />
              </svg>
            </div>
            <div>
              <span className="text-sm font-semibold text-white tracking-tight">KubeAI</span>
              <span className="ml-2 text-[10px] font-medium text-blue-400/70 bg-blue-500/10 border border-blue-500/20 px-1.5 py-0.5 rounded-full">BETA</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* User chip */}
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-full"
              style={{ background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.08)' }}>
              <div className="w-5 h-5 rounded-full bg-gradient-to-br from-blue-500 to-violet-600 flex items-center justify-center text-[9px] font-bold text-white">
                {user.email.charAt(0).toUpperCase()}
              </div>
              <span className="text-xs text-[var(--text-secondary)] max-w-[140px] truncate">{user.email}</span>
            </div>
            <button
              id="signout-btn"
              onClick={signOut}
              className="text-xs text-[var(--text-muted)] hover:text-[var(--text-secondary)] transition-colors px-3 py-1.5 rounded-lg hover:bg-white/[0.04]"
            >
              Sign out
            </button>
          </div>
        </nav>

        {/* ── Hero header ─────────────────────────────────────────────── */}
        <div className="text-center py-8 pb-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full mb-5 text-xs font-medium text-blue-300"
            style={{ background: 'rgba(59,130,246,0.08)', border: '1px solid rgba(59,130,246,0.2)' }}>
            <span className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-pulse" />
            AI-Powered Root Cause Analysis
          </div>
          <h1 className="text-4xl font-extrabold tracking-tight mb-3" style={{ lineHeight: 1.1 }}>
            <span className="gradient-text">Investigate</span>
            <span className="text-white"> Your Cluster</span>
          </h1>
          <p className="text-[var(--text-secondary)] text-base max-w-md mx-auto">
            Select a cluster, trigger an investigation, and let AI pinpoint the root cause instantly.
          </p>
        </div>

        <div className="flex flex-col gap-4">

          {/* ── Cluster Selector ──────────────────────────────────────── */}
          <div className="animate-slide-up" style={{ animationDelay: '0ms' }}>
            <ClusterSelector
              contexts={contexts}
              selected={selectedContext}
              loading={clustersLoading}
              error={clustersError}
              onSelect={setSelectedContext}
            />
          </div>

          {/* ── Investigate CTA ───────────────────────────────────────── */}
          <div className="animate-slide-up" style={{ animationDelay: '60ms' }}>
            <div className="rounded-2xl overflow-hidden relative"
              style={{
                background: 'linear-gradient(135deg, #0d1117 0%, #111827 100%)',
                border: '1px solid rgba(255,255,255,0.07)',
              }}>
              {/* Top accent line */}
              <div className="absolute top-0 inset-x-0 h-px bg-gradient-to-r from-transparent via-blue-500/40 to-transparent" />

              <div className="px-6 py-7 flex flex-col sm:flex-row items-center justify-between gap-5">
                <div>
                  <h2 className="text-base font-semibold text-white mb-1">
                    {selectedContext ? (
                      <>Cluster: <span className="font-mono text-blue-300 text-sm">{selectedContext}</span></>
                    ) : (
                      'No cluster selected'
                    )}
                  </h2>
                  <p className="text-sm text-[var(--text-muted)]">
                    Collects evidence → AI reasoning → root cause + fix
                  </p>
                </div>

                <button
                  id="investigate-cluster-btn"
                  onClick={handleInvestigate}
                  disabled={running || !selectedContext}
                  className="flex-shrink-0 relative group"
                  style={{ minWidth: 180 }}
                >
                  {/* Glow ring */}
                  <span className={`absolute inset-0 rounded-xl transition-all duration-300 ${running || !selectedContext ? '' : 'group-hover:shadow-[0_0_30px_rgba(59,130,246,0.5)]'}`} />
                  <span className={`
                    relative flex items-center justify-center gap-2.5 px-6 py-3.5 rounded-xl
                    font-semibold text-sm text-white w-full
                    transition-all duration-200
                    ${running || !selectedContext
                      ? 'opacity-50 cursor-not-allowed bg-blue-700/50 border border-blue-600/30'
                      : 'bg-gradient-to-r from-blue-600 to-blue-500 border border-blue-400/30 hover:from-blue-500 hover:to-blue-400 shadow-[0_4px_20px_rgba(59,130,246,0.3)]'
                    }
                  `}>
                    {running ? (
                      <>
                        <span className="w-4 h-4 rounded-full border-2 border-white/30 border-t-white animate-spin" />
                        Investigating…
                      </>
                    ) : (
                      <>
                        <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                          <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-5.197-5.197m0 0A7.5 7.5 0 105.196 15.803a7.5 7.5 0 0010.607 10.607z" />
                        </svg>
                        Investigate Cluster
                      </>
                    )}
                  </span>
                </button>
              </div>
            </div>
          </div>

          {/* ── Error banner ──────────────────────────────────────────── */}
          {error && (
            <div className="animate-slide-up rounded-2xl overflow-hidden"
              style={{
                background: 'rgba(239,68,68,0.06)',
                border: '1px solid rgba(239,68,68,0.2)',
              }}>
              <div className="flex items-start gap-4 px-5 py-4">
                <div className="w-8 h-8 rounded-lg flex-shrink-0 flex items-center justify-center"
                  style={{ background: 'rgba(239,68,68,0.12)' }}>
                  <svg className="w-4 h-4 text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z" />
                  </svg>
                </div>
                <div>
                  <p className="text-sm font-semibold text-red-400 mb-1">Investigation Failed</p>
                  <p className="text-sm text-red-300/70 whitespace-pre-line leading-relaxed">{error}</p>
                </div>
              </div>
            </div>
          )}

          {/* ── Progress Panel ────────────────────────────────────────── */}
          <ProgressPanel steps={steps} running={running} />

          {/* ── Diagnosis Card ────────────────────────────────────────── */}
          {diagnosis && (
            <div className="animate-slide-up">
              <DiagnosisCard diagnosis={diagnosis} />
            </div>
          )}

          {/* ── History Table ─────────────────────────────────────────── */}
          <div className="animate-slide-up" style={{ animationDelay: '120ms' }}>
            <HistoryTable history={history} loading={historyLoading} />
          </div>

        </div>
      </div>
    </main>
  );
}
