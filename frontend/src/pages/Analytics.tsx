import { useEffect, useState } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts'
import { getAnalyticsSnapshot } from '../api/client'
import { KPICard, PageHeader, Skeleton } from '../components/UI'
import { ChartTooltip, CHART_AXIS, CHART_GRID, CHART_LEGEND } from '../components/ChartTooltip'

export default function Analytics() {
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const now = new Date()

  useEffect(() => {
    getAnalyticsSnapshot({ year: now.getFullYear(), month: now.getMonth() + 1 })
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div><PageHeader title="Analytics" /><Skeleton className="h-96" /></div>

  const monthly = data?.monthly_stats || []
  const categories = data?.category_ranking || []
  const fmt = (n: number) => n?.toLocaleString() ?? '—'

  return (
    <div>
      <PageHeader title="Analytics" subtitle="Deep insights into your financial health" />

      <div className="grid grid-cols-3 gap-4 mb-8">
        <KPICard title="Monthly Income" value={fmt(data?.monthly_income)} accent="bg-emerald-500" />
        <KPICard title="Monthly Expense" value={fmt(data?.monthly_expense)} accent="bg-red-500" />
        <KPICard title="Balance" value={fmt(data?.monthly_balance)} accent="bg-brand-500" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="card p-6">
          <h3 className="font-semibold mb-4">Growth Trends</h3>
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={monthly}>
              <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID} />
              <XAxis dataKey="month_label" tick={CHART_AXIS} />
              <YAxis tick={CHART_AXIS} />
              <Tooltip content={<ChartTooltip />} />
              <Line type="monotone" dataKey="income" stroke="#22c55e" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="expense" stroke="#ef4444" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="balance" stroke="#3b82f6" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="card p-6">
          <h3 className="font-semibold mb-4">Category Ranking</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={categories.slice(0, 8)}>
              <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID} />
              <XAxis dataKey="category_name" tick={CHART_AXIS} />
              <YAxis tick={CHART_AXIS} />
              <Tooltip content={<ChartTooltip />} />
                <Bar dataKey="total_amount" fill="#6366f1" radius={4} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead className="border-b border-zinc-200 dark:border-zinc-800">
            <tr>{['Category', 'Total', 'Average', '% of Total', 'Transactions'].map((h) => (
              <th key={h} className="px-4 py-3 text-left text-xs text-zinc-500 uppercase">{h}</th>
            ))}</tr>
          </thead>
          <tbody>
            {categories.map((c: any) => (
              <tr key={c.category_name} className="border-b border-zinc-100 dark:border-zinc-800">
                <td className="px-4 py-3 font-medium">{c.category_name}</td>
                <td className="px-4 py-3">{c.total_amount?.toLocaleString()}</td>
                <td className="px-4 py-3">{c.average_amount?.toLocaleString()}</td>
                <td className="px-4 py-3">{c.percent_of_total?.toFixed(1)}%</td>
                <td className="px-4 py-3">{c.transaction_count}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
