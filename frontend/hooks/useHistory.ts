/**
 * hooks/useHistory.ts
 * --------------------
 * Fetches investigation history from InsForge DB for the current user.
 */
'use client';

import { useState, useEffect, useCallback } from 'react';
import { insforge } from '../lib/insforge';
import type { InvestigationHistory } from '../types';

export function useHistory(userId: string | null) {
  const [history, setHistory] = useState<InvestigationHistory[]>([]);
  const [loading, setLoading] = useState(false);

  const fetchHistory = useCallback(async () => {
    if (!userId) return;
    setLoading(true);
    const { data } = await insforge.database
      .from('investigations')
      .select('id, namespace, root_cause, confidence, status, created_at')
      .eq('user_id', userId)
      .order('created_at', { ascending: false })
      .limit(10);
    setHistory((data as InvestigationHistory[]) ?? []);
    setLoading(false);
  }, [userId]);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  return { history, loading, refresh: fetchHistory };
}
