import { useEffect, useState } from 'react'
import { Download, FileSpreadsheet, FileText } from 'lucide-react'
import { exportCSV, exportExcel, exportPDF, getLatestPeriod } from '../api/client'
import { PageHeader } from '../components/UI'
import { AnalyticsFilters, FilterBar, buildFilterParams } from '../components/FilterBar'

function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

export default function Reports() {
  const [filters, setFilters] = useState<AnalyticsFilters>({})

  useEffect(() => {
    getLatestPeriod().then((p) => setFilters({ year: p.year, month: p.month }))
  }, [])

  const params = buildFilterParams(filters)

  const download = async (type: 'csv' | 'excel' | 'pdf') => {
    const res = type === 'csv'
      ? await exportCSV(params)
      : type === 'excel'
        ? await exportExcel(params)
        : await exportPDF(params)
    const ext = type === 'csv' ? 'csv' : type === 'excel' ? 'xlsx' : 'pdf'
    const stamp = new Date().toISOString().slice(0, 10).replace(/-/g, '_')
    downloadBlob(new Blob([res.data]), `finance_report_${stamp}.${ext}`)
  }

  const reports = [
    { icon: FileText, title: 'CSV Export', desc: 'Analytics data in comma-separated format', action: () => download('csv'), label: 'Download CSV' },
    { icon: FileSpreadsheet, title: 'Excel Export', desc: 'Formatted workbook with multiple sheets', action: () => download('excel'), label: 'Download Excel' },
    { icon: Download, title: 'PDF Report', desc: 'Summary report saved as finance_report_YYYY_MM_DD.pdf', action: () => download('pdf'), label: 'Download PDF' },
  ]

  return (
    <div className="max-w-3xl">
      <PageHeader title="Reports" subtitle="Export your financial data" />
      <FilterBar filters={filters} onChange={setFilters} showType={false} showCategory={false} />
      <div className="space-y-4">
        {reports.map(({ icon: Icon, title, desc, action, label }) => (
          <div key={title} className="card p-6 flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="w-12 h-12 rounded-xl bg-brand-600/10 flex items-center justify-center">
                <Icon className="w-6 h-6 text-brand-600" />
              </div>
              <div>
                <h3 className="font-semibold">{title}</h3>
                <p className="text-sm text-zinc-500">{desc}</p>
              </div>
            </div>
            <button onClick={action} className="btn-primary">{label}</button>
          </div>
        ))}
      </div>
    </div>
  )
}
