/**
 * components/HistoryTable.tsx — Premium investigation history
 */
'use client';

import type { InvestigationHistory } from '../types';

type Props = {
  history: InvestigationHistory[];
  loading: boolean;
};

function timeAgo(dateStr: string): string {
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return 'just now';
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  return `${Math.floor(hrs / 24)}d ago`;
}

function SkeletonRow() {
  return (
    <div className="flex items-center gap-4 px-5 py-4">
      <div className="w-7 h-7 rounded-lg shimmer flex-shrink-0" />
      <div className="flex-1 space-y-2">
        <div className="h-3 w-3/4 rounded shimmer" />
        <div className="h-2.5 w-1/3 rounded shimmer" />
      </div>
      <div className="h-3 w-12 rounded shimmer flex-shrink-0" />
    </div>
  );
}

export default function HistoryTable({ history, loading }: Props) {
  return (
    <div className="rounded-2xl overflow-hidden" style={{
      background: 'linear-gradient(135deg, #0d1117 0%, #0f1520 100%)',
      border: '1px solid rgba(255,255,255,0.07)',
    }}>
      {/* Header */}
      <div className="flex items-center justify-between px-5 py-4"
        style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
        <div className="flex items-center gap-2">
          <svg className="w-3.5 h-3.5 text-[var(--text-muted)]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 6v6h4.5m4.5 0a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <h2 className="text-sm font-semibold text-white">Investigation History</h2>
        </div>
        <span className="text-[11px] tabular-nums" style={{ color: 'var(--text-muted)' }}>
          {history.length} run{history.length !== 1 ? 's' : ''}
        </span>
      </div>

      {/* Loading */}
      {loading && (
        <div className="divide-y" style={{ borderColor: 'rgba(255,255,255,0.04)' }}>
          {[1, 2, 3].map(i => <SkeletonRow key={i} />)}
        </div>
      )}

      {/* Empty */}
      {!loading && history.length === 0 && (
        <div className="flex flex-col items-center justify-center py-12 gap-3">
          <div className="w-12 h-12 rounded-2xl flex items-center justify-center"
            style={{ background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)' }}>
            <svg className="w-5 h-5 text-[var(--text-xmuted)]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-5.197-5.197m0 0A7.5 7.5 0 105.196 15.803a7.5 7.5 0 0010.607 10.607z" />
            </svg>
          </div>
          <div className="text-center">
            <p className="text-sm font-medium" style={{ color: 'var(--text-muted)' }}>No investigations yet</p>
            <p className="text-xs mt-1" style={{ color: 'var(--text-xmuted)' }}>Select a cluster and hit Investigate above</p>
          </div>
        </div>
      )}

      {/* History rows */}
      {!loading && history.length > 0 && (
        <ul>
          {history.map((item, idx) => {
            const isSuccess = item.status === 'success';
            return (
              <li
                key={item.id}
                className="flex items-center gap-4 px-5 py-3.5 transition-colors duration-150"
                style={{
                  borderTop: idx > 0 ? '1px solid rgba(255,255,255,0.04)' : 'none',
                }}
                onMouseEnter={e => (e.currentTarget.style.background = 'rgba(255,255,255,0.02)')}
                onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}
              >
                {/* Status icon */}
                <div className="w-7 h-7 rounded-lg flex-shrink-0 flex items-center justify-center"
                  style={{
                    background: isSuccess ? 'rgba(16,185,129,0.1)' : 'rgba(239,68,68,0.1)',
                    border: `1px solid ${isSuccess ? 'rgba(16,185,129,0.25)' : 'rgba(239,68,68,0.25)'}`,
                  }}>
                  {isSuccess ? (
                    <svg className="w-3.5 h-3.5 text-emerald-400" viewBox="0 0 14 14" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round">
                      <path d="M2 7l3.5 3.5L12 3" />
                    </svg>
                  ) : (
                    <svg className="w-3.5 h-3.5 text-red-400" viewBox="0 0 14 14" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round">
                      <path d="M4 4l6 6M10 4l-6 6" />
                    </svg>
                  )}
                </div>

                {/* Content */}
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium truncate" style={{ color: 'var(--text-primary)' }}>
                    {item.root_cause ?? 'Unknown root cause'}
                  </p>
                  <div className="flex items-center gap-2 mt-0.5">
                    <span className="text-[11px] font-mono" style={{ color: 'var(--text-muted)' }}>
                      {item.namespace ? `ns:${item.namespace}` : 'all ns'}
                    </span>
                    {item.confidence != null && (
                      <>
                        <span style={{ color: 'var(--text-xmuted)', fontSize: 10 }}>·</span>
                        <span className="text-[11px]" style={{ color: 'var(--text-muted)' }}>
                          {item.confidence}% confidence
                        </span>
                      </>
                    )}
                  </div>
                </div>

                {/* Time */}
                <span className="flex-shrink-0 text-[11px] tabular-nums" style={{ color: 'var(--text-xmuted)' }}>
                  {timeAgo(item.created_at)}
                </span>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
