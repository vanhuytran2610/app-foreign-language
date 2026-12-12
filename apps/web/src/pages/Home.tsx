import { ArrowRight01Icon, Fire02Icon } from '@hugeicons/core-free-icons'
import { Icon, delta } from '@polyglot/shared'
import { Link, useNavigate } from 'react-router-dom'
import { useCoursesQuery, useMeQuery, useProgressQuery } from '../api'
import { CardGridSkeleton } from '../components/Skeletons'
import UserAvatar from '../components/UserAvatar'
import { CourseCard, LangThumb, ProgressBar, Stat } from '../components/ui'

export default function HomePage() {
  const { data: me } = useMeQuery()
  const { data: courses, isLoading } = useCoursesQuery()
  const { data: prog } = useProgressQuery()
  const nav = useNavigate()
  const recent = courses?.filter((c) => c.enrolled).sort((a, b) => (b.last_seen_at ?? '').localeCompare(a.last_seen_at ?? ''))
  const cont = recent?.[0]
  const t = prog?.weekly.totals
  const today = prog?.weekly.days.find((d) => d.day === prog.weekly.today)
  const goal = me?.daily_goal_min || 15
  const todayPct = Math.min(100, ((today?.minutes ?? 0) / goal) * 100)
  const contPct = cont?.lessons_total ? Math.round((cont.lessons_completed / cont.lessons_total) * 100) : 0
  const list = recent?.length ? recent : courses?.filter((c) => c.lessons_total).slice(0, 6)
  return (
    <div className="space-y-7">
      <div className="flex items-center justify-between gap-3">
        <div className="flex min-w-0 items-center gap-3">
          <Link to="/profile" className="md:hidden"><UserAvatar name={me?.name ?? ''} src={me?.avatar_url} size={44} /></Link>
          <div className="min-w-0">
            <div className="text-xs">Xin chào,</div>
            <div className="truncate text-lg md:text-xl">{me?.name} 👋</div>
          </div>
        </div>
        <div className="flex items-center gap-2 rounded-full bg-white px-4 py-2.5 text-sm" title="Chuỗi ngày học liên tiếp">
          <Icon icon={Fire02Icon} size={20} className="text-orange-500" />{prog?.weekly.streak ?? 0} ngày
        </div>
      </div>

      <section className="grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <div className="tile flex flex-col justify-between gap-5 p-5 md:p-6">
          {cont ? (
            <>
              <div className="flex items-center gap-4">
                <LangThumb lang={cont.language} className="h-24 w-24 text-3xl" />
                <div className="min-w-0">
                  <div className="chip mb-2">Học tiếp</div>
                  <div className="line-clamp-2 text-xl font-bold leading-snug">{cont.title}</div>
                  <div className="mt-2 text-xs text-ink/70">{cont.lessons_completed}/{cont.lessons_total} bài · {contPct}%</div>
                </div>
              </div>
              <ProgressBar pct={contPct} />
              <button type="button" onClick={() => nav(cont.current_lesson_id ? `/lesson/${cont.current_lesson_id}` : `/courses/${cont.slug}`)}
                className="flex h-14 items-center justify-center gap-2 rounded-full bg-brand-soft text-base font-semibold transition hover:bg-[#c0d6fb]">
                Tiếp tục học <Icon icon={ArrowRight01Icon} size={18} />
              </button>
            </>
          ) : (
            <>
              <div className="text-3xl font-light leading-snug">Bắt đầu hành trình<br />học ngoại ngữ cho công việc</div>
              <p className="text-sm text-ink/70">Chọn một khóa học bên dưới, mỗi ngày chỉ cần {goal} phút.</p>
              <Link to="/courses" className="flex h-14 items-center justify-center rounded-full bg-brand-soft text-base font-semibold">Xem khóa học</Link>
            </>
          )}
        </div>
        <div className="card flex flex-col justify-center gap-3 p-5 md:p-6">
          <div className="flex items-baseline justify-between">
            <span className="text-sm">Mục tiêu hôm nay</span>
            <span className="text-3xl font-light">{Math.round(today?.minutes ?? 0)}<span className="text-base text-muted">/{goal} phút</span></span>
          </div>
          <ProgressBar pct={todayPct} className="!bg-surface" />
          <p className="text-xs text-ink/60">{todayPct >= 100 ? 'Tuyệt vời, bạn đã đạt mục tiêu hôm nay!' : 'Hoàn thành một bài học để giữ chuỗi ngày học.'}</p>
        </div>
      </section>

      {t && (
        <section className="grid grid-cols-2 gap-3 md:grid-cols-4">
          {(() => { const d = delta(t.this_week.minutes, t.last_week.minutes); return <Stat color="pink" label="Phút học tuần này" value={t.this_week.minutes} sub={`${d.text} so với tuần trước`} tone={d.up === null ? null : d.up ? 'up' : 'down'} /> })()}
          <Stat color="peach" label="Lượt làm bài" value={t.this_week.attempts} sub={`tuần trước ${t.last_week.attempts}`} />
          <Stat color="blue" label="Từ mới" value={t.this_week.new_items} sub={`tuần trước ${t.last_week.new_items}`} />
          <Stat color="mint" label="Tỉ lệ đúng" value={t.this_week.accuracy == null ? '—' : `${Math.round(t.this_week.accuracy * 100)}%`} sub={<Link to="/progress" className="underline">Xem chi tiết</Link>} />
        </section>
      )}

      <section>
        <div className="mb-4 flex items-end justify-between">
          <h2 className="text-2xl font-normal md:text-3xl">{recent?.length ? 'Khóa học của bạn' : 'Gợi ý cho bạn'}</h2>
          <Link to="/courses" className="text-sm text-brand">Tất cả khóa</Link>
        </div>
        {isLoading ? <CardGridSkeleton n={3} /> : (
          <div className="flex snap-x gap-4 overflow-x-auto px-5 pb-2 md:mx-0 md:grid md:grid-cols-2 md:overflow-visible md:px-0 lg:grid-cols-3 [scrollbar-width:none]">
            {list?.map((c) => <div key={c.id} className="w-[78%] shrink-0 snap-start sm:w-[55%] md:w-auto"><CourseCard c={c} /></div>)}
          </div>
        )}
      </section>
    </div>
  )
}
