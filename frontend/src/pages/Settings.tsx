import { useEffect, useState } from 'react'
import { Settings as SettingsIcon, Database, Moon, Sun, CheckCircle, XCircle } from 'lucide-react'
import { getSettings, getHealth, updateTheme, createBackup } from '../api/client'
import { useTheme } from '../context/ThemeContext'
import { PageHeader, Skeleton } from '../components/UI'

export default function Settings() {
  const { theme, toggleTheme } = useTheme()
  const [settings, setSettings] = useState<any>(null)
  const [health, setHealth] = useState<any>(null)
  const [backupMsg, setBackupMsg] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([getSettings(), getHealth()])
      .then(([s, h]) => { setSettings(s); setHealth(h) })
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [])

  const handleTheme = async (t: 'light' | 'dark') => {
    await updateTheme(t)
    if ((theme === 'dark') !== (t === 'dark')) toggleTheme()
  }

  const handleBackup = async () => {
    try {
      const res = await createBackup()
      setBackupMsg(`Backup saved: ${res.path}`)
    } catch {
      setBackupMsg('Backup failed')
    }
  }

  if (loading) return <div><PageHeader title="Settings" /><Skeleton className="h-64" /></div>

  return (
    <div className="max-w-2xl">
      <PageHeader title="Settings" subtitle="Application preferences and data management" />

      <div className="space-y-4">
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-4">
            <SettingsIcon className="w-5 h-5 text-brand-500" />
            <h3 className="font-semibold">General</h3>
          </div>
          <dl className="space-y-3 text-sm">
            <div className="flex justify-between"><dt className="text-zinc-500">App</dt><dd>{settings?.app_name} v{settings?.version}</dd></div>
            <div className="flex justify-between"><dt className="text-zinc-500">Currency</dt><dd>{settings?.currency}</dd></div>
            <div className="flex justify-between items-center">
              <dt className="text-zinc-500">AI Assistant</dt>
              <dd className="flex items-center gap-1">
                {health?.ai_configured ? <><CheckCircle className="w-4 h-4 text-emerald-500" /> Configured</> : <><XCircle className="w-4 h-4 text-red-500" /> Not configured</>}
              </dd>
            </div>
          </dl>
        </div>

        <div className="card p-6">
          <div className="flex items-center gap-2 mb-4">
            {theme === 'dark' ? <Moon className="w-5 h-5" /> : <Sun className="w-5 h-5" />}
            <h3 className="font-semibold">Appearance</h3>
          </div>
          <div className="flex gap-3">
            <button onClick={() => handleTheme('light')} className={`btn-secondary flex-1 ${theme === 'light' ? 'ring-2 ring-brand-500' : ''}`}>Light</button>
            <button onClick={() => handleTheme('dark')} className={`btn-secondary flex-1 ${theme === 'dark' ? 'ring-2 ring-brand-500' : ''}`}>Dark</button>
          </div>
        </div>

        <div className="card p-6">
          <div className="flex items-center gap-2 mb-4">
            <Database className="w-5 h-5 text-brand-500" />
            <h3 className="font-semibold">Database Backup</h3>
          </div>
          <p className="text-sm text-zinc-500 mb-4">Create a snapshot of your SQLite database.</p>
          <button onClick={handleBackup} className="btn-primary">Create Backup</button>
          {backupMsg && <p className="text-xs text-zinc-500 mt-3">{backupMsg}</p>}
        </div>
      </div>
    </div>
  )
}
