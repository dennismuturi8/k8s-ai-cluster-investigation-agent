/**
 * useHealth hook - checks backend health status via React Query.
 */

'use client';

import { useQuery } from '@tanstack/react-query';
import { checkHealth } from '../services/health';

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: checkHealth,
    retry: 2,
    refetchInterval: 30000, // Poll every 30s to keep status current
  });
}
