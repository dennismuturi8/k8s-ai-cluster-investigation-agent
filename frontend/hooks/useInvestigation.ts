/**
 * hooks/useInvestigation.ts
 * -------------------------
 * Orchestrates the full investigation flow:
 *
 *   1. Reset progress steps to pending.
 *   2. Subscribe to InsForge realtime channel for live step updates.
 *   3. POST /investigate to the FastAPI backend.
 *   4. Save the result to InsForge DB.
 *   5. Return diagnosis + progress to the UI.
 *
 * Progress steps are published by the backend via InsForge realtime
 * OR simulated client-side while the long request runs (fallback).
 */
'use client';

import { useState, useCallback, useRef } from 'react';
import { insforge } from '../lib/insforge';
import type { Diagnosis, ProgressStep, InvestigateResponse } from '../types';
import { getApiUrl } from '../lib/config';

const API_URL = getApiUrl();

/** Initial progress step definitions */
const INITIAL_STEPS: ProgressStep[] = [
  { id: 'pods',        label: 'Checking Pods',          status: 'pending' },
  { id: 'logs',        label: 'Reading Logs',            status: 'pending' },
  { id: 'events',      label: 'Analyzing Events',        status: 'pending' },
  { id: 'deployments', label: 'Inspecting Deployments',  status: 'pending' },
  { id: 'network',     label: 'Checking Networking',     status: 'pending' },
  { id: 'ai',          label: 'AI Reasoning',            status: 'pending' },
  { id: 'done',        label: 'Root Cause Found',        status: 'pending' },
];

/** Delay between simulated step advances (ms) — fallback when no realtime */
const STEP_INTERVAL_MS = 1800;

/**
 * Translate raw error messages from fetch/HTTP into beginner-friendly strings.
 */
function friendlyError(err: unknown, statusCode?: number): string {
  const msg = err instanceof Error ? err.message : String(err);

  // Network-level failures
  if (
    msg.includes('Failed to fetch') ||
    msg.includes('NetworkError') ||
    msg.includes('fetch failed') ||
    msg.includes('ECONNREFUSED') ||
    msg.includes('ERR_CONNECTION_REFUSED')
  ) {
    return (
      'Unable to connect to the backend.\n\n' +
      'Please verify:\n' +
      '  • The FastAPI backend is running (uvicorn main:app)\n' +
      '  • NEXT_PUBLIC_API_BASE_URL is correct in .env.local\n' +
      '  • No firewall is blocking port 8000'
    );
  }

  // Timeout
  if (
    msg.includes('timed out') ||
    msg.includes('TimeoutError') ||
    statusCode === 504 ||
    statusCode === 408
  ) {
    return (
      'Investigation timed out.\n\n' +
      'The cluster may be slow or temporarily unreachable.\n' +
      'Try again, or check your kubeconfig and cluster connectivity.'
    );
  }

  // Kubectl / cluster not reachable (surfaced from backend 503)
  if (statusCode === 503 || msg.includes('unreachable') || msg.includes('no such host')) {
    return (
      'Unable to connect to the Kubernetes cluster.\n\n' +
      'Please verify:\n' +
      '  • kubeconfig path is correct\n' +
      '  • The selected cluster is running\n' +
      '  • kubectl has the necessary permissions'
    );
  }

  // Kubectl not installed (backend 422)
  if (statusCode === 422 || msg.includes('kubectl not found') || msg.includes('not installed')) {
    return (
      'kubectl is not available on the backend machine.\n\n' +
      'Please install kubectl and make sure it is on the PATH.'
    );
  }

  // Generic backend 500
  if (statusCode === 500) {
    // Try to extract the useful part from "Backend error 500: {...}"
    const jsonMatch = msg.match(/\{[\s\S]*\}/);
    if (jsonMatch) {
      try {
        const parsed = JSON.parse(jsonMatch[0]);
        const detail = parsed?.detail ?? '';
        if (detail) return `Server error: ${detail}`;
      } catch { /* ignore */ }
    }
    return 'The backend encountered an unexpected error. Check the backend logs for details.';
  }

  // Authentication
  if (statusCode === 401 || statusCode === 403) {
    return 'Authentication error. Please sign out and sign back in.';
  }

  // Fallback — show the message but trim it
  return msg.length > 300 ? msg.slice(0, 300) + '…' : msg;
}

export function useInvestigation(userId: string | null) {
  const [steps, setSteps] = useState<ProgressStep[]>(INITIAL_STEPS);
  const [diagnosis, setDiagnosis] = useState<Diagnosis | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const channelRef = useRef<string | null>(null);
  const simulationRef = useRef<ReturnType<typeof setInterval> | null>(null);

  /** Update a single step's status */
  const setStep = useCallback((id: string, status: ProgressStep['status']) => {
    setSteps((prev) =>
      prev.map((s) => (s.id === id ? { ...s, status } : s))
    );
  }, []);

  /** Mark all steps done (called when API returns) */
  const markAllDone = useCallback(() => {
    setSteps((prev) => prev.map((s) => ({ ...s, status: 'done' })));
  }, []);

  /** Client-side simulation of progress while waiting for the API response */
  const startSimulation = useCallback(() => {
    const ids = INITIAL_STEPS.map((s) => s.id);
    let idx = 0;

    // Mark first step running immediately
    setStep(ids[0], 'running');
    idx = 1;

    simulationRef.current = setInterval(() => {
      if (idx >= ids.length) {
        if (simulationRef.current) clearInterval(simulationRef.current);
        return;
      }
      // Mark previous as done, current as running
      setStep(ids[idx - 1], 'done');
      setStep(ids[idx], 'running');
      idx++;
    }, STEP_INTERVAL_MS);
  }, [setStep]);

  /** Clean up simulation timer */
  const stopSimulation = useCallback(() => {
    if (simulationRef.current) {
      clearInterval(simulationRef.current);
      simulationRef.current = null;
    }
  }, []);

  /** Save diagnosis to InsForge DB */
  const saveHistory = useCallback(
    async (diag: Diagnosis, namespace: string | null, context: string | null) => {
      if (!userId) return;
      await insforge.database
        .from('investigations')
        .insert([
          {
            user_id: userId,
            namespace: namespace ?? null,
            root_cause: diag.root_cause,
            explanation: diag.explanation,
            fix: diag.fix,
            confidence: diag.confidence,
            status: diag.error ? 'error' : 'success',
          },
        ]);
    },
    [userId]
  );

  /** Subscribe to InsForge realtime for a given investigationId */
  const subscribeRealtime = useCallback(
    async (investigationId: string) => {
      const channel = `investigation:${investigationId}`;
      channelRef.current = channel;
      try {
        await insforge.realtime.connect();
        const res = await insforge.realtime.subscribe(channel);
        if (!res.ok) return; // fall back to simulation

        insforge.realtime.on('step_update', (payload: { step: string; status: string }) => {
          setStep(payload.step, payload.status as ProgressStep['status']);
        });
      } catch {
        // Realtime unavailable — simulation already running
      }
    },
    [setStep]
  );

  /**
   * Main investigate function called from the UI.
   * @param namespace  Kubernetes namespace (null = all namespaces)
   * @param context    kubeconfig context name (null = active context)
   */
  const investigate = useCallback(
    async (namespace: string | null = null, context: string | null = null) => {
      if (running) return;

      setRunning(true);
      setError(null);
      setDiagnosis(null);
      setSteps(INITIAL_STEPS.map((s) => ({ ...s, status: 'pending' })));

      // Start client-side simulation (visual progress while API runs)
      startSimulation();

      // Try to subscribe to realtime updates (optional enhancement)
      const investigationId = crypto.randomUUID();
      await subscribeRealtime(investigationId);

      let statusCode: number | undefined;

      try {
        const res = await fetch(`${API_URL}/investigate`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            namespace,
            cluster_name: context ?? undefined,
            context: context ?? undefined,
          }),
          signal: AbortSignal.timeout(180_000), // 3-minute timeout
        });

        statusCode = res.status;

        if (!res.ok) {
          const detail = await res.text();
          throw new Error(`Backend error ${res.status}: ${detail}`);
        }

        const data: InvestigateResponse = await res.json();
        stopSimulation();
        markAllDone();

        setDiagnosis(data.diagnosis);

        // Persist to InsForge
        await saveHistory(data.diagnosis, namespace, context);
      } catch (err: unknown) {
        stopSimulation();
        setSteps((prev) =>
          prev.map((s) =>
            s.status === 'running' ? { ...s, status: 'error' } : s
          )
        );
        setError(friendlyError(err, statusCode));
      } finally {
        // Clean up realtime subscription
        if (channelRef.current) {
          try {
            await insforge.realtime.unsubscribe(channelRef.current);
          } catch { /* ignore */ }
          channelRef.current = null;
        }
        setRunning(false);
      }
    },
    [running, startSimulation, stopSimulation, markAllDone, subscribeRealtime, saveHistory]
  );

  return { steps, diagnosis, running, error, investigate };
}
