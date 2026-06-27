export type AnalyticsFilters = {
  year?: number
  month?: number
  category_id?: number | ''
  transaction_type?: '' | 'income' | 'expense'
}

type CategoryOption = { id: number; name: string }

type FilterBarProps = {
  filters: AnalyticsFilters
  onChange: (filters: AnalyticsFilters) => void
  categories?: CategoryOption[]
  showType?: boolean
  showCategory?: boolean
}

const MONTHS = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
]

export function buildFilterParams(filters: AnalyticsFilters): Record<string, unknown> {
  const params: Record<string, unknown> = {}
  if (filters.year) params.year = filters.year
  if (filters.month) params.month = filters.month
  if (filters.category_id) params.category_id = filters.category_id
  if (filters.transaction_type) params.transaction_type = filters.transaction_type
  return params
}

export function FilterBar({
  filters,
  onChange,
  categories = [],
  showType = true,
  showCategory = true,
}: FilterBarProps) {
  const currentYear = new Date().getFullYear()
  const years = Array.from({ length: 6 }, (_, i) => currentYear - i)

  const set = (patch: Partial<AnalyticsFilters>) => onChange({ ...filters, ...patch })

  return (
    <div className="card p-4 mb-6 flex flex-wrap gap-3 items-end">
      <div>
        <label className="text-xs text-zinc-500 block mb-1">Year</label>
        <select
          className="px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent text-sm min-w-[100px]"
          value={filters.year ?? ''}
          onChange={(e) => set({ year: e.target.value ? Number(e.target.value) : undefined })}
        >
          <option value="">All</option>
          {years.map((y) => <option key={y} value={y}>{y}</option>)}
        </select>
      </div>
      <div>
        <label className="text-xs text-zinc-500 block mb-1">Month</label>
        <select
          className="px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent text-sm min-w-[130px]"
          value={filters.month ?? ''}
          onChange={(e) => set({ month: e.target.value ? Number(e.target.value) : undefined })}
        >
          <option value="">All</option>
          {MONTHS.map((name, i) => <option key={name} value={i + 1}>{name}</option>)}
        </select>
      </div>
      {showCategory && (
        <div>
          <label className="text-xs text-zinc-500 block mb-1">Category</label>
          <select
            className="px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent text-sm min-w-[150px]"
            value={filters.category_id ?? ''}
            onChange={(e) => set({ category_id: e.target.value ? Number(e.target.value) : '' })}
          >
            <option value="">All</option>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </div>
      )}
      {showType && (
        <div>
          <label className="text-xs text-zinc-500 block mb-1">Type</label>
          <select
            className="px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent text-sm min-w-[120px]"
            value={filters.transaction_type ?? ''}
            onChange={(e) => set({ transaction_type: (e.target.value || '') as AnalyticsFilters['transaction_type'] })}
          >
            <option value="">All</option>
            <option value="income">Income</option>
            <option value="expense">Expense</option>
          </select>
        </div>
      )}
      <button
        type="button"
        className="btn-secondary text-sm"
        onClick={() => onChange({})}
      >
        Reset
      </button>
    </div>
  )
}

export function periodLabel(filters: AnalyticsFilters): string {
  if (filters.year && filters.month) return `${filters.month}/${filters.year}`
  if (filters.year) return String(filters.year)
  return 'All periods'
}
