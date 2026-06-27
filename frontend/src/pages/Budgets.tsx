import { useEffect, useState } from 'react'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { getBudgets, getCategories, createBudget, updateBudget, deleteBudget, getLatestPeriod } from '../api/client'
import { PageHeader, Skeleton } from '../components/UI'
import { ChartTooltip, CHART_AXIS, CHART_GRID, BUDGET_STATUS_COLORS, BUDGET_LIMIT_COLOR } from '../components/ChartTooltip'
import { AnalyticsFilters, FilterBar, buildFilterParams, periodLabel } from '../components/FilterBar'

const statusColor: Record<string, string> = {
  safe: '#22c55e', near: '#f59e0b', over: '#ef4444',
  exceeded: '#ef4444', on_track: '#22c55e', warning: '#f59e0b', danger: '#ef4444',
}

function budgetLimit(b: any) {
  return b.limit ?? b.budget_limit ?? b.budget?.limit ?? 0
}

function budgetActual(b: any) {
  return b.actual_expense ?? b.actual_amount ?? 0
}

export default function Budgets() {
  const [budgets, setBudgets] = useState<any[]>([])
  const [categories, setCategories] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [form, setForm] = useState({ category_id: '', limit_amount: '' })
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editLimit, setEditLimit] = useState('')
  const [filters, setFilters] = useState<AnalyticsFilters>({})
  const [ready, setReady] = useState(false)

  const load = () => {
    if (!ready) return
    setLoading(true)
    Promise.all([getBudgets(buildFilterParams(filters)), getCategories()])
      .then(([b, c]) => {
        setBudgets(b)
        setCategories(c.filter((x: any) => x.category_type === 'expense'))
      })
      .catch(console.error)
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    getLatestPeriod()
      .then((p) => setFilters({ year: p.year, month: p.month }))
      .finally(() => setReady(true))
  }, [])

  useEffect(() => { load() }, [filters, ready])

  const chartData = budgets.map((b) => ({
    name: b.category_name,
    budget: budgetLimit(b),
    actual: budgetActual(b),
    usage: b.usage_percent ?? 0,
    status: b.status,
  }))

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.category_id || !form.limit_amount) return
    setSaving(true)
    setMessage('')
    const categoryId = Number(form.category_id)
    const payload = {
      category_id: categoryId,
      year: filters.year ?? new Date().getFullYear(),
      month: filters.month ?? new Date().getMonth() + 1,
      limit_amount: form.limit_amount,
    }
    const existing = budgets.find((b) => b.category_id === categoryId)
    try {
      if (existing) {
        await updateBudget(existing.id, payload)
        setMessage('Budget updated successfully.')
      } else {
        await createBudget(payload)
        setMessage('Budget created successfully.')
      }
      setForm({ category_id: '', limit_amount: '' })
      load()
    } catch (err: any) {
      const detail = err?.response?.data?.detail
      setMessage(typeof detail === 'string' ? detail : 'Failed to save budget.')
    } finally {
      setSaving(false)
    }
  }

  const handleInlineSave = async (budget: any) => {
    if (!editLimit) return
    try {
      await updateBudget(budget.id, {
        category_id: budget.category_id,
        year: budget.year,
        month: budget.month,
        limit_amount: editLimit,
      })
      setEditingId(null)
      setEditLimit('')
      setMessage(`Updated budget for ${budget.category_name}.`)
      load()
    } catch (err: any) {
      setMessage(err?.response?.data?.detail || 'Update failed.')
    }
  }

  const handleDelete = async (id: number) => {
    if (!confirm('Delete this budget?')) return
    await deleteBudget(id)
    load()
  }

  const formHasExisting = budgets.some((b) => b.category_id === Number(form.category_id))

  return (
    <div>
      <PageHeader title="Budgets" subtitle={`Monthly limits — ${periodLabel(filters)}`} />

      <FilterBar filters={filters} onChange={setFilters} showType={false} showCategory={false} />

      <div className="card p-6 mb-6">
        <h3 className="font-semibold mb-2">What is a budget?</h3>
        <p className="text-sm text-zinc-500 mb-4">
          A monthly spending cap for each expense category. Select a category and set your limit — if one already exists, it will be updated.
        </p>
        <form onSubmit={handleSave} className="flex flex-wrap gap-3 items-end">
          <div>
            <label className="text-xs text-zinc-500 block mb-1">Category</label>
            <select
              className="px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent text-sm min-w-[160px]"
              value={form.category_id}
              onChange={(e) => setForm((f) => ({ ...f, category_id: e.target.value }))}
            >
              <option value="">Select...</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs text-zinc-500 block mb-1">Monthly Limit</label>
            <input
              type="number"
              className="px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent text-sm w-40"
              placeholder="Amount"
              value={form.limit_amount}
              onChange={(e) => setForm((f) => ({ ...f, limit_amount: e.target.value }))}
            />
          </div>
          <button type="submit" disabled={saving} className="btn-primary">
            {saving ? 'Saving...' : formHasExisting ? 'Update Budget' : 'Add Budget'}
          </button>
        </form>
        {message && (
          <p className={`text-sm mt-3 ${message.includes('success') || message.includes('Updated') ? 'text-emerald-500' : 'text-red-400'}`}>
            {message}
          </p>
        )}
      </div>

      {loading ? (
        <div className="space-y-4">{Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-20" />)}</div>
      ) : budgets.length === 0 ? (
        <div className="card p-12 text-center">
          <p className="text-zinc-500">No budgets for {periodLabel(filters)}. Create one above.</p>
        </div>
      ) : (
        <>
          <div className="card p-6 mb-6">
            <h3 className="font-semibold mb-4">Budget vs Expense</h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke={CHART_GRID} />
                <XAxis dataKey="name" tick={CHART_AXIS} />
                <YAxis tick={CHART_AXIS} />
                <Tooltip content={<ChartTooltip />} />
                <Bar dataKey="budget" fill={BUDGET_LIMIT_COLOR} name="Budget Limit" radius={4} />
                <Bar dataKey="actual" name="Actual Spent" radius={4}>
                  {chartData.map((entry, i) => (
                    <Cell key={i} fill={statusColor[entry.status] || BUDGET_STATUS_COLORS[entry.status] || '#06b6d4'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="grid gap-4">
            {budgets.map((b) => {
              const usage = b.usage_percent ?? 0
              const limit = budgetLimit(b)
              const actual = budgetActual(b)
              const isEditing = editingId === b.id

              return (
                <div key={b.id} className="card p-5">
                  <div className="flex justify-between items-center mb-3">
                    <span className="font-medium">{b.category_name}</span>
                    <div className="flex items-center gap-3">
                      <span className="text-sm text-zinc-500">{usage.toFixed(0)}% used</span>
                      <button
                        onClick={() => { setEditingId(b.id); setEditLimit(String(limit)) }}
                        className="text-xs text-brand-500 hover:underline"
                      >
                        Edit
                      </button>
                      <button onClick={() => handleDelete(b.id)} className="text-xs text-red-500 hover:underline">Delete</button>
                    </div>
                  </div>

                  <div className="h-2 rounded-full bg-zinc-200 dark:bg-zinc-800 overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all"
                      style={{
                        width: `${Math.min(100, usage)}%`,
                        background: usage >= 100 ? '#ef4444' : usage >= 85 ? '#f59e0b' : '#22c55e',
                      }}
                    />
                  </div>

                  {isEditing ? (
                    <div className="flex gap-2 mt-3 items-end">
                      <div className="flex-1">
                        <label className="text-xs text-zinc-500 block mb-1">Monthly Limit</label>
                        <input
                          type="number"
                          className="w-full px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent text-sm"
                          value={editLimit}
                          onChange={(e) => setEditLimit(e.target.value)}
                        />
                      </div>
                      <button onClick={() => handleInlineSave(b)} className="btn-primary text-sm">Save</button>
                      <button onClick={() => setEditingId(null)} className="btn-secondary text-sm">Cancel</button>
                    </div>
                  ) : (
                    <div className="grid grid-cols-2 gap-4 mt-3">
                      <div>
                        <p className="text-xs font-medium text-zinc-500 uppercase tracking-wide">Spent</p>
                        <p className="font-mono font-semibold mt-0.5">{actual.toLocaleString()}</p>
                      </div>
                      <div className="text-right">
                        <p className="text-xs font-medium text-zinc-500 uppercase tracking-wide">Monthly Limit</p>
                        <p className="font-mono font-semibold mt-0.5">{limit.toLocaleString()}</p>
                      </div>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </>
      )}
    </div>
  )
}
