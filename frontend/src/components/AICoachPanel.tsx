import { useEffect, useState } from 'react'
import { Sparkles, AlertTriangle } from 'lucide-react'
import { getHealthScore } from '../api/client'
import { Skeleton } from './UI'

export function AICoachPanel() {
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getHealthScore()
      .then((health) => setData({
        health_score: health.health_score,
        insights: health.insights || [],
        warnings: health.warnings || health.anomalies || [],
      }))
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="card p-5"><Skeleton className="h-64" /></div>

  const score = data?.health_score ?? 50
  const ringColor = score >= 70 ? '#22c55e' : score >= 40 ? '#f59e0b' : '#ef4444'

  return (
    <div className="card p-5">
      <div className="flex items-center gap-2 mb-4">
        <Sparkles className="w-5 h-5 text-brand-500" />
        <h3 className="font-semibold">AI Financial Agent</h3>
      </div>

      <div className="flex flex-col items-center mb-5">
        <div className="w-24 h-24 rounded-full flex items-center justify-center text-3xl font-bold border-4"
          style={{ borderColor: ringColor, color: ringColor }}>{score}</div>
        <p className="text-xs text-zinc-500 mt-2">Financial Health Score</p>
      </div>

      {data?.insights?.length > 0 && (
        <div className="mb-4">
          <p className="text-xs font-semibold text-zinc-500 uppercase mb-2">Insights</p>
          <ul className="space-y-2">
            {data.insights.slice(0, 4).map((item: string, i: number) => (
              <li key={i} className="text-xs text-zinc-600 dark:text-zinc-300 flex gap-2">
                <span className="text-brand-500 shrink-0">→</span>{item}
              </li>
            ))}
          </ul>
        </div>
      )}

      {data?.warnings?.length > 0 && (
        <div>
          <p className="text-xs font-semibold text-amber-500 uppercase mb-2 flex items-center gap-1">
            <AlertTriangle className="w-3 h-3" /> Risk Signals
          </p>
          <ul className="space-y-1">
            {data.warnings.slice(0, 3).map((w: string, i: number) => (
              <li key={i} className="text-xs text-amber-600 dark:text-amber-400">{w}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
