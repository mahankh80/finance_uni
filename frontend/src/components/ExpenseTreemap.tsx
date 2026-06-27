import { Treemap, ResponsiveContainer, Tooltip } from 'recharts'
import { CATEGORY_COLORS } from './ChartTooltip'

type CategorySlice = {
  category_name: string
  amount: number
  percent?: number
  color?: string
}

type TreemapNode = {
  name: string
  size: number
  percent: number
  fill: string
}

const OTHER_COLOR = '#64748b'
const MIN_PERCENT = 5
const MAX_SLICES = 7

export function buildTreemapData(categories: CategorySlice[]): TreemapNode[] {
  if (!categories.length) return []

  const sorted = [...categories].sort((a, b) => b.amount - a.amount)
  const total = sorted.reduce((sum, c) => sum + c.amount, 0)
  if (total <= 0) return []

  const main: TreemapNode[] = []
  let otherAmount = 0
  let otherPercent = 0

  sorted.forEach((cat, index) => {
    const percent = cat.percent ?? (cat.amount / total) * 100
    const keep = index < MAX_SLICES && (percent >= MIN_PERCENT || index < 3)
    if (keep) {
      main.push({
        name: cat.category_name,
        size: cat.amount,
        percent: Math.round(percent * 10) / 10,
        fill: cat.color || CATEGORY_COLORS[index % CATEGORY_COLORS.length],
      })
    } else {
      otherAmount += cat.amount
      otherPercent += percent
    }
  })

  if (otherAmount > 0) {
    main.push({
      name: 'Other',
      size: otherAmount,
      percent: Math.round(otherPercent * 10) / 10,
      fill: OTHER_COLOR,
    })
  }

  return main
}

function TreemapTooltip({ active, payload }: { active?: boolean; payload?: Array<{ payload: TreemapNode }> }) {
  if (!active || !payload?.length) return null
  const node = payload[0].payload
  return (
    <div
      className="rounded-xl border border-indigo-500/30 px-3 py-2 shadow-xl text-xs"
      style={{ background: '#0f172a', color: '#f8fafc' }}
    >
      <p className="font-semibold">{node.name}</p>
      <p className="font-mono mt-1">{node.size.toLocaleString()} ({node.percent}%)</p>
    </div>
  )
}

type ExpenseTreemapProps = {
  categories: CategorySlice[]
  height?: number
}

export function ExpenseTreemap({ categories, height = 280 }: ExpenseTreemapProps) {
  const data = buildTreemapData(categories)

  if (!data.length) {
    return <p className="text-sm text-zinc-500 py-12 text-center">No expense data</p>
  }

  return (
    <ResponsiveContainer width="100%" height={height}>
      <Treemap
        data={data}
        dataKey="size"
        nameKey="name"
        stroke="#0f172a"
        fill="#8884d8"
        content={<TreemapCell />}
      >
        <Tooltip content={<TreemapTooltip />} />
      </Treemap>
    </ResponsiveContainer>
  )
}

function TreemapCell(props: any) {
  const { x, y, width, height, name, fill, percent } = props
  if (width < 4 || height < 4) return null
  const showLabel = width > 50 && height > 28
  return (
    <g>
      <rect x={x} y={y} width={width} height={height} fill={fill} stroke="#0f172a" strokeWidth={2} rx={4} />
      {showLabel && (
        <>
          <text x={x + 6} y={y + 16} fill="#fff" fontSize={11} fontWeight={600}>
            {name}
          </text>
          <text x={x + 6} y={y + 30} fill="#e2e8f0" fontSize={10}>
            {percent}%
          </text>
        </>
      )}
    </g>
  )
}
