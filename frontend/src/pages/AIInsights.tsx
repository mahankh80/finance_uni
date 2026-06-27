import { useEffect, useState, useRef } from 'react'
import { Send, Sparkles, Trash2, AlertTriangle, Lightbulb, Target } from 'lucide-react'
import {
  getHealthScore, getAIInsights, getBudgetAdvice, getFinancialContext,
  sendAIChat, clearAIConversation,
} from '../api/client'
import { PageHeader, Skeleton } from '../components/UI'

const MODES = [
  { id: 'advisor', label: 'Advisor' },
  { id: 'budget_coach', label: 'Budget Coach' },
  { id: 'expense_explainer', label: 'Trend Explainer' },
  { id: 'monthly_report', label: 'Monthly Report' },
]

const QUICK_PROMPTS = [
  'Am I spending too much?',
  'Why did my expenses increase?',
  'What is my biggest expense?',
  'How should I reduce expenses?',
]

interface AgentResponse {
  message?: string
  answer?: string
  insights?: string[]
  warnings?: string[]
  recommendations?: string[]
  health_score?: number
}

export default function AIInsights() {
  const [health, setHealth] = useState<any>(null)
  const [context, setContext] = useState<any>(null)
  const [insights, setInsights] = useState<string>('')
  const [budgetAdvice, setBudgetAdvice] = useState<string>('')
  const [messages, setMessages] = useState<{ role: string; content: string; meta?: AgentResponse }[]>([])
  const [lastMeta, setLastMeta] = useState<AgentResponse | null>(null)
  const [input, setInput] = useState('')
  const [mode, setMode] = useState('advisor')
  const [streaming, setStreaming] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    getHealthScore().then(setHealth).catch(console.error)
    getFinancialContext().then(setContext).catch(console.error)
    getAIInsights().then((r) => setInsights(r?.message || r?.answer || '')).catch(() => {})
    getBudgetAdvice().then((r) => setBudgetAdvice(r?.message || r?.answer || '')).catch(() => {})
  }, [])

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  const appendAssistant = (content: string, meta?: AgentResponse) => {
    if (meta) setLastMeta(meta)
    setMessages((m) => {
      const last = m[m.length - 1]
      if (last?.role === 'assistant') {
        const copy = [...m]
        copy[copy.length - 1] = { role: 'assistant', content, meta }
        return copy
      }
      return [...m, { role: 'assistant', content, meta }]
    })
  }

  const send = async (text?: string) => {
    const userMsg = (text ?? input).trim()
    if (!userMsg || streaming) return
    setInput('')
    setMessages((m) => [...m, { role: 'user', content: userMsg }])
    setStreaming(true)
    setMessages((m) => [...m, { role: 'assistant', content: '' }])

    try {
      const res = await fetch('/api/ai/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMsg, mode, stream: true }),
      })
      if (!res.ok || !res.body) throw new Error('stream failed')

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let assistant = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        const chunk = decoder.decode(value)
        for (const line of chunk.split('\n')) {
          if (!line.startsWith('data: ')) continue
          try {
            const data = JSON.parse(line.slice(6))
            if (data.error) throw new Error(data.error)
            if (data.chunk) {
              assistant += data.chunk
              appendAssistant(assistant)
            }
            if (data.done && data.response) {
              const answer = data.response.message || data.response.answer || assistant
              appendAssistant(answer, data.response)
            }
          } catch (e) {
            if (e instanceof Error && e.message !== 'stream failed') appendAssistant(e.message)
          }
        }
      }
      if (!assistant) throw new Error('empty stream')
    } catch {
      try {
        const res = await sendAIChat(userMsg, mode, false)
        appendAssistant(res?.message || res?.answer || 'No response.', res)
      } catch {
        appendAssistant('AI agent unavailable. Set OPENAI_API_KEY in .env and restart.')
      }
    } finally {
      setStreaming(false)
    }
  }

  const overview = context?.overview || {}
  const fmt = (n: number | undefined) => (n != null ? Number(n).toLocaleString() : '—')

  return (
    <div className="max-w-6xl">
      <PageHeader
        title="AI Financial Agent"
        subtitle="Context-aware decision support powered by LLM reasoning"
        action={
          <button onClick={() => clearAIConversation().then(() => setMessages([]))} className="btn-secondary text-sm flex items-center gap-2">
            <Trash2 className="w-4 h-4" /> Clear chat
          </button>
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        <div className="card p-6">
          <div className="flex items-center gap-2 mb-4">
            <Sparkles className="w-5 h-5 text-brand-500" />
            <h3 className="font-semibold">Health Score</h3>
          </div>
          {health ? (
            <>
              <div className="text-5xl font-bold text-brand-500">{health.health_score}</div>
              <p className="text-sm text-zinc-500 mt-2">out of 100</p>
              <ul className="mt-4 space-y-2">
                {health.insights?.slice(0, 4).map((ins: string, i: number) => (
                  <li key={i} className="text-xs text-zinc-500 flex gap-2"><span className="text-brand-500">•</span>{ins}</li>
                ))}
              </ul>
            </>
          ) : <Skeleton className="h-24" />}
        </div>

        <div className="card p-6 lg:col-span-2">
          <h3 className="font-semibold mb-3">Financial Summary</h3>
          {context ? (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-sm">
              <div><p className="text-xs text-zinc-500">Income</p><p className="font-mono font-semibold">{fmt(overview.income)}</p></div>
              <div><p className="text-xs text-zinc-500">Expense</p><p className="font-mono font-semibold">{fmt(overview.expense)}</p></div>
              <div><p className="text-xs text-zinc-500">Balance</p><p className="font-mono font-semibold">{fmt(overview.balance)}</p></div>
              <div><p className="text-xs text-zinc-500">Saving Rate</p><p className="font-mono font-semibold">{overview.saving_rate_pct ?? 0}%</p></div>
            </div>
          ) : <Skeleton className="h-16" />}
          {insights && <p className="text-sm text-zinc-500 mt-4 leading-relaxed">{insights}</p>}
          {budgetAdvice && (
            <p className="text-sm text-zinc-500 mt-2 border-t border-zinc-200 dark:border-zinc-800 pt-3">{budgetAdvice}</p>
          )}
        </div>
      </div>

      {(lastMeta?.insights?.length || lastMeta?.warnings?.length || lastMeta?.recommendations?.length) ? (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
          {lastMeta?.insights && lastMeta.insights.length > 0 && (
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2 text-brand-500"><Lightbulb className="w-4 h-4" /><h4 className="text-sm font-semibold">Insights</h4></div>
              <ul className="text-xs space-y-1.5 text-zinc-600 dark:text-zinc-300">{lastMeta.insights.map((x, i) => <li key={i}>• {x}</li>)}</ul>
            </div>
          )}
          {lastMeta?.warnings && lastMeta.warnings.length > 0 && (
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2 text-amber-500"><AlertTriangle className="w-4 h-4" /><h4 className="text-sm font-semibold">Warnings</h4></div>
              <ul className="text-xs space-y-1.5 text-amber-600 dark:text-amber-400">{lastMeta.warnings.map((x, i) => <li key={i}>• {x}</li>)}</ul>
            </div>
          )}
          {lastMeta?.recommendations && lastMeta.recommendations.length > 0 && (
            <div className="card p-4">
              <div className="flex items-center gap-2 mb-2 text-emerald-500"><Target className="w-4 h-4" /><h4 className="text-sm font-semibold">Recommendations</h4></div>
              <ul className="text-xs space-y-1.5 text-zinc-600 dark:text-zinc-300">{lastMeta.recommendations.map((x, i) => <li key={i}>• {x}</li>)}</ul>
            </div>
          )}
        </div>
      ) : null}

      <div className="card flex flex-col h-[480px]">
        <div className="p-4 border-b border-zinc-200 dark:border-zinc-800 flex flex-wrap gap-2 items-center">
          <span className="text-xs text-zinc-500 mr-2">Agent mode:</span>
          {MODES.map((m) => (
            <button key={m.id} onClick={() => setMode(m.id)}
              className={`text-xs px-3 py-1.5 rounded-lg transition-colors ${mode === m.id ? 'bg-brand-600 text-white' : 'bg-zinc-100 dark:bg-zinc-800 text-zinc-600 dark:text-zinc-400'}`}>
              {m.label}
            </button>
          ))}
        </div>

        <div className="px-4 py-3 border-b border-zinc-200 dark:border-zinc-800 flex flex-wrap gap-2">
          {QUICK_PROMPTS.map((p) => (
            <button key={p} onClick={() => send(p)} className="text-xs px-3 py-1.5 rounded-full border border-zinc-200 dark:border-zinc-700 hover:bg-zinc-50 dark:hover:bg-zinc-800">{p}</button>
          ))}
        </div>

        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 && <p className="text-sm text-zinc-500 text-center mt-8">Ask your financial agent anything...</p>}
          {messages.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] px-4 py-3 rounded-2xl text-sm whitespace-pre-wrap ${msg.role === 'user' ? 'bg-brand-600 text-white' : 'bg-zinc-100 dark:bg-zinc-800'}`}>
                {msg.content || (streaming && i === messages.length - 1 ? '...' : '')}
              </div>
            </div>
          ))}
          <div ref={bottomRef} />
        </div>

        <div className="p-4 border-t border-zinc-200 dark:border-zinc-800 flex gap-3">
          <input className="flex-1 px-4 py-2.5 rounded-xl border border-zinc-200 dark:border-zinc-700 bg-transparent text-sm"
            placeholder="Am I spending too much?" value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && send()} />
          <button onClick={() => send()} disabled={streaming} className="btn-primary px-4"><Send className="w-4 h-4" /></button>
        </div>
      </div>
    </div>
  )
}
