import React from 'react'
import clsx from 'clsx'
import type { RiskLevel, Severity } from '../types'

// ── Risk badge ────────────────────────────────────────────────────────────────
export function RiskBadge({ level }: { level: RiskLevel | string }) {
  const cls: Record<string, string> = {
    critical: 'bg-red-100 text-red-800 border-red-200',
    high:     'bg-amber-100 text-amber-800 border-amber-200',
    medium:   'bg-yellow-100 text-yellow-800 border-yellow-200',
    low:      'bg-green-100 text-green-800 border-green-200',
  }
  return (
    <span className={clsx(
      'inline-flex items-center px-2 py-0.5 rounded text-xs font-medium border',
      cls[level] ?? 'bg-gray-100 text-gray-700 border-gray-200'
    )}>
      {level.charAt(0).toUpperCase() + level.slice(1)}
    </span>
  )
}

// ── Severity badge ────────────────────────────────────────────────────────────
export function SeverityBadge({ severity }: { severity: Severity | string }) {
  const cls: Record<string, string> = {
    critical: 'bg-red-100 text-red-800',
    high:     'bg-amber-100 text-amber-800',
    medium:   'bg-yellow-100 text-yellow-800',
    low:      'bg-green-100 text-green-800',
    info:     'bg-blue-100 text-blue-800',
  }
  return (
    <span className={clsx(
      'inline-flex items-center px-2 py-0.5 rounded text-xs font-medium',
      cls[severity] ?? 'bg-gray-100 text-gray-700'
    )}>
      {severity.toUpperCase()}
    </span>
  )
}

// ── Status badge ──────────────────────────────────────────────────────────────
export function StatusBadge({ status }: { status: string }) {
  const cls: Record<string, string> = {
    open:       'bg-blue-100 text-blue-800',
    escalated:  'bg-red-100 text-red-800',
    closed:     'bg-gray-100 text-gray-700',
    sar_filed:  'bg-purple-100 text-purple-800',
  }
  return (
    <span className={clsx(
      'inline-flex items-center px-2 py-0.5 rounded text-xs font-medium',
      cls[status] ?? 'bg-gray-100 text-gray-700'
    )}>
      {status.replace('_', ' ').toUpperCase()}
    </span>
  )
}

// ── Metric card ───────────────────────────────────────────────────────────────
export function MetricCard({
  label, value, sub, accent
}: {
  label: string
  value: string | number
  sub?: string
  accent?: string
}) {
  return (
    <div className="bg-gray-50 rounded-lg p-3 border border-gray-100">
      <div className="text-xs text-gray-500 mb-1">{label}</div>
      <div className={clsx('text-2xl font-medium', accent ?? 'text-gray-900')}>{value}</div>
      {sub && <div className="text-xs text-gray-400 mt-1">{sub}</div>}
    </div>
  )
}

// ── Risk score bar ────────────────────────────────────────────────────────────
export function RiskScoreBar({ score }: { score: number }) {
  const color = score >= 80 ? '#EF4444' : score >= 60 ? '#F59E0B' : score >= 40 ? '#EAB308' : '#22C55E'
  return (
    <div className="flex items-center gap-3">
      <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-700"
          style={{ width: `${score}%`, background: color }}
        />
      </div>
      <span className="text-sm font-medium w-10 text-right" style={{ color }}>{score}</span>
    </div>
  )
}

// ── Spinner ───────────────────────────────────────────────────────────────────
export function Spinner({ size = 16 }: { size?: number }) {
  return (
    <svg
      className="animate-spin"
      style={{ width: size, height: size }}
      viewBox="0 0 24 24"
      fill="none"
    >
      <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" strokeOpacity="0.25" />
      <path d="M12 2a10 10 0 0 1 10 10" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
    </svg>
  )
}

// ── Agent status dot ──────────────────────────────────────────────────────────
export function AgentDot({ status }: { status: 'idle' | 'running' | 'done' | 'error' }) {
  const cls = {
    idle:    'bg-gray-300',
    running: 'bg-amber-400 animate-pulse',
    done:    'bg-green-500',
    error:   'bg-red-500',
  }
  return <span className={clsx('inline-block w-2 h-2 rounded-full', cls[status])} />
}

// ── Card ──────────────────────────────────────────────────────────────────────
export function Card({
  children, className, ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={clsx(
        'bg-white border border-gray-200 rounded-xl shadow-sm',
        className
      )}
      {...props}
    >
      {children}
    </div>
  )
}

// ── Format currency ───────────────────────────────────────────────────────────
export function formatAmount(amount: number, currency = 'INR'): string {
  if (currency === 'INR') {
    if (amount >= 10_000_000) return `₹${(amount / 10_000_000).toFixed(2)} Cr`
    if (amount >= 100_000)    return `₹${(amount / 100_000).toFixed(2)} L`
    return `₹${amount.toLocaleString('en-IN')}`
  }
  return new Intl.NumberFormat('en-US', { style: 'currency', currency }).format(amount)
}

// ── Log severity color ────────────────────────────────────────────────────────
export function logColor(severity: string): string {
  switch (severity) {
    case 'critical': return 'text-red-600'
    case 'error':    return 'text-red-500'
    case 'warning':  return 'text-amber-600'
    case 'ok':       return 'text-green-600'
    default:         return 'text-gray-600'
  }
}
