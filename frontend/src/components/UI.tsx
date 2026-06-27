import { motion } from 'framer-motion'
import { ReactNode } from 'react'

interface KPICardProps {
  title: string
  value: string
  subtitle?: string
  trend?: string
  icon?: ReactNode
  accent?: string
}

export function KPICard({ title, value, subtitle, trend, icon, accent = 'bg-brand-500' }: KPICardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="card p-5 relative overflow-hidden"
    >
      <div className={`absolute left-0 top-0 bottom-0 w-1 ${accent} rounded-l-2xl`} />
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium text-zinc-500 dark:text-zinc-400 uppercase tracking-wide">{title}</p>
          <p className="mt-2 text-2xl font-bold">{value}</p>
          {subtitle && <p className="mt-1 text-sm text-zinc-500">{subtitle}</p>}
          {trend && <p className="mt-2 text-xs text-emerald-500">{trend}</p>}
        </div>
        {icon && <div className="text-2xl opacity-80">{icon}</div>}
      </div>
    </motion.div>
  )
}

export function Skeleton({ className = '' }: { className?: string }) {
  return <div className={`animate-pulse rounded-xl bg-zinc-200 dark:bg-zinc-800 ${className}`} />
}

export function PageHeader({ title, subtitle, action }: { title: string; subtitle?: string; action?: ReactNode }) {
  return (
    <div className="flex items-center justify-between mb-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-zinc-500">{subtitle}</p>}
      </div>
      {action}
    </div>
  )
}
