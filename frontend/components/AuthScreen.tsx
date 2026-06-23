/**
 * components/AuthScreen.tsx — Premium login / signup / verify screen
 */
'use client';

import { useState, FormEvent, useRef, KeyboardEvent, ClipboardEvent } from 'react';

type Props = {
  onSignIn: (email: string, password: string) => Promise<{ error: string | null }>;
  onSignUp: (
    email: string,
    password: string
  ) => Promise<{ error: string | null; requiresVerification: boolean; email?: string }>;
  onVerifyEmail: (email: string, otp: string) => Promise<{ error: string | null }>;
  onResendVerification: (email: string) => Promise<{ error: string | null }>;
};

type Mode = 'signin' | 'signup' | 'verify';

// ── OTP digit input component ─────────────────────────────────────────────────
function OtpInput({
  value,
  onChange,
}: {
  value: string;
  onChange: (v: string) => void;
}) {
  const refs = useRef<(HTMLInputElement | null)[]>([]);
  const digits = Array.from({ length: 6 }, (_, i) => value[i] ?? '');

  const focus = (i: number) => refs.current[i]?.focus();

  const update = (idx: number, ch: string) => {
    const next = digits.map((d, i) => (i === idx ? ch : d));
    onChange(next.join(''));
    if (ch && idx < 5) focus(idx + 1);
  };

  const handleKey = (e: KeyboardEvent<HTMLInputElement>, idx: number) => {
    if (e.key === 'Backspace') {
      if (digits[idx]) {
        update(idx, '');
      } else if (idx > 0) {
        focus(idx - 1);
      }
    } else if (e.key === 'ArrowLeft' && idx > 0) {
      focus(idx - 1);
    } else if (e.key === 'ArrowRight' && idx < 5) {
      focus(idx + 1);
    }
  };

  const handlePaste = (e: ClipboardEvent<HTMLInputElement>) => {
    e.preventDefault();
    const pasted = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, 6);
    onChange(pasted.padEnd(6, ''));
    focus(Math.min(pasted.length, 5));
  };

  return (
    <div className="flex gap-2 justify-center">
      {digits.map((d, i) => (
        <input
          key={i}
          ref={(el) => { refs.current[i] = el; }}
          type="text"
          inputMode="numeric"
          maxLength={1}
          value={d}
          onChange={(e) => {
            const ch = e.target.value.replace(/\D/g, '').slice(-1);
            update(i, ch);
          }}
          onKeyDown={(e) => handleKey(e, i)}
          onPaste={handlePaste}
          onFocus={(e) => e.target.select()}
          className="w-10 h-12 text-center text-lg font-bold text-white rounded-xl transition-all duration-200 outline-none"
          style={{
            background: 'rgba(255,255,255,0.04)',
            border: `1px solid ${d ? 'rgba(59,130,246,0.6)' : 'rgba(255,255,255,0.10)'}`,
            boxShadow: d ? '0 0 0 3px rgba(59,130,246,0.12)' : 'none',
          }}
        />
      ))}
    </div>
  );
}

// ── Main component ────────────────────────────────────────────────────────────
export default function AuthScreen({ onSignIn, onSignUp, onVerifyEmail, onResendVerification }: Props) {
  const [mode, setMode] = useState<Mode>('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [otp, setOtp] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const resetForm = (m: Mode) => {
    setMode(m);
    setError(null);
    setNotice(null);
    setOtp('');
  };

  // ── Sign in / Sign up submit ───────────────────────────────────────────────
  const handleAuthSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    setSubmitting(true);

    if (mode === 'signin') {
      const result = await onSignIn(email, password);
      if (result.error) setError(result.error);
    } else {
      const result = await onSignUp(email, password);
      if (result.error) {
        setError(result.error);
      } else if (result.requiresVerification) {
        // Transition to verification step
        setMode('verify');
        setNotice('We sent a 6-digit code to ' + (result.email ?? email));
      }
    }
    setSubmitting(false);
  };

  // ── OTP verification submit ────────────────────────────────────────────────
  const handleVerifySubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (otp.replace(/\D/g, '').length < 6) {
      setError('Please enter the full 6-digit code.');
      return;
    }
    setError(null);
    setSubmitting(true);
    const result = await onVerifyEmail(email, otp.replace(/\D/g, ''));
    if (result.error) setError(result.error);
    setSubmitting(false);
  };

  // ── Resend code ───────────────────────────────────────────────────────────
  const handleResend = async () => {
    setResending(true);
    setError(null);
    const result = await onResendVerification(email);
    if (result.error) {
      setError(result.error);
    } else {
      setNotice('A new code has been sent to ' + email);
    }
    setResending(false);
  };

  // ─────────────────────────────────────────────────────────────────────────
  return (
    <main className="min-h-screen flex items-center justify-center bg-[#060912] px-4 relative overflow-hidden">

      {/* ── Background ─────────────────────────────────────────────────── */}
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute inset-0 bg-grid opacity-100" />
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[700px] h-[700px] rounded-full opacity-[0.06]"
          style={{ background: 'radial-gradient(circle, #3b82f6 0%, transparent 65%)' }} />
        <div className="absolute top-0 inset-x-0 h-px bg-gradient-to-r from-transparent via-blue-500/30 to-transparent" />
      </div>

      <div className="relative z-10 w-full max-w-[360px] animate-slide-up">

        {/* ── Brand ──────────────────────────────────────────────────────── */}
        <div className="flex flex-col items-center mb-8 text-center">
          <div className="w-16 h-16 rounded-2xl mb-5 flex items-center justify-center relative"
            style={{
              background: 'linear-gradient(135deg, rgba(59,130,246,0.15) 0%, rgba(139,92,246,0.15) 100%)',
              border: '1px solid rgba(59,130,246,0.3)',
              boxShadow: '0 0 40px rgba(59,130,246,0.2), inset 0 1px 0 rgba(255,255,255,0.08)',
            }}>
            <svg className="w-8 h-8 text-blue-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M8.25 3v1.5M4.5 8.25H3m18 0h-1.5M4.5 12H3m18 0h-1.5m-15 3.75H3m18 0h-1.5M8.25 19.5V21M12 3v1.5m0 15V21m3.75-18v1.5m0 15V21m-9-1.5h10.5a2.25 2.25 0 002.25-2.25V6.75a2.25 2.25 0 00-2.25-2.25H6.75A2.25 2.25 0 004.5 6.75v10.5a2.25 2.25 0 002.25 2.25zm.75-12h9v9h-9v-9z" />
            </svg>
            <div className="absolute -top-px -right-px w-3 h-3 rounded-full bg-blue-500 opacity-60 blur-sm" />
          </div>

          <h1 className="text-2xl font-extrabold text-white tracking-tight mb-1">
            Kube<span className="gradient-text">AI</span>
          </h1>
          <p className="text-sm text-[var(--text-muted)]">
            {mode === 'signin' && 'Sign in to your dashboard'}
            {mode === 'signup' && 'Create your account'}
            {mode === 'verify' && 'Verify your email'}
          </p>
        </div>

        {/* ── Card ───────────────────────────────────────────────────────── */}
        <div className="rounded-2xl overflow-hidden"
          style={{
            background: 'linear-gradient(135deg, #0d1117 0%, #0f1520 100%)',
            border: '1px solid rgba(255,255,255,0.08)',
            boxShadow: '0 25px 60px rgba(0,0,0,0.5), 0 0 0 1px rgba(255,255,255,0.03) inset',
          }}>
          <div className="h-px bg-gradient-to-r from-transparent via-blue-500/30 to-transparent" />

          <div className="p-6">

            {/* ── Verify step ─────────────────────────────────────────── */}
            {mode === 'verify' ? (
              <form onSubmit={handleVerifySubmit} className="flex flex-col gap-5">
                {/* Envelope icon + hint */}
                <div className="flex flex-col items-center gap-2 mb-1">
                  <div className="w-12 h-12 rounded-full flex items-center justify-center"
                    style={{ background: 'rgba(59,130,246,0.1)', border: '1px solid rgba(59,130,246,0.25)' }}>
                    <svg className="w-5 h-5 text-blue-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M21.75 6.75v10.5a2.25 2.25 0 01-2.25 2.25h-15a2.25 2.25 0 01-2.25-2.25V6.75m19.5 0A2.25 2.25 0 0019.5 4.5h-15a2.25 2.25 0 00-2.25 2.25m19.5 0v.243a2.25 2.25 0 01-1.07 1.916l-7.5 4.615a2.25 2.25 0 01-2.36 0L3.32 8.91a2.25 2.25 0 01-1.07-1.916V6.75" />
                    </svg>
                  </div>
                  <p className="text-xs text-[var(--text-muted)] text-center leading-relaxed">
                    Enter the 6-digit code sent to<br />
                    <span className="text-white font-medium">{email}</span>
                  </p>
                </div>

                {/* OTP boxes */}
                <OtpInput value={otp} onChange={setOtp} />

                {/* Error */}
                {error && (
                  <div className="flex items-start gap-2.5 px-3.5 py-2.5 rounded-xl text-xs text-red-300"
                    style={{ background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.2)' }}>
                    <svg className="w-3.5 h-3.5 text-red-400 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
                    </svg>
                    {error}
                  </div>
                )}

                {/* Notice */}
                {notice && (
                  <div className="flex items-start gap-2.5 px-3.5 py-2.5 rounded-xl text-xs text-emerald-300"
                    style={{ background: 'rgba(16,185,129,0.08)', border: '1px solid rgba(16,185,129,0.2)' }}>
                    <svg className="w-3.5 h-3.5 text-emerald-400 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                    </svg>
                    {notice}
                  </div>
                )}

                {/* Verify button */}
                <button
                  id="verify-btn"
                  type="submit"
                  disabled={submitting || otp.replace(/\D/g, '').length < 6}
                  className="w-full py-3 rounded-xl font-semibold text-sm text-white transition-all duration-200"
                  style={{
                    background: (submitting || otp.replace(/\D/g, '').length < 6)
                      ? 'rgba(59,130,246,0.35)'
                      : 'linear-gradient(135deg, #3b82f6 0%, #2563eb 100%)',
                    border: '1px solid rgba(59,130,246,0.4)',
                    boxShadow: (submitting || otp.replace(/\D/g, '').length < 6) ? 'none' : '0 4px 20px rgba(59,130,246,0.3)',
                    opacity: (submitting || otp.replace(/\D/g, '').length < 6) ? 0.65 : 1,
                  }}
                >
                  {submitting ? (
                    <span className="flex items-center justify-center gap-2">
                      <span className="w-4 h-4 rounded-full border-2 border-white/30 border-t-white animate-spin" />
                      Verifying…
                    </span>
                  ) : (
                    'Verify Email'
                  )}
                </button>

                {/* Resend + back */}
                <div className="flex items-center justify-between text-xs text-[var(--text-muted)]">
                  <button
                    id="resend-code-btn"
                    type="button"
                    disabled={resending}
                    onClick={handleResend}
                    className="hover:text-[var(--text-secondary)] transition-colors disabled:opacity-50"
                  >
                    {resending ? 'Sending…' : 'Resend code'}
                  </button>
                  <button
                    id="back-to-signup-btn"
                    type="button"
                    onClick={() => resetForm('signup')}
                    className="hover:text-[var(--text-secondary)] transition-colors"
                  >
                    ← Back
                  </button>
                </div>
              </form>
            ) : (
              /* ── Sign in / Sign up tabs ─────────────────────────── */
              <>
                {/* Mode tabs */}
                <div className="flex gap-1 mb-6 p-1 rounded-xl" style={{ background: 'rgba(255,255,255,0.04)' }}>
                  {(['signin', 'signup'] as const).map((m) => (
                    <button
                      key={m}
                      onClick={() => { resetForm(m); }}
                      className={`flex-1 py-2 rounded-lg text-xs font-semibold transition-all duration-200 ${
                        mode === m
                          ? 'bg-blue-600 text-white shadow-[0_2px_8px_rgba(59,130,246,0.3)]'
                          : 'text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                      }`}
                    >
                      {m === 'signin' ? 'Sign In' : 'Sign Up'}
                    </button>
                  ))}
                </div>

                <form onSubmit={handleAuthSubmit} className="flex flex-col gap-4">
                  {/* Email */}
                  <div className="flex flex-col gap-1.5">
                    <label className="text-[11px] font-semibold text-[var(--text-muted)] uppercase tracking-widest" htmlFor="auth-email">
                      Email
                    </label>
                    <input
                      id="auth-email"
                      type="email"
                      required
                      autoComplete="email"
                      placeholder="you@example.com"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      className="w-full px-3.5 py-2.5 rounded-xl text-sm text-white placeholder:text-[var(--text-xmuted)] transition-all duration-200"
                      style={{
                        background: 'rgba(255,255,255,0.04)',
                        border: '1px solid rgba(255,255,255,0.08)',
                      }}
                      onFocus={e => { e.currentTarget.style.borderColor = 'rgba(59,130,246,0.5)'; e.currentTarget.style.boxShadow = '0 0 0 3px rgba(59,130,246,0.1)'; }}
                      onBlur={e => { e.currentTarget.style.borderColor = 'rgba(255,255,255,0.08)'; e.currentTarget.style.boxShadow = 'none'; }}
                    />
                  </div>

                  {/* Password */}
                  <div className="flex flex-col gap-1.5">
                    <label className="text-[11px] font-semibold text-[var(--text-muted)] uppercase tracking-widest" htmlFor="auth-password">
                      Password
                    </label>
                    <input
                      id="auth-password"
                      type="password"
                      required
                      autoComplete={mode === 'signin' ? 'current-password' : 'new-password'}
                      placeholder="••••••••"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      className="w-full px-3.5 py-2.5 rounded-xl text-sm text-white placeholder:text-[var(--text-xmuted)] transition-all duration-200"
                      style={{
                        background: 'rgba(255,255,255,0.04)',
                        border: '1px solid rgba(255,255,255,0.08)',
                      }}
                      onFocus={e => { e.currentTarget.style.borderColor = 'rgba(59,130,246,0.5)'; e.currentTarget.style.boxShadow = '0 0 0 3px rgba(59,130,246,0.1)'; }}
                      onBlur={e => { e.currentTarget.style.borderColor = 'rgba(255,255,255,0.08)'; e.currentTarget.style.boxShadow = 'none'; }}
                    />
                  </div>

                  {/* Error */}
                  {error && (
                    <div className="flex items-start gap-2.5 px-3.5 py-2.5 rounded-xl text-xs text-red-300"
                      style={{ background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.2)' }}>
                      <svg className="w-3.5 h-3.5 text-red-400 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
                      </svg>
                      {error}
                    </div>
                  )}

                  {/* Notice */}
                  {notice && (
                    <div className="flex items-start gap-2.5 px-3.5 py-2.5 rounded-xl text-xs text-emerald-300"
                      style={{ background: 'rgba(16,185,129,0.08)', border: '1px solid rgba(16,185,129,0.2)' }}>
                      <svg className="w-3.5 h-3.5 text-emerald-400 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                        <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                      </svg>
                      {notice}
                    </div>
                  )}

                  {/* Submit */}
                  <button
                    id={mode === 'signin' ? 'signin-btn' : 'signup-btn'}
                    type="submit"
                    disabled={submitting}
                    className="w-full py-3 rounded-xl font-semibold text-sm text-white transition-all duration-200 relative overflow-hidden"
                    style={{
                      background: submitting
                        ? 'rgba(59,130,246,0.4)'
                        : 'linear-gradient(135deg, #3b82f6 0%, #2563eb 100%)',
                      border: '1px solid rgba(59,130,246,0.4)',
                      boxShadow: submitting ? 'none' : '0 4px 20px rgba(59,130,246,0.3)',
                      opacity: submitting ? 0.7 : 1,
                    }}
                  >
                    {submitting ? (
                      <span className="flex items-center justify-center gap-2">
                        <span className="w-4 h-4 rounded-full border-2 border-white/30 border-t-white animate-spin" />
                        Please wait…
                      </span>
                    ) : (
                      mode === 'signin' ? 'Sign In' : 'Create Account'
                    )}
                  </button>
                </form>
              </>
            )}
          </div>

          {/* Bottom link */}
          {mode !== 'verify' && (
            <div className="px-6 py-4 border-t text-center" style={{ borderColor: 'rgba(255,255,255,0.05)' }}>
              <button
                id="auth-toggle-btn"
                type="button"
                onClick={() => { resetForm(mode === 'signin' ? 'signup' : 'signin'); }}
                className="text-xs text-[var(--text-muted)] hover:text-[var(--text-secondary)] transition-colors"
              >
                {mode === 'signin'
                  ? "Don't have an account? " + 'Sign up →'
                  : 'Already have an account? Sign in →'}
              </button>
            </div>
          )}
        </div>

        <p className="text-center text-[11px] text-[var(--text-xmuted)] mt-6">
          AI-powered Kubernetes diagnostics
        </p>
      </div>
    </main>
  );
}
