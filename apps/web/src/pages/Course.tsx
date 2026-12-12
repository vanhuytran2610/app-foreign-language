import { CheckmarkCircle02Icon, Clock01Icon, SquareLock01Icon } from '@hugeicons/core-free-icons'
import { Icon } from '@polyglot/shared'
import { Empty, Result } from 'antd'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useCourseQuery } from '../api'
import { PageSkeleton } from '../components/Skeletons'
import { usePrefetchRoute } from '../prefetch'
import { BackHeader, LangBadge, LangThumb, ProgressBar } from '../components/ui'

export default function CoursePage() {
  const { slug = '' } = useParams()
  const { data: c, isLoading, isError } = useCourseQuery(slug)
  const nav = useNavigate()
  const prefetch = usePrefetchRoute()
  if (isLoading) return <PageSkeleton />
  if (isError || !c) return <Result status="404" title="Không tìm thấy khóa học" extra={<Link to="/courses">Về danh sách</Link>} />
  const total = c.levels.reduce((n, lv) => n + lv.lessons.length, 0)
  const done = c.levels.reduce((n, lv) => n + lv.lessons.filter((x) => x.status === 'completed').length, 0)
  const pct = total ? Math.round((done / total) * 100) : 0
  return (
    <div>
      <BackHeader title="Chi tiết khóa học" to="/courses" />
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[360px_minmax(0,1fr)] lg:items-start">
        <div className="tile flex flex-col gap-4 p-5 lg:sticky lg:top-24">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <h2 className="text-2xl font-light leading-snug">{c.title}</h2>
              <div className="mt-2"><LangBadge lang={c.language} /></div>
            </div>
            <LangThumb lang={c.language} className="h-16 w-16 text-xl" />
          </div>
          <p className="text-sm leading-relaxed text-ink/80">{c.description}</p>
          {total > 0 && (
            <div>
              <div className="mb-1 flex justify-between text-xs"><span>{done}<span className="text-muted">/{total} bài</span></span><span className="font-medium">{pct}%</span></div>
              <ProgressBar pct={pct} />
            </div>
          )}
          {c.next_lesson_id && (
            <button type="button" onClick={() => nav(`/lesson/${c.next_lesson_id}`)} className="h-14 rounded-full bg-brand-soft text-base font-semibold transition hover:bg-[#c0d6fb]">
              {done ? 'Học tiếp' : 'Bắt đầu học'}
            </button>
          )}
        </div>
        <div className="space-y-7">
          {c.levels.map((lv) => {
            const d = lv.lessons.filter((x) => x.status === 'completed').length
            return (
              <section key={lv.id}>
                <div className="mb-3 flex items-baseline justify-between gap-2">
                  <h3 className="text-lg font-normal">Cấp {lv.position} · {lv.name}</h3>
                  {!!lv.lessons.length && <span className="text-sm text-muted">{d}/{lv.lessons.length} bài</span>}
                </div>
                <p className="mb-3 text-sm text-ink/60">{lv.goal}</p>
                {lv.lessons.length ? (
                  <div className="space-y-3">
                    {lv.lessons.map((x, k) => {
                      const ok = x.status === 'completed'
                      return (
                        <Link key={x.id} to={`/lesson/${x.id}`} onMouseEnter={() => prefetch(`/lesson/${x.id}`)} onTouchStart={() => prefetch(`/lesson/${x.id}`)} className="card flex items-center gap-3 p-3.5 transition hover:bg-brand-soft/40">
                          <span className={`grid h-11 w-11 shrink-0 place-items-center rounded-full border-2 text-base ${ok ? 'border-mint text-mint' : 'border-brand-soft'}`}>
                            {ok ? <Icon icon={CheckmarkCircle02Icon} size={22} /> : k + 1}
                          </span>
                          <div className="min-w-0 flex-1">
                            <div className="truncate text-base">{x.title}</div>
                            <div className="flex items-center gap-1 text-[11px] text-ink/60"><Icon icon={Clock01Icon} size={12} />{x.est_minutes} phút{x.best_score != null && <span className="ml-2 font-medium text-emerald-600">{Math.round(x.best_score * 100)}%</span>}</div>
                          </div>
                          <span className="rounded-full border border-brand-soft px-4 py-1.5 text-xs">{ok ? 'Học lại' : 'Học'}</span>
                        </Link>
                      )
                    })}
                  </div>
                ) : (
                  <div className="card flex items-center gap-3 p-4 text-sm text-muted"><Icon icon={SquareLock01Icon} size={22} />Bài học cấp này đang được biên soạn</div>
                )}
              </section>
            )
          })}
          {!c.levels.length && <Empty description="Chưa có cấp nào" />}
        </div>
      </div>
    </div>
  )
}
