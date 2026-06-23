/**
 * hooks/useAuth.ts
 * ----------------
 * Custom React hook for InsForge authentication.
 *
 * Provides:
 *   - current user + loading state
 *   - signIn / signUp / signOut helpers
 */
'use client';

import { useState, useEffect, useCallback } from 'react';
import { insforge } from '../lib/insforge';

// Use the SDK's own user type directly to avoid type mismatches
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type SDKUser = any;

type AuthState = {
  user: SDKUser | null;
  loading: boolean;
};

type SignInResult = { error: string | null };
type SignUpResult = { error: string | null; requiresVerification: boolean; email?: string };
type VerifyEmailResult = { error: string | null };
type ResendResult = { error: string | null };

export function useAuth() {
  const [state, setState] = useState<AuthState>({ user: null, loading: true });

  // Load current user on mount (restores session from cookie)
  useEffect(() => {
    insforge.auth.getCurrentUser().then(({ data }) => {
      setState({ user: data?.user ?? null, loading: false });
    });
  }, []);

  const signIn = useCallback(
    async (email: string, password: string): Promise<SignInResult> => {
      const { data, error } = await insforge.auth.signInWithPassword({ email, password });
      if (error) return { error: error.message };
      setState((s) => ({ ...s, user: data!.user }));
      return { error: null };
    },
    []
  );

  const signUp = useCallback(
    async (email: string, password: string): Promise<SignUpResult> => {
      const { data, error } = await insforge.auth.signUp({ email, password });
      if (error) return { error: error.message, requiresVerification: false };
      const requiresVerification = data?.requireEmailVerification ?? false;
      if (!requiresVerification && data?.user) {
        setState((s) => ({ ...s, user: data.user! }));
      }
      return { error: null, requiresVerification, email };
    },
    []
  );

  const verifyEmail = useCallback(
    async (email: string, otp: string): Promise<VerifyEmailResult> => {
      const { data, error } = await insforge.auth.verifyEmail({ email, otp });
      if (error) return { error: error.message };
      if (data?.user) {
        setState((s) => ({ ...s, user: data.user! }));
      }
      return { error: null };
    },
    []
  );

  const resendVerification = useCallback(
    async (email: string): Promise<ResendResult> => {
      const { error } = await insforge.auth.resendVerificationEmail({ email });
      if (error) return { error: error.message };
      return { error: null };
    },
    []
  );

  const signOut = useCallback(async () => {
    await insforge.auth.signOut();
    setState({ user: null, loading: false });
  }, []);

  return { ...state, signIn, signUp, signOut, verifyEmail, resendVerification };
}
