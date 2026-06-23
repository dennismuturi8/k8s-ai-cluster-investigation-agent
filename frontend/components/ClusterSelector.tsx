/**
 * components/ClusterSelector.tsx — Premium cluster picker
 */
'use client';

import type { ClusterContext } from '../hooks/useClusters';

type Props = {
  contexts: ClusterContext[];
  selected: string | null;
  loading: boolean;
  error: string | null;
  onSelect: (contextName: string) => void;
};

export default function ClusterSelector({ contexts, selected, loading, error, onSelect }: Props) {

  // ── Loading ────────────────────────────────────────────────────────────
  if (loading) {
    return (
      <div className="rounded-2xl p-5" style={{
        background: 'linear-gradient(135deg, #0d1117 0%, #0f1520 100%)',
        border: '1px solid rgba(255,255,255,0.07)',
      }}>
        <p className="text-[11px] font-semibold uppercase tracking-widest text-[var(--text-muted)] mb-3">
          Clusters
        </p>
        <div className="flex gap-2">
          {[1, 2, 3].map(i => (
            <div key={i} className="h-14 rounded-xl shimmer" style={{ width: `${100 + i * 30}px` }} />
          ))}
        </div>
      </div>
    );
  }

  // ── Error ──────────────────────────────────────────────────────────────
  if (error) {
    return (
      <div className="rounded-2xl p-5" style={{
        background: 'linear-gradient(135deg, #0d1117 0%, #0f1520 100%)',
        border: '1px solid rgba(255,255,255,0.07)',
      }}>
        <p className="text-[11px] font-semibold uppercase tracking-widest text-[var(--text-muted)] mb-2">
          Clusters
        </p>
        <div className="flex items-center gap-2.5 px-3.5 py-2.5 rounded-xl text-xs"
          style={{ background: 'rgba(245,158,11,0.07)', border: '1px solid rgba(245,158,11,0.2)' }}>
          <svg className="w-3.5 h-3.5 text-amber-400 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
          </svg>
          <span className="text-amber-300/80">Could not reach backend. Investigation will use the active context.</span>
        </div>
      </div>
    );
  }

  // ── Empty ──────────────────────────────────────────────────────────────
  if (contexts.length === 0) {
    return (
      <div className="rounded-2xl p-5" style={{
        background: 'linear-gradient(135deg, #0d1117 0%, #0f1520 100%)',
        border: '1px solid rgba(255,255,255,0.07)',
      }}>
        <p className="text-[11px] font-semibold uppercase tracking-widest text-[var(--text-muted)] mb-2">
          Clusters
        </p>
        <p className="text-xs text-[var(--text-muted)]">
          No kubeconfig contexts found. Make sure kubectl is configured on the backend.
        </p>
      </div>
    );
  }

  // ── Cluster grid ──────────────────────────────────────────────────────
  return (
    <div className="rounded-2xl overflow-hidden" style={{
      background: 'linear-gradient(135deg, #0d1117 0%, #0f1520 100%)',
      border: '1px solid rgba(255,255,255,0.07)',
    }}>
      {/* Header */}
      <div className="flex items-center justify-between px-5 pt-5 pb-3">
        <div className="flex items-center gap-2">
          <svg className="w-3.5 h-3.5 text-[var(--text-muted)]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 12h14M5 12a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v4a2 2 0 01-2 2M5 12a2 2 0 00-2 2v4a2 2 0 002 2h14a2 2 0 002-2v-4a2 2 0 00-2-2" />
          </svg>
          <p className="text-[11px] font-semibold uppercase tracking-widest text-[var(--text-muted)]">
            Select Cluster
          </p>
        </div>
        <span className="text-[11px] text-[var(--text-xmuted)] tabular-nums">
          {contexts.length} {contexts.length === 1 ? 'cluster' : 'clusters'}
        </span>
      </div>

      {/* Cluster cards */}
      <div className="px-4 pb-5 flex flex-wrap gap-2">
        {contexts.map((ctx) => {
          const isSelected = selected === ctx.name;
          return (
            <button
              key={ctx.name}
              id={`cluster-btn-${ctx.name.replace(/[^a-z0-9]/gi, '-')}`}
              onClick={() => onSelect(ctx.name)}
              className="relative flex flex-col items-start gap-1 px-4 py-3 rounded-xl text-left transition-all duration-200 group"
              style={{
                background: isSelected
                  ? 'linear-gradient(135deg, rgba(59,130,246,0.15) 0%, rgba(59,130,246,0.08) 100%)'
                  : 'rgba(255,255,255,0.03)',
                border: isSelected
                  ? '1px solid rgba(59,130,246,0.4)'
                  : '1px solid rgba(255,255,255,0.06)',
                boxShadow: isSelected ? '0 0 20px rgba(59,130,246,0.12), inset 0 1px 0 rgba(59,130,246,0.1)' : 'none',
              }}
            >
              {/* Selected top line */}
              {isSelected && (
                <div className="absolute top-0 inset-x-0 h-px bg-gradient-to-r from-transparent via-blue-500/60 to-transparent rounded-t-xl" />
              )}

              {/* Context name row */}
              <div className="flex items-center gap-2">
                <span className={`w-2 h-2 rounded-full flex-shrink-0 transition-all ${
                  isSelected ? 'bg-blue-400 shadow-[0_0_6px_rgba(59,130,246,0.8)]'
                  : ctx.is_current ? 'bg-emerald-400' : 'bg-[var(--text-xmuted)]'
                }`} />
                <span className={`text-sm font-semibold truncate max-w-[180px] ${
                  isSelected ? 'text-blue-200' : 'text-[var(--text-secondary)] group-hover:text-white'
                } transition-colors`}>
                  {ctx.name}
                </span>
                {ctx.is_current && !isSelected && (
                  <span className="text-[9px] font-bold uppercase tracking-wide text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-1.5 py-0.5 rounded-full">
                    active
                  </span>
                )}
                {isSelected && (
                  <span className="text-[9px] font-bold uppercase tracking-wide text-blue-300 bg-blue-500/15 border border-blue-400/25 px-1.5 py-0.5 rounded-full">
                    selected
                  </span>
                )}
              </div>

              {/* Sub info */}
              {((ctx.cluster && ctx.cluster !== ctx.name) || ctx.user) && (
                <p className="font-mono text-[10px] text-[var(--text-xmuted)] pl-4 truncate max-w-[220px]">
                  {[ctx.cluster !== ctx.name ? ctx.cluster : null, ctx.user || null].filter(Boolean).join(' · ')}
                </p>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}
