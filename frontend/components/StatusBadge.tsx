'use client';

import { useHealth } from '../hooks/useHealth';

/**
 * StatusBadge - shows live backend connectivity status.
 */
export default function StatusBadge() {
  const { data, isLoading, isError } = useHealth();

  if (isLoading) {
    return (
      <div className="flex items-center gap-2">
        <span className="inline-block w-2 h-2 rounded-full bg-yellow-400 animate-pulse" />
        <span className="text-sm text-slate-400">Checking backend…</span>
      </div>
    );
  }

  if (isError || !data) {
    return (
      <div className="flex items-center gap-2">
        <span className="inline-block w-2 h-2 rounded-full bg-red-500" />
        <span className="text-sm text-red-400">Backend Unreachable</span>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-2">
      <span className="inline-block w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
      <span className="text-sm text-emerald-400">System Status: Ready</span>
    </div>
  );
}
