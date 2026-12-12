import type { CourseSummary, Language } from '@polyglot/shared'
import { Icon } from '@polyglot/shared'
import { ArrowLeft01Icon } from '@hugeicons/core-free-icons'
import type { ReactNode } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { usePrefetchRoute } from '../prefetch'

/** Màu nền nhạt cho ô ngôn ngữ, lấy từ màu của ngôn ngữ đó. */
const tint = (color: string, a = '1f') => `${color}${a}`

export function LangBadge({ lang }: { lang: Language }) {
  return (
    <span className="inline-flex items-center rounded-full px-3 py-1 text-xs font-medium" style={{ background: tint(lang.color), color: lang.color }}>
      {lang.native_name}
    </span>
  )
}

/** Ô vuông "ảnh" của khóa học: chữ viết tắt ngôn ngữ trên nền pastel (không có ảnh thật). */
export function LangThumb({ lang, className = 'h-20 w-20' }: { lang: Language; className?: string }) {
  return (
    <div className={`grid shrink-0 place-items-center rounded-2xl text-2xl font-medium ${className}`} style={{ background: tint(lang.color, '26'), color: lang.color }}>
      <span className="target">{lang.native_name.slice(0, 2)}</span>
    </div>
  )
}

export function ProgressBar({ pct, className = '' }: { pct: number; className?: string }) {
  return (
    <div className={`h-2.5 overflow-hidden rounded-full bg-white ${className}`}>
      <div className="h-full rounded-full bg-mint transition-all" style={{ width: `${Math.max(0, Math.min(100, pct))}%` }} />
    </div>
  )
}

export function CourseCard({ c }: { c: CourseSummary }) {
  const prefetch = usePrefetchRoute()
  const pct = c.lessons_total ? Math.round((c.lessons_completed / c.lessons_total) * 100) : 0
  return (
    <Link to={`/courses/${c.slug}`} onMouseEnter={() => prefetch(`/courses/${c.slug}`)} onTouchStart={() => prefetch(`/courses/${c.slug}`)} className="tile flex flex-col gap-3 p-3.5 transition hover:-translate-y-0.5 hover:shadow-md">
      <div className="flex items-center gap-3">
        <LangThumb lang={c.language} />
        <div className="min-w-0 flex-1">
          <div className="line-clamp-2 text-lg font-bold leading-snug text-gray-700">{c.title}</div>
          <div className="mt-1 text-[11px] text-ink/70">{c.language.name}</div>
        </div>
      </div>
      <div className="flex flex-wrap gap-2">
        <span className="chip">{c.domain.name}</span>
        <span className="chip text-ink/70">{c.lessons_total ? `+${c.lessons_total} bài` : 'Đang biên soạn'}</span>
      </div>
      {c.lessons_total > 0 && (
        <div>
          <div className="mb-1 flex justify-between text-xs"><span>{c.lessons_completed}<span className="text-muted">/{c.lessons_total}</span></span><span className="font-medium">{pct}%</span></div>
          <ProgressBar pct={pct} />
        </div>
      )}
    </Link>
  )
}

const STAT_BG = { pink: 'bg-pink', peach: 'bg-peach', blue: 'bg-brand-soft', mint: 'bg-[#d9f5d4]', plain: 'bg-white' } as const

export function Stat({ label, value, sub, tone, color = 'plain' }: { label: string; value: ReactNode; sub?: ReactNode; tone?: 'up' | 'down' | null; color?: keyof typeof STAT_BG }) {
  return (
    <div className={`rounded-[20px] p-4 ${STAT_BG[color]}`}>
      <div className="text-xs text-ink/70">{label}</div>
      <div className="mt-1 text-3xl font-light">{value}</div>
      {sub && <div className={`mt-0.5 text-[11px] ${tone === 'up' ? 'text-emerald-700' : tone === 'down' ? 'text-rose-600' : 'text-ink/60'}`}>{sub}</div>}
    </div>
  )
}

/** Tiêu đề trang cỡ lớn, chữ mỏng; `actions` là các nút tròn bên phải. */
export function PageTitle({ title, sub, actions }: { title: string; sub?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="mb-5 flex items-start justify-between gap-3">
      <div className="min-w-0">
        <h1 className="text-3xl font-normal leading-tight md:text-4xl">{title}</h1>
        {sub && <p className="mt-1 text-sm text-ink/60">{sub}</p>}
      </div>
      {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
    </div>
  )
}

/** Thanh tiêu đề trang chi tiết: nút quay lại, tiêu đề giữa, phần phụ bên phải. */
export function BackHeader({ title, to, right }: { title: string; to?: string; right?: ReactNode }) {
  const nav = useNavigate()
  return (
    <div className="mb-5 grid grid-cols-[2.75rem_1fr_auto] items-center gap-2">
      <button type="button" aria-label="Quay lại" onClick={() => (to ? nav(to) : nav(-1))} className="round-btn"><Icon icon={ArrowLeft01Icon} size={20} /></button>
      <h1 className="truncate text-center text-xl font-normal md:text-2xl">{title}</h1>
      <div className="min-w-[2.75rem] text-right">{right}</div>
    </div>
  )
}

/** Dãy lọc dạng chữ, mục đang chọn có nền pastel (như "Popular / Speaking / Grammar"). */
export function Chips<T extends string>({ value, onChange, options }: { value: T; onChange: (v: T) => void; options: { value: T; label: string }[] }) {
  return (
    <div className="-mx-3 flex gap-0 overflow-x-auto px-3 pb-1 md:mx-0 md:px-0 [scrollbar-width:none]">
      {options.map((o) => (
        <button key={o.value} type="button" onClick={() => onChange(o.value)}
          className={`shrink-0 rounded-full px-3 py-2 text-xs font-medium transition ${value === o.value ? 'bg-brand-soft text-ink' : 'text-muted hover:text-ink'}`}>
          {o.label}
        </button>
      ))}
    </div>
  )
}
