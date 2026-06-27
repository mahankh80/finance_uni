import { TooltipProps } from 'recharts'

/** Readable chart tooltip — always dark bg + light text */
export function ChartTooltip({ active, payload, label }: TooltipProps<number, string>) {
  if (!active || !payload?.length) return null
  return (
    <div
      className="rounded-xl border border-indigo-500/30 px-3 py-2 shadow-xl"
      style={{ background: '#0f172a', color: '#f8fafc' }}
    >
      {label && <p className="text-xs font-semibold mb-1.5" style={{ color: '#f8fafc' }}>{label}</p>}
      {payload.map((entry, i) => (
        <p key={i} className="text-xs" style={{ color: '#e2e8f0' }}>
          <span style={{ color: entry.color || '#818cf8' }}>{entry.name}: </span>
          <span className="font-mono font-medium" style={{ color: '#f8fafc' }}>
            {typeof entry.value === 'number' ? entry.value.toLocaleString() : entry.value}
          </span>
        </p>
      ))}
    </div>
  )
}

export const CHART_AXIS = { fill: '#94a3b8', fontSize: 11 }
export const CHART_GRID = '#475569'
export const CHART_LEGEND = { color: '#cbd5e1', fontSize: 12 }
export const BUDGET_LIMIT_COLOR = '#6366f1'

export const CATEGORY_COLORS = [
  '#f43f5e', '#3b82f6', '#a855f7', '#f97316', '#10b981', '#06b6d4', '#eab308', '#ec4899',
]

export const BUDGET_STATUS_COLORS: Record<string, string> = {
  safe: '#22c55e',
  near: '#f59e0b',
  over: '#ef4444',
  warning: '#f59e0b',
  danger: '#ef4444',
}
