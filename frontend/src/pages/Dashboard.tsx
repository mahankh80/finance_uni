import { useEffect, useState } from 'react'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, BarChart, Bar, Legend,
} from 'recharts'
import { Link } from 'react-router-dom'
import { getDashboard, getCategories, getLatestPeriod } from '../api/client'
import { KPICard, Skeleton, PageHeader } from '../components/UI'
import {
  ChartTooltip, CHART_AXIS, CHART_GRID, CHART_LEGEND,
  BUDGET_STATUS_COLORS, BUDGET_LIMIT_COLOR,
} from '../components/ChartTooltip'
import { SpendingHeatmap } from '../components/SpendingHeatmap'
import { AICoachPanel } from '../components/AICoachPanel'
import { QuickSummaryPanel } from '../components/QuickSummaryPanel'
import { ExpenseTreemap } from '../components/ExpenseTreemap'
import { AnalyticsFilters, FilterBar, buildFilterParams, periodLabel } from '../components/FilterBar'

export default function Dashboard() {
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [categories, setCategories] = useState<any[]>([])
  const [filters, setFilters] = useState<AnalyticsFilters>({})
  const [ready, setReady] = useState(false)

  useEffect(() => {
    Promise.all([getLatestPeriod(), getCategories()])
      .then(([period, cats]) => {
        setFilters({ year: period.year, month: period.month })
        setCategories(cats)
        setReady(true)
      })
      .catch(() => setReady(true))
  }, [])

  useEffect(() => {
    if (!ready) return
    setLoading(true)
    getDashboard(buildFilterParams(filters))
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [filters, ready])

  if (!ready || loading) {
    return (
      <div className="flex gap-6">
        <div className="flex-1">
          <PageHeader title="Dashboard" subtitle="Your financial overview" />
          <Skeleton className="h-16 mb-6" />
          <div className="grid grid-cols-3 gap-4 mb-8">
            {Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-28" />)}
          </div>
          <div className="grid grid-cols-2 gap-6"><Skeleton className="h-80" /><Skeleton className="h-80" /></div>
        </div>
        <Skeleton className="w-72 h-96" />
      </div>
    )
  }

  const kpis = data?.kpis || {}
  const cashFlow = data?.cash_flow || []
  const categoriesData = data?.expense_categories || []
  const incomeExpense = data?.income_expense_slices || []
  const budgets = (data?.budget_rows || []).filter((b: { budget_amount: number }) => b.budget_amount > 0)
  const heatmap = data?.heatmap_matrix || {}
  const recent = data?.recent_transactions || []
  const summary = data?.quick_summary || {}
  const fmt = (n: number) => (n != null ? Number(n).toLocaleString() : '—')

  const budgetChartData = budgets.map((b: any) => ({
    ...b,
    name: b.category_name,
  }))

  const sidebar = (
    <div className="space-y-4 sticky top-8">
      <AICoachPanel />
      <QuickSummaryPanel summary={summary} />
    </div>
  )

  return (
    <>
      <div className="flex gap-6 items-start">
        <div className="flex-1 min-w-0">
          <PageHeader
            title="Dashboard"
            subtitle={`Financial overview — ${periodLabel(filters)}`}
          />

          <FilterBar filters={filters} onChange={setFilters} categories={categories} />

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
            <KPICard title="Income" value={fmt(kpis.income)} subtitle="This period" trend={kpis.income_trend?.label} accent="bg-emerald-500" icon="📈" />
            <KPICard title="Expense" value={fmt(kpis.expense)} subtitle="This period" trend={kpis.expense_trend?.label} accent="bg-red-500" icon="📉" />
            <KPICard title="Balance" value={fmt(kpis.balance)} subtitle="Income − Expense" trend={kpis.balance_trend?.label} accent="bg-brand-500" icon="💰" />
            <KPICard title="Budget Usage" value={`${kpis.budget_usage_percent?.toFixed(1) ?? 0}%`} subtitle="Of monthly budget" accent="bg-amber-500" icon="🎯" />
            <KPICard title="Transactions" value={String(kpis.transaction_count ?? 0)} subtitle="Recorded entries" accent="bg-sky-500" icon="🧾" />
            <KPICard title="Savings Rate" value={`${kpis.saving_rate_percent?.toFixed(1) ?? 0}%`} subtitle="Of total income" accent="bg-violet-500" icon="✨" />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
            <div className="card p-6">
              <h3 className="font-semibold mb-1">Income vs Expense</h3>
              <p className="text-xs text-zinc-500 mb-4">Share of total cash flow this period</p>
              {incomeExpense.length > 0 ? (
                <ResponsiveContainer width="100%" height={260}>
                  <PieChart>
                    <Pie
                      data={incomeExpense}
                      dataKey="amount"
                      nameKey="label"
                      cx="50%" cy="50%"
                      innerRadius={55}
                      outerRadius={95}
                      paddingAngle={3}
                      label={({ label, percent }) => `${label} ${(percent * 100).toFixed(0)}%`}
                      labelLine={{ stroke: '#94a3b8' }}
                    >
                      <Cell fill="#10b981" />
                      <Cell fill="#f43f5e" />
                    </Pie>
                    <Tooltip content={<ChartTooltip />} />
                    <Legend wrapperStyle={CHART_LEGEND} />
                  </PieChart>
                </ResponsiveContainer>
              ) : <p className="text-sm text-zinc-500 py-12 text-center">No income/expense data</p>}
            </div>

            <div className="card p-6">
              <h3 className="font-semibold mb-1">Income / Expense / Balance Trend</h3>
              <p className="text-xs text-zinc-500 mb-4">Last 12 months — hover for values</p>
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={cashFlow}>
                  <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID} />
                  <XAxis dataKey="month_label" tick={CHART_AXIS} />
                  <YAxis tick={CHART_AXIS} />
                  <Tooltip content={<ChartTooltip />} />
                  <Legend wrapperStyle={CHART_LEGEND} />
                  <Line type="monotone" dataKey="income" stroke="#10b981" strokeWidth={2} dot={false} name="Income" />
                  <Line type="monotone" dataKey="expense" stroke="#f43f5e" strokeWidth={2} dot={false} name="Expense" />
                  <Line type="monotone" dataKey="balance" stroke="#6366f1" strokeWidth={2} dot={false} name="Balance" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
            <div className="card p-6">
              <h3 className="font-semibold mb-1">Expense Treemap</h3>
              <p className="text-xs text-zinc-500 mb-4">Category share — small slices grouped as Other</p>
              <ExpenseTreemap categories={categoriesData} />
            </div>

            <div className="card p-6">
              <div className="mb-2">
                <h3 className="font-semibold">Budget Comparison</h3>
                <p className="text-xs text-zinc-500 mt-1">
                  Monthly spending limit per category.{' '}
                  <Link to="/budgets" className="text-brand-500 hover:underline">Edit budgets →</Link>
                </p>
              </div>
              {budgetChartData.length > 0 ? (
                <ResponsiveContainer width="100%" height={Math.max(220, budgetChartData.length * 36)}>
                  <BarChart data={budgetChartData} layout="vertical" margin={{ left: 8, right: 16 }} barGap={2}>
                    <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID} horizontal={false} />
                    <XAxis type="number" tick={CHART_AXIS} tickFormatter={(v) => v.toLocaleString()} />
                    <YAxis type="category" dataKey="category_name" tick={CHART_AXIS} width={88} />
                    <Tooltip
                      content={<ChartTooltip />}
                      formatter={(value: number, name: string, props: any) => {
                        if (name === 'Actual Spent') return [`${value.toLocaleString()} (${props.payload.usage_percent}%)`, name]
                        return [value.toLocaleString(), name]
                      }}
                    />
                    <Legend wrapperStyle={CHART_LEGEND} />
                    <Bar dataKey="budget_amount" fill={BUDGET_LIMIT_COLOR} name="Budget Limit" barSize={14} radius={[0, 4, 4, 0]} />
                    <Bar dataKey="actual_amount" name="Actual Spent" barSize={10} radius={[0, 4, 4, 0]}>
                      {budgetChartData.map((entry: { status: string }, i: number) => (
                        <Cell key={i} fill={BUDGET_STATUS_COLORS[entry.status] || '#06b6d4'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className="py-12 text-center">
                  <p className="text-sm text-zinc-500">No budgets defined for this month.</p>
                  <Link to="/budgets" className="btn-primary mt-4 inline-block text-sm">Create Budget</Link>
                </div>
              )}
            </div>
          </div>

          <div className="card p-6 mb-6">
            <h3 className="font-semibold mb-1">Spending Heatmap</h3>
            <p className="text-xs text-zinc-500 mb-4">Daily expense intensity by weekday and week</p>
            <SpendingHeatmap
              matrix={heatmap.matrix || []}
              xLabels={heatmap.x_labels || []}
              yLabels={heatmap.y_labels || []}
              dates={heatmap.dates}
            />
          </div>

          <div className="card p-6">
            <h3 className="font-semibold mb-4">Recent Transactions</h3>
            {recent.length === 0 ? (
              <p className="text-sm text-zinc-500">No transactions yet.</p>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-xs text-zinc-500 border-b border-zinc-200 dark:border-zinc-800">
                    <th className="text-left py-2">Date</th>
                    <th className="text-left py-2">Description</th>
                    <th className="text-left py-2">Category</th>
                    <th className="text-right py-2">Amount</th>
                  </tr>
                </thead>
                <tbody>
                  {recent.map((tx: any) => (
                    <tr key={tx.id} className="border-b border-zinc-100 dark:border-zinc-800/50">
                      <td className="py-2.5 text-zinc-500">{tx.transaction_date}</td>
                      <td className="py-2.5 font-medium">{tx.description}</td>
                      <td className="py-2.5">{tx.category_name}</td>
                      <td className={`py-2.5 text-right font-mono ${tx.transaction_type === 'income' ? 'text-emerald-500' : 'text-red-400'}`}>
                        {Number(tx.amount).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>

        <div className="w-72 shrink-0 hidden xl:block">
          {sidebar}
        </div>
      </div>

      <div className="xl:hidden mt-6">
        {sidebar}
      </div>
    </>
  )
}
