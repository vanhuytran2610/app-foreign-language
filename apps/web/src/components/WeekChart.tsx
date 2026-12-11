import type { Weekly } from '@polyglot/shared'

const DOW = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN']

/** Biểu đồ cột phút học mỗi ngày, cột mờ phía sau là cùng ngày tuần trước. */
export function WeekChart({ days, goal }: { days: Weekly['days']; goal: number }) {
  const max = Math.max(goal, ...days.map((d) => Math.max(d.minutes, d.last_week_minutes)), 1)
  return (
    <div>
      <div className="relative flex h-36 items-end gap-2">
        <div className="pointer-events-none absolute inset-x-0 border-t border-dashed border-emerald-400" style={{ bottom: `${(goal / max) * 100}%` }}>
          <span className="absolute -top-4 right-0 text-[10px] text-emerald-600">mục tiêu {goal}′</span>
        </div>
        {days.map((d, i) => (
          <div key={d.day} className="relative flex h-full flex-1 items-end justify-center" title={`${d.minutes} phút (tuần trước ${d.last_week_minutes})`}>
            <div className="absolute bottom-0 w-full rounded-t-md bg-surface" style={{ height: `${(d.last_week_minutes / max) * 100}%` }} />
            <div className={`relative w-3/5 rounded-t-md ${d.future ? 'border border-dashed border-slate-300 bg-transparent' : 'bg-brand'}`}
              style={{ height: d.future ? '4px' : `${Math.max((d.minutes / max) * 100, d.minutes ? 3 : 0)}%` }} />
            <span className="absolute -bottom-5 text-[11px] text-slate-500">{DOW[i]}</span>
          </div>
        ))}
      </div>
      <div className="mt-7 flex gap-4 text-xs text-slate-500">
        <span className="flex items-center gap-1"><i className="h-2.5 w-2.5 rounded-sm bg-nav" />Tuần này</span>
        <span className="flex items-center gap-1"><i className="h-2.5 w-2.5 rounded-sm bg-surface" />Tuần trước</span>
      </div>
    </div>
  )
}
