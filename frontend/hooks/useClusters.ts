/**
 * hooks/useClusters.ts
 * ---------------------
 * Fetches available kubeconfig contexts from GET /clusters.
 * Returns the list so the UI can let users pick a cluster.
 */
'use client';

import { useState, useEffect } from 'react';
import { getApiUrl } from '@/lib/config';

const API_URL = getApiUrl();

export type ClusterContext = {
  name: string;
  cluster: string;
  user: string;
  is_current: boolean;
};

type ClustersState = {
  contexts: ClusterContext[];
  currentContext: string | null;
  loading: boolean;
  error: string | null;
};

export function useClusters() {
  const [state, setState] = useState<ClustersState>({
    contexts: [],
    currentContext: null,
    loading: true,
    error: null,
  });

  useEffect(() => {
    let cancelled = false;

    async function fetchClusters() {
      try {
        const res = await fetch(`${API_URL}/clusters`, {
          signal: AbortSignal.timeout(10_000),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        if (!cancelled) {
          setState({
            contexts: data.contexts ?? [],
            currentContext: data.current_context ?? null,
            loading: false,
            error: null,
          });
        }
      } catch (err: unknown) {
        if (!cancelled) {
          setState((s) => ({
            ...s,
            loading: false,
            error: err instanceof Error ? err.message : 'Could not reach backend',
          }));
        }
      }
    }

    fetchClusters();
    return () => { cancelled = true; };
  }, []);

  return state;
}
