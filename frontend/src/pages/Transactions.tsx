import { useEffect, useState } from 'react'
import { Plus, Pencil, Trash2 } from 'lucide-react'
import {
  getTransactions, getCategories, createTransaction, updateTransaction, deleteTransaction,
} from '../api/client'
import { PageHeader, Skeleton } from '../components/UI'
import { AnalyticsFilters, FilterBar, buildFilterParams } from '../components/FilterBar'

export default function Transactions() {
  const [items, setItems] = useState<any[]>([])
  const [categories, setCategories] = useState<any[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [filters, setFilters] = useState<AnalyticsFilters>({})
  const [search, setSearch] = useState('')
  const [modal, setModal] = useState(false)
  const [editing, setEditing] = useState<any>(null)
  const [form, setForm] = useState({
    category_id: '', amount: '', transaction_type: 'expense',
    description: '', transaction_date: new Date().toISOString().slice(0, 10),
  })

  const load = () => {
    setLoading(true)
    const params = {
      ...buildFilterParams(filters),
      search_text: search,
      page,
      page_size: 25,
    }
    Promise.all([getTransactions(params), getCategories()])
      .then(([tx, cats]) => { setItems(tx.items); setTotal(tx.total); setCategories(cats) })
      .catch(console.error)
      .finally(() => setLoading(false))
  }

  useEffect(() => { setPage(1) }, [filters, search])
  useEffect(load, [page, filters, search])

  const openCreate = () => {
    setEditing(null)
    setForm({ category_id: '', amount: '', transaction_type: 'expense', description: '', transaction_date: new Date().toISOString().slice(0, 10) })
    setModal(true)
  }

  const openEdit = (tx: any) => {
    setEditing(tx)
    setForm({
      category_id: String(tx.category_id),
      amount: String(tx.amount),
      transaction_type: tx.transaction_type,
      description: tx.description,
      transaction_date: tx.transaction_date,
    })
    setModal(true)
  }

  const save = async () => {
    const payload = { ...form, category_id: Number(form.category_id), amount: Number(form.amount) }
    if (editing) await updateTransaction(editing.id, payload)
    else await createTransaction(payload)
    setModal(false)
    load()
  }

  const remove = async (id: number) => {
    if (!confirm('Delete this transaction?')) return
    await deleteTransaction(id)
    load()
  }

  return (
    <div>
      <PageHeader
        title="Transactions"
        subtitle={`${total} matching records`}
        action={<button onClick={openCreate} className="btn-primary gap-2"><Plus className="w-4 h-4" /> Add Transaction</button>}
      />

      <FilterBar filters={filters} onChange={setFilters} categories={categories} />

      <div className="mb-4">
        <input
          type="search"
          placeholder="Search description..."
          className="w-full max-w-sm px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent text-sm"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      <div className="card overflow-hidden">
        {loading ? (
          <div className="p-6 space-y-3">{Array.from({ length: 8 }).map((_, i) => <Skeleton key={i} className="h-10" />)}</div>
        ) : (
          <table className="w-full text-sm">
            <thead className="border-b border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/50">
              <tr>
                {['Date', 'Description', 'Category', 'Type', 'Amount', 'Actions'].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-medium text-zinc-500 uppercase">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {items.map((tx) => (
                <tr key={tx.id} className="border-b border-zinc-100 dark:border-zinc-800 hover:bg-zinc-50 dark:hover:bg-zinc-800/50">
                  <td className="px-4 py-3">{tx.transaction_date}</td>
                  <td className="px-4 py-3 font-medium">{tx.description}</td>
                  <td className="px-4 py-3">{tx.category_name}</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs ${tx.transaction_type === 'income' ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-400' : 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'}`}>
                      {tx.transaction_type}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono">{Number(tx.amount).toLocaleString()}</td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <button onClick={() => openEdit(tx)} className="p-1.5 rounded-lg hover:bg-zinc-100 dark:hover:bg-zinc-800"><Pencil className="w-4 h-4" /></button>
                      <button onClick={() => remove(tx.id)} className="p-1.5 rounded-lg hover:bg-red-50 dark:hover:bg-red-900/20 text-red-500"><Trash2 className="w-4 h-4" /></button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <div className="flex items-center justify-between px-4 py-3 border-t border-zinc-200 dark:border-zinc-800">
          <span className="text-sm text-zinc-500">Page {page} — {total} total</span>
          <div className="flex gap-2">
            <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)} className="btn-secondary disabled:opacity-40">Previous</button>
            <button disabled={page * 25 >= total} onClick={() => setPage((p) => p + 1)} className="btn-secondary disabled:opacity-40">Next</button>
          </div>
        </div>
      </div>

      {modal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="card p-6 w-full max-w-md">
            <h2 className="text-lg font-bold mb-4">{editing ? 'Edit' : 'Add'} Transaction</h2>
            <div className="space-y-3">
              {[
                { key: 'description', label: 'Description', type: 'text' },
                { key: 'amount', label: 'Amount', type: 'number' },
                { key: 'transaction_date', label: 'Date', type: 'date' },
              ].map(({ key, label, type }) => (
                <div key={key}>
                  <label className="text-xs text-zinc-500">{label}</label>
                  <input type={type} className="w-full mt-1 px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent" value={(form as any)[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />
                </div>
              ))}
              <div>
                <label className="text-xs text-zinc-500">Type</label>
                <select className="w-full mt-1 px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent" value={form.transaction_type} onChange={(e) => setForm({ ...form, transaction_type: e.target.value })}>
                  <option value="expense">Expense</option>
                  <option value="income">Income</option>
                </select>
              </div>
              <div>
                <label className="text-xs text-zinc-500">Category</label>
                <select className="w-full mt-1 px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent" value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })}>
                  <option value="">Select category</option>
                  {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>
            </div>
            <div className="flex gap-3 mt-6">
              <button onClick={save} className="btn-primary flex-1">Save</button>
              <button onClick={() => setModal(false)} className="btn-secondary flex-1">Cancel</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
