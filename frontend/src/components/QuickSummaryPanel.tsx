interface QuickSummaryProps {
  summary: {
    highest_expense_category?: string
    highest_income_category?: string
    current_saving?: number
    budget_status?: string
    largest_transaction?: string
    average_daily_expense?: number
  }
}

export function QuickSummaryPanel({ summary }: QuickSummaryProps) {
  const fmt = (n: number | undefined) => (n != null ? Number(n).toLocaleString() : '—')

  const items = [
    ['Top Expense', summary.highest_expense_category],
    ['Top Income', summary.highest_income_category],
    ['Current Saving', fmt(summary.current_saving)],
    ['Budget Status', summary.budget_status],
    ['Largest Transaction', summary.largest_transaction],
    ['Avg Daily Expense', fmt(summary.average_daily_expense)],
  ]

  return (
    <div className="card p-5">
      <h3 className="font-semibold mb-4">Quick Summary</h3>
      <dl className="space-y-3 text-sm">
        {items.map(([label, value]) => (
          <div key={label as string}>
            <dt className="text-xs font-medium text-zinc-500 uppercase tracking-wide">{label}</dt>
            <dd className="font-medium mt-0.5">{value || '—'}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
