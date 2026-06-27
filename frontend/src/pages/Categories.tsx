import { useEffect, useState } from 'react'
import { Plus, Pencil, Trash2 } from 'lucide-react'
import {
  getCategories, createCategory, updateCategory, deleteCategory,
} from '../api/client'
import { PageHeader, Skeleton } from '../components/UI'

const DEFAULT_COLORS = ['#3b82f6', '#10b981', '#f43f5e', '#f97316', '#a855f7', '#06b6d4', '#eab308']

export default function Categories() {
  const [items, setItems] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [modal, setModal] = useState(false)
  const [editing, setEditing] = useState<any>(null)
  const [message, setMessage] = useState('')
  const [form, setForm] = useState({
    name: '', category_type: 'expense', color: DEFAULT_COLORS[0], icon: '📁',
  })

  const load = () => {
    setLoading(true)
    getCategories()
      .then(setItems)
      .catch(console.error)
      .finally(() => setLoading(false))
  }

  useEffect(load, [])

  const openCreate = () => {
    setEditing(null)
    setForm({ name: '', category_type: 'expense', color: DEFAULT_COLORS[0], icon: '📁' })
    setModal(true)
  }

  const openEdit = (cat: any) => {
    setEditing(cat)
    setForm({
      name: cat.name,
      category_type: cat.category_type,
      color: cat.color || DEFAULT_COLORS[0],
      icon: cat.icon || '📁',
    })
    setModal(true)
  }

  const save = async () => {
    if (!form.name.trim()) return
    setMessage('')
    try {
      if (editing) await updateCategory(editing.id, form)
      else await createCategory(form)
      setModal(false)
      load()
    } catch (err: any) {
      setMessage(err?.response?.data?.detail || 'Failed to save category.')
    }
  }

  const remove = async (id: number) => {
    if (!confirm('Delete this category?')) return
    try {
      await deleteCategory(id)
      load()
    } catch (err: any) {
      setMessage(err?.response?.data?.detail || 'Cannot delete category in use.')
    }
  }

  return (
    <div>
      <PageHeader
        title="Categories"
        subtitle="Manage income and expense categories"
        action={<button onClick={openCreate} className="btn-primary gap-2"><Plus className="w-4 h-4" /> Add Category</button>}
      />

      {message && <p className="text-sm text-red-400 mb-4">{message}</p>}

      <div className="card overflow-hidden">
        {loading ? (
          <div className="p-6 space-y-3">{Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-10" />)}</div>
        ) : items.length === 0 ? (
          <p className="p-8 text-center text-zinc-500">No categories yet.</p>
        ) : (
          <table className="w-full text-sm">
            <thead className="border-b border-zinc-200 dark:border-zinc-800 bg-zinc-50 dark:bg-zinc-900/50">
              <tr>
                {['Icon', 'Name', 'Type', 'Color', 'Actions'].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-medium text-zinc-500 uppercase">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {items.map((cat) => (
                <tr key={cat.id} className="border-b border-zinc-100 dark:border-zinc-800 hover:bg-zinc-50 dark:hover:bg-zinc-800/50">
                  <td className="px-4 py-3 text-lg">{cat.icon || '📁'}</td>
                  <td className="px-4 py-3 font-medium">{cat.name}</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs ${cat.category_type === 'income' ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-400' : 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400'}`}>
                      {cat.category_type}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span className="inline-flex items-center gap-2">
                      <span className="w-4 h-4 rounded-full border border-zinc-300" style={{ background: cat.color }} />
                      <span className="font-mono text-xs text-zinc-500">{cat.color}</span>
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex gap-2">
                      <button onClick={() => openEdit(cat)} className="p-1.5 rounded-lg hover:bg-zinc-100 dark:hover:bg-zinc-800"><Pencil className="w-4 h-4" /></button>
                      <button onClick={() => remove(cat.id)} className="p-1.5 rounded-lg hover:bg-red-50 dark:hover:bg-red-900/20 text-red-500"><Trash2 className="w-4 h-4" /></button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {modal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="card p-6 w-full max-w-md">
            <h2 className="text-lg font-bold mb-4">{editing ? 'Edit' : 'Add'} Category</h2>
            <div className="space-y-3">
              <div>
                <label className="text-xs text-zinc-500">Name</label>
                <input className="w-full mt-1 px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </div>
              <div>
                <label className="text-xs text-zinc-500">Type</label>
                <select className="w-full mt-1 px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent" value={form.category_type} onChange={(e) => setForm({ ...form, category_type: e.target.value })}>
                  <option value="expense">Expense</option>
                  <option value="income">Income</option>
                </select>
              </div>
              <div>
                <label className="text-xs text-zinc-500">Icon</label>
                <input className="w-full mt-1 px-3 py-2 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent" value={form.icon} onChange={(e) => setForm({ ...form, icon: e.target.value })} />
              </div>
              <div>
                <label className="text-xs text-zinc-500">Color</label>
                <div className="flex gap-2 mt-1 flex-wrap">
                  {DEFAULT_COLORS.map((c) => (
                    <button
                      key={c}
                      type="button"
                      className={`w-8 h-8 rounded-full border-2 ${form.color === c ? 'border-brand-500' : 'border-transparent'}`}
                      style={{ background: c }}
                      onClick={() => setForm({ ...form, color: c })}
                    />
                  ))}
                  <input type="color" className="w-8 h-8 rounded cursor-pointer" value={form.color} onChange={(e) => setForm({ ...form, color: e.target.value })} />
                </div>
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
