interface HeatmapProps {
  matrix: number[][]
  xLabels: string[]
  yLabels: string[]
  dates?: string[][]
}

export function SpendingHeatmap({ matrix, xLabels, yLabels, dates }: HeatmapProps) {
  if (!matrix?.length || !matrix.some((row) => row.some((v) => v > 0))) {
    return <p className="text-sm text-zinc-500 py-8 text-center">No spending data for this period.</p>
  }

  const flat = matrix.flat().filter((v) => v > 0)
  const max = Math.max(...flat, 1)

  const color = (value: number) => {
    if (value <= 0) return 'bg-zinc-100 dark:bg-zinc-800/40'
    const intensity = value / max
    if (intensity > 0.7) return 'bg-red-500/90'
    if (intensity > 0.4) return 'bg-amber-500/80'
    if (intensity > 0.15) return 'bg-blue-500/70'
    return 'bg-blue-400/50'
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-xs border-separate border-spacing-1">
        <thead>
          <tr>
            <th className="w-16" />
            {xLabels.map((label) => (
              <th key={label} className="text-zinc-500 font-medium py-1">{label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {matrix.map((row, wi) => (
            <tr key={wi}>
              <td className="text-zinc-500 font-medium pr-2 text-right">{yLabels[wi] || `W${wi + 1}`}</td>
              {row.map((value, di) => (
                <td key={di} className="p-0">
                  <div
                    title={`${dates?.[wi]?.[di] || ''} ${value.toLocaleString()}`}
                    className={`h-9 rounded-md flex items-center justify-center font-mono text-[10px] ${color(value)} ${value > 0 ? 'text-white' : 'text-transparent'}`}
                  >
                    {value > 0 ? (value >= 1000 ? `${(value / 1000).toFixed(0)}k` : value.toFixed(0)) : ''}
                  </div>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
