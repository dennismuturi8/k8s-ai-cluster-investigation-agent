/**
 * components/DiagnosisCard.tsx — Premium AI diagnosis display
 */
'use client';

import type { Diagnosis } from '../types';

type Props = {
  diagnosis: Diagnosis;
};

function ConfidenceBadge({ value }: { value: number }) {
  const tier =
    value >= 80 ? { text: 'text-emerald-300', bg: 'rgba(16,185,129,0.1)', border: 'rgba(16,185,129,0.25)', label: 'High' }
    : value >= 50 ? { text: 'text-amber-300', bg: 'rgba(245,158,11,0.1)', border: 'rgba(245,158,11,0.25)', label: 'Medium' }
    : { text: 'text-red-300', bg: 'rgba(239,68,68,0.1)', border: 'rgba(239,68,68,0.25)', label: 'Low' };

  return (
    <div className="flex items-center gap-2">
      {/* Arc gauge */}
      <div className="relative w-8 h-8">
        <svg viewBox="0 0 36 36" className="w-full h-full -rotate-90">
          <circle cx="18" cy="18" r="14" fill="none" stroke="rgba(255,255,255,0.05)" strokeWidth="3" />
          <circle
            cx="18" cy="18" r="14" fill="none"
            stroke={value >= 80 ? '#10b981' : value >= 50 ? '#f59e0b' : '#ef4444'}
            strokeWidth="3"
            strokeDasharray={`${(value / 100) * 87.96} 87.96`}
            strokeLinecap="round"
            style={{ filter: `drop-shadow(0 0 3px ${value >= 80 ? '#10b981' : value >= 50 ? '#f59e0b' : '#ef4444'})` }}
          />
        </svg>
        <span className="absolute inset-0 flex items-center justify-center font-bold"
          style={{ fontSize: 8, color: value >= 80 ? '#10b981' : value >= 50 ? '#f59e0b' : '#ef4444' }}>
          {value}
        </span>
      </div>
      <span className="text-xs font-semibold" style={{ color: tier.text }}>
        {tier.label} Confidence
      </span>
    </div>
  );
}

function Section({ label, children, mono = false }: { label: string; children: React.ReactNode; mono?: boolean }) {
  return (
    <div>
      <p className="text-[10px] font-bold uppercase tracking-widest mb-2" style={{ color: 'var(--text-muted)' }}>
        {label}
      </p>
      <div className={mono ? 'font-mono' : ''}>{children}</div>
    </div>
  );
}

function isHealthy(d: Diagnosis): boolean {
  const rc = (d.root_cause ?? '').toLowerCase();
  return (
    rc.includes('no critical') || rc.includes('no issues') ||
    rc.includes('cluster is healthy') || rc.includes('no unhealthy') ||
    rc.includes('appears healthy') || rc.includes('no problems') ||
    rc.includes('all systems') || rc.includes('no failures') ||
    (rc.length < 10 && !d.explanation)
  );
}

export default function DiagnosisCard({ diagnosis }: Props) {
  if (diagnosis.error && !diagnosis.root_cause) return null;

  // ── Healthy state ─────────────────────────────────────────────────────
  if (isHealthy(diagnosis)) {
    return (
      <div className="rounded-2xl overflow-hidden animate-slide-up" style={{
        background: 'linear-gradient(135deg, rgba(16,185,129,0.06) 0%, #0f1520 60%)',
        border: '1px solid rgba(16,185,129,0.2)',
        boxShadow: '0 0 40px rgba(16,185,129,0.06)',
      }}>
        <div className="h-px bg-gradient-to-r from-transparent via-emerald-500/40 to-transparent" />
        <div className="p-6 flex flex-col items-center text-center gap-4">
          <div className="w-16 h-16 rounded-2xl flex items-center justify-center"
            style={{
              background: 'rgba(16,185,129,0.1)',
              border: '1px solid rgba(16,185,129,0.25)',
              boxShadow: '0 0 30px rgba(16,185,129,0.15)',
            }}>
            <svg className="w-8 h-8 text-emerald-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12.75L11.25 15 15 9.75m-3-7.036A11.959 11.959 0 013.598 6 11.955 11.955 0 003 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.31-.21-2.571-.598-3.751h-.152c-3.196 0-6.1-1.248-8.25-3.285z" />
            </svg>
          </div>
          <div>
            <p className="text-xl font-bold text-emerald-300 mb-1.5">Cluster Healthy</p>
            <p className="text-sm leading-relaxed" style={{ color: 'var(--text-muted)' }}>
              {diagnosis.explanation || 'No critical issues detected. All systems appear to be running normally.'}
            </p>
          </div>
          {diagnosis.prevention && (
            <div className="w-full text-left px-4 py-3 rounded-xl text-sm"
              style={{ background: 'rgba(16,185,129,0.06)', border: '1px solid rgba(16,185,129,0.15)' }}>
              <p className="text-[10px] font-bold uppercase tracking-widest text-emerald-500/60 mb-1">Best Practice</p>
              <p className="text-sm leading-relaxed" style={{ color: 'var(--text-secondary)' }}>{diagnosis.prevention}</p>
            </div>
          )}
        </div>
      </div>
    );
  }

  // ── Failure diagnosis ─────────────────────────────────────────────────
  return (
    <div className="rounded-2xl overflow-hidden animate-slide-up" style={{
      background: 'linear-gradient(135deg, #0d1117 0%, #0f1520 100%)',
      border: '1px solid rgba(255,255,255,0.08)',
    }}>
      {/* Danger top line */}
      <div className="h-px bg-gradient-to-r from-transparent via-red-500/40 to-transparent" />

      {/* Header */}
      <div className="flex items-center justify-between px-5 py-4"
        style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg flex items-center justify-center"
            style={{ background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.25)' }}>
            <svg className="w-4 h-4 text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z" />
            </svg>
          </div>
          <div>
            <h2 className="text-sm font-bold text-white">AI Diagnosis</h2>
            <p className="text-[11px]" style={{ color: 'var(--text-muted)' }}>Root cause analysis complete</p>
          </div>
        </div>
        <ConfidenceBadge value={diagnosis.confidence} />
      </div>

      <div className="p-5 flex flex-col gap-5">

        {/* Root Cause — highlighted */}
        <div className="px-4 py-3.5 rounded-xl"
          style={{ background: 'rgba(239,68,68,0.06)', border: '1px solid rgba(239,68,68,0.15)' }}>
          <p className="text-[10px] font-bold uppercase tracking-widest text-red-400/60 mb-1.5">Root Cause</p>
          <p className="text-base font-bold text-white leading-snug">{diagnosis.root_cause}</p>
        </div>

        {/* Explanation */}
        {diagnosis.explanation && (
          <Section label="Explanation">
            <p className="text-sm leading-relaxed" style={{ color: 'var(--text-secondary)' }}>
              {diagnosis.explanation}
            </p>
          </Section>
        )}

        {/* Suggested Fix */}
        {diagnosis.fix && (
          <Section label="Suggested Fix">
            <div className="px-4 py-3.5 rounded-xl text-sm leading-relaxed whitespace-pre-line"
              style={{
                background: 'rgba(59,130,246,0.06)',
                border: '1px solid rgba(59,130,246,0.15)',
                color: 'var(--text-secondary)',
              }}>
              {diagnosis.fix}
            </div>
          </Section>
        )}

        {/* kubectl Commands */}
        {diagnosis.kubectl_commands?.length > 0 && (
          <Section label="kubectl Commands">
            <div className="flex flex-col gap-2">
              {diagnosis.kubectl_commands.map((cmd, i) => (
                <div key={i} className="group relative flex items-center rounded-xl overflow-hidden"
                  style={{ background: '#060912', border: '1px solid rgba(255,255,255,0.07)' }}>
                  {/* Line number */}
                  <span className="px-3 py-2.5 text-[11px] font-mono text-[var(--text-xmuted)] select-none border-r"
                    style={{ borderColor: 'rgba(255,255,255,0.05)' }}>
                    {String(i + 1).padStart(2, '0')}
                  </span>
                  <code className="flex-1 px-4 py-2.5 text-xs font-mono text-blue-300 leading-relaxed overflow-x-auto">
                    {cmd}
                  </code>
                  {/* Copy hint */}
                  <span className="pr-3 text-[10px] text-[var(--text-xmuted)] opacity-0 group-hover:opacity-100 transition-opacity">
                    copy
                  </span>
                </div>
              ))}
            </div>
          </Section>
        )}

        {/* Prevention */}
        {diagnosis.prevention && (
          <div className="px-4 py-3.5 rounded-xl"
            style={{ background: 'rgba(139,92,246,0.06)', border: '1px solid rgba(139,92,246,0.15)' }}>
            <p className="text-[10px] font-bold uppercase tracking-widest text-violet-400/60 mb-1.5">Prevention</p>
            <p className="text-sm leading-relaxed" style={{ color: 'var(--text-secondary)' }}>{diagnosis.prevention}</p>
          </div>
        )}

        {/* Confidence reason */}
        {diagnosis.confidence_reason && (
          <p className="text-xs leading-relaxed italic pt-3"
            style={{ color: 'var(--text-muted)', borderTop: '1px solid rgba(255,255,255,0.05)' }}>
            {diagnosis.confidence_reason}
          </p>
        )}
      </div>
    </div>
  );
}
