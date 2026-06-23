/**
 * components/ProgressPanel.tsx — Premium investigation progress
 */
'use client';

import type { ProgressStep } from '../types';

type Props = {
  steps: ProgressStep[];
  running: boolean;
};

const stepIcons: Record<string, string> = {
  pods:        '⬡',  // hexagon — k8s pod shape
  logs:        '≡',  // lines — logs
  events:      '◈',  // events
  deployments: '◻',  // deployment
  network:     '⊕',  // network
  ai:          '✦',  // AI spark
  done:        '◉',  // done
};

export default function ProgressPanel({ steps, running }: Props) {
  const hasActivity = steps.some((s) => s.status !== 'pending');
  if (!hasActivity && !running) return null;

  const doneCount = steps.filter((s) => s.status === 'done').length;
  const total = steps.length;
  const pct = Math.round((doneCount / total) * 100);

  return (
    <div className="rounded-2xl overflow-hidden animate-slide-up" style={{
      background: 'linear-gradient(135deg, #0d1117 0%, #0f1520 100%)',
      border: '1px solid rgba(255,255,255,0.07)',
    }}>
      {/* Top glow bar when running */}
      {running && (
        <div className="h-px bg-gradient-to-r from-transparent via-blue-500/60 to-transparent animate-pulse" />
      )}
      {!running && doneCount === total && (
        <div className="h-px bg-gradient-to-r from-transparent via-emerald-500/50 to-transparent" />
      )}

      <div className="px-5 pt-5 pb-4">
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2.5">
            {running && (
              <div className="relative w-4 h-4">
                <div className="absolute inset-0 rounded-full border border-blue-500/30" />
                <div className="absolute inset-0 rounded-full border border-blue-500 border-t-transparent animate-spin" />
              </div>
            )}
            {!running && doneCount > 0 && (
              <div className="w-4 h-4 rounded-full flex items-center justify-center"
                style={{ background: 'rgba(16,185,129,0.15)', border: '1px solid rgba(16,185,129,0.4)' }}>
                <svg className="w-2.5 h-2.5 text-emerald-400" viewBox="0 0 12 12" fill="currentColor">
                  <path d="M10 3L5 8.5 2 5.5" stroke="currentColor" strokeWidth="1.5" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
              </div>
            )}
            <span className="text-xs font-semibold text-[var(--text-secondary)]">
              {running ? 'Investigating Kubernetes Cluster…' : 'Investigation Complete'}
            </span>
          </div>
          <span className="text-[11px] font-mono text-[var(--text-xmuted)] tabular-nums">
            {doneCount}/{total}
          </span>
        </div>

        {/* Progress bar */}
        <div className="h-1 w-full rounded-full mb-5 overflow-hidden" style={{ background: 'rgba(255,255,255,0.05)' }}>
          <div
            className="h-full rounded-full transition-all duration-700"
            style={{
              width: `${pct}%`,
              background: doneCount === total && !running
                ? 'linear-gradient(90deg, #10b981, #34d399)'
                : 'linear-gradient(90deg, #3b82f6, #60a5fa)',
              boxShadow: running ? '0 0 8px rgba(59,130,246,0.6)' : 'none',
            }}
          />
        </div>

        {/* Steps list */}
        <ul className="flex flex-col gap-1.5">
          {steps.map((step) => {
            const icon = stepIcons[step.id] ?? '○';
            return (
              <li key={step.id} className="flex items-center gap-3 group">
                {/* Step icon / status indicator */}
                <div className="w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0 transition-all duration-300"
                  style={{
                    background:
                      step.status === 'done'  ? 'rgba(16,185,129,0.12)' :
                      step.status === 'running' ? 'rgba(59,130,246,0.15)' :
                      step.status === 'error' ? 'rgba(239,68,68,0.12)' :
                      'rgba(255,255,255,0.04)',
                    border:
                      step.status === 'done'  ? '1px solid rgba(16,185,129,0.3)' :
                      step.status === 'running' ? '1px solid rgba(59,130,246,0.4)' :
                      step.status === 'error' ? '1px solid rgba(239,68,68,0.3)' :
                      '1px solid rgba(255,255,255,0.06)',
                  }}>
                  {step.status === 'done' ? (
                    <svg className="w-3.5 h-3.5 text-emerald-400" viewBox="0 0 14 14" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round">
                      <path d="M2 7l3.5 3.5L12 3" />
                    </svg>
                  ) : step.status === 'running' ? (
                    <span className="text-blue-400 text-[11px] font-bold animate-pulse">{icon}</span>
                  ) : step.status === 'error' ? (
                    <svg className="w-3 h-3 text-red-400" viewBox="0 0 14 14" fill="currentColor">
                      <path d="M7 1L1 13h12L7 1zm0 4v4m0 2v.01" stroke="currentColor" strokeWidth="1.5" fill="none" strokeLinecap="round"/>
                    </svg>
                  ) : (
                    <span className="text-[var(--text-xmuted)] text-[11px]">{icon}</span>
                  )}
                </div>

                {/* Label */}
                <span className={`text-sm font-medium transition-colors flex-1 ${
                  step.status === 'done'    ? 'text-emerald-300' :
                  step.status === 'running' ? 'text-blue-200' :
                  step.status === 'error'   ? 'text-red-300' :
                  'text-[var(--text-xmuted)]'
                }`}>
                  {step.label}
                </span>

                {/* Running badge */}
                {step.status === 'running' && (
                  <span className="text-[10px] font-mono text-blue-400/60 animate-pulse">processing</span>
                )}

                {/* Done duration estimate */}
                {step.status === 'done' && (
                  <svg className="w-3 h-3 text-emerald-500/40 flex-shrink-0" viewBox="0 0 12 12" fill="currentColor">
                    <path fillRule="evenodd" d="M10.354 2.354a.5.5 0 00-.708-.708L5 6.293 2.854 4.146a.5.5 0 10-.708.708l2.5 2.5a.5.5 0 00.708 0l5-5z" />
                  </svg>
                )}
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}
