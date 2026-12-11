import type { ReactNode } from 'react'

export function Title({ children, extra, sub }: { children: ReactNode; extra?: ReactNode; sub?: ReactNode }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div><h1 className="text-xl font-bold">{children}</h1>{sub && <p className="text-sm text-slate-500">{sub}</p>}</div>
      {extra}
    </div>
  )
}

export function Kpi({ label, value, sub }: { label: string; value: ReactNode; sub?: ReactNode }) {
  return <div className="card p-4"><div className="text-xs text-slate-500">{label}</div><div className="mt-1 text-2xl font-bold">{value}</div>{sub && <div className="text-xs text-slate-500">{sub}</div>}</div>
}

export const STATUS_COLOR: Record<string, string> = { draft: 'default', review: 'gold', published: 'green', candidate: 'blue', approved: 'green', rejected: 'red', hidden: 'default' }
export const STATUS_LABEL: Record<string, string> = { draft: 'Nháp', review: 'Chờ duyệt', published: 'Đã xuất bản', candidate: 'Chờ duyệt', approved: 'Đã duyệt', rejected: 'Từ chối', hidden: 'Ẩn' }
export const SEV_COLOR: Record<string, string> = { error: 'red', warn: 'orange', info: 'blue' }
export const SOURCE_LABEL: Record<string, string> = { validator: 'Validator', ai_review: 'AI review', user_report: 'Học viên báo', stats: 'Thống kê', link_check: 'Kiểm tra link' }
