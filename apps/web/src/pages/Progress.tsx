import { SKILL_COLOR, SKILL_LABEL, delta, pct } from '@polyglot/shared'
import { Empty, Progress as Bar } from 'antd'
import { Link } from 'react-router-dom'
import { useProgressQuery } from '../api'
import { PageSkeleton } from '../components/Skeletons'
import { PageTitle, Stat } from '../components/ui'
import { WeekChart } from '../components/WeekChart'

export default function ProgressPage() {
  const { data, isLoading } = useProgressQuery()
  if (isLoading || !data) return <PageSkeleton />
  const { weekly: w } = data
  const t = w.totals
  const tone = (d: ReturnType<typeof delta>) => (d.up === null ? null : d.up ? 'up' : 'down')
  const dm = delta(t.this_week.minutes, t.last_week.minutes)
  const da = delta(t.this_week.attempts, t.last_week.attempts)
  const dx = delta(t.this_week.xp, t.last_week.xp)
  return (
    <div className="space-y-6">
      <PageTitle title="Tiến độ" sub={`Tuần này (từ ${new Date(w.week_start).toLocaleDateString('vi-VN')}) so với cùng kỳ tuần trước`} />
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat color="pink" label="Phút học" value={t.this_week.minutes} sub={`${dm.text} · tuần trước ${t.last_week.minutes}`} tone={tone(dm)} />
        <Stat color="peach" label="Lượt làm bài" value={t.this_week.attempts} sub={`${da.text} · tuần trước ${t.last_week.attempts}`} tone={tone(da)} />
        <Stat color="blue" label="Điểm kinh nghiệm" value={t.this_week.xp} sub={`${dx.text} · tuần trước ${t.last_week.xp}`} tone={tone(dx)} />
        <Stat color="mint" label="Chuỗi ngày học" value={`${w.streak} 🔥`} sub={`Tỉ lệ đúng ${pct(t.this_week.accuracy)}`} />
      </div>
      <section className="card p-5">
        <h2 className="mb-4 text-lg font-normal">Thời gian học mỗi ngày</h2>
        <WeekChart days={w.days} goal={data.daily_goal_min} />
      </section>
      <section>
        <h2 className="mb-3 text-lg font-normal">Theo kỹ năng</h2>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {w.skills.map((s) => {
            const d = delta(s.this_week.attempts, s.last_week.attempts)
            return (
              <div key={s.skill} className="tile p-4">
                <div className="flex items-center justify-between">
                  <span className="font-semibold" style={{ color: SKILL_COLOR[s.skill] }}>{SKILL_LABEL[s.skill]}</span>
                  <span className={`text-xs ${d.up ? 'text-emerald-600' : d.up === false ? 'text-rose-500' : 'text-slate-400'}`}>{d.text}</span>
                </div>
                <div className="mt-2 text-3xl font-light">{s.this_week.attempts}<span className="ml-1 text-sm font-normal text-slate-500">lượt</span></div>
                <div className="text-xs text-slate-500">Tuần trước: {s.last_week.attempts} lượt</div>
                <div className="mt-2 flex justify-between text-xs"><span>Tỉ lệ đúng</span><span>{pct(s.this_week.accuracy)} <span className="text-slate-400">(trước {pct(s.last_week.accuracy)})</span></span></div>
                <Bar percent={Math.round((s.this_week.accuracy ?? 0) * 100)} showInfo={false} size="small" strokeColor={SKILL_COLOR[s.skill]} trailColor="#ffffff" />
                {s.skill === 'vocab' && <div className="text-xs text-slate-500">Từ mới: {s.this_week.new_items}</div>}
              </div>
            )
          })}
        </div>
      </section>
      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        <section className="card p-5">
          <h2 className="mb-3 text-lg font-normal">Điểm cần luyện thêm</h2>
          {data.weak_points.length ? (
            <ul className="space-y-2">
              {data.weak_points.map((p, k) => (
                <li key={k} className="flex items-center justify-between rounded-2xl bg-surface px-4 py-2.5 text-sm">
                  <span>{p.kind === 'pronunciation' ? <>Phát âm <span className="target font-semibold">{p.text}</span></> : p.label}</span>
                  <span className="text-rose-500">{p.kind === 'pronunciation' ? `${p.score} điểm` : pct(p.accuracy)}</span>
                </li>
              ))}
            </ul>
          ) : <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Chưa có điểm yếu nào trong 14 ngày qua" />}
        </section>
        <section className="card p-5">
          <h2 className="mb-3 text-lg font-normal">Khóa học đang theo</h2>
          {data.courses.length ? data.courses.map((c) => (
            <Link key={c.course_id} to={`/courses/${c.slug}`} className="block py-2">
              <div className="flex justify-between text-sm"><span className="font-medium">{c.title}</span><span className="text-slate-500">{c.completed}/{c.total}</span></div>
              <Bar percent={c.total ? Math.round((c.completed / c.total) * 100) : 0} size="small" strokeColor={c.language.color} />
            </Link>
          )) : <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={<Link to="/courses">Chọn khóa học đầu tiên</Link>} />}
        </section>
      </div>
    </div>
  )
}
