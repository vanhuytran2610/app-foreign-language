import { SKILL_COLOR, SKILL_LABEL, delta, errorText, pct } from '@polyglot/shared'
import { App, Progress, Select, Skeleton, Table } from 'antd'
import { Link, useParams } from 'react-router-dom'
import { useMeQuery, useSetRoleMutation, useUserQuery } from '../api'
import { Kpi, Title } from './ui'

export default function UserPage() {
  const id = Number(useParams().id)
  const { data, isLoading } = useUserQuery(id)
  const { data: me } = useMeQuery()
  const [setRole] = useSetRoleMutation()
  const { message } = App.useApp()
  if (isLoading || !data) return <Skeleton active />
  const { user: u, weekly: w } = data
  const t = w.totals
  return (
    <div className="space-y-5">
      <Link to="/users" className="text-sm text-slate-500">← Người học</Link>
      <Title sub={`@${u.username}`} extra={me && (
        <Select value={u.role} style={{ width: 140 }} onChange={async (role) => { const r = await setRole({ id, role }); 'error' in r ? message.error(errorText(r.error)) : message.success('Đã đổi vai trò') }}
          options={[{ value: 'user', label: 'Người dùng' }, { value: 'admin', label: 'Quản trị' }]} />
      )}>{u.name}</Title>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Kpi label="Phút học tuần này" value={t.this_week.minutes} sub={`${delta(t.this_week.minutes, t.last_week.minutes).text} · trước ${t.last_week.minutes}`} />
        <Kpi label="Lượt làm bài" value={t.this_week.attempts} sub={`trước ${t.last_week.attempts}`} />
        <Kpi label="Tỉ lệ đúng" value={pct(t.this_week.accuracy)} sub={`trước ${pct(t.last_week.accuracy)}`} />
        <Kpi label="Chuỗi ngày" value={w.streak} sub={`Mục tiêu ${u.daily_goal_min} phút/ngày`} />
      </div>
      <div className="card p-4">
        <h2 className="mb-2 font-semibold">Theo kỹ năng</h2>
        <Table rowKey="skill" size="small" pagination={false} dataSource={w.skills} scroll={{ x: 560 }} columns={[
          { title: 'Kỹ năng', dataIndex: 'skill', render: (s: keyof typeof SKILL_LABEL) => <b style={{ color: SKILL_COLOR[s] }}>{SKILL_LABEL[s]}</b> },
          { title: 'Tuần này', render: (_, s) => `${s.this_week.attempts} lượt · ${pct(s.this_week.accuracy)}` },
          { title: 'Tuần trước', render: (_, s) => `${s.last_week.attempts} lượt · ${pct(s.last_week.accuracy)}` },
          { title: 'Thay đổi', render: (_, s) => delta(s.this_week.attempts, s.last_week.attempts).text },
        ]} />
      </div>
      <div className="grid gap-5 md:grid-cols-2">
        <div className="card p-4">
          <h2 className="mb-2 font-semibold">Khóa học</h2>
          {data.courses.map((c) => <div key={c.course_id} className="py-1"><div className="flex justify-between text-sm"><span>{c.title}</span><span>{c.completed}/{c.total}</span></div><Progress size="small" showInfo={false} percent={c.total ? (c.completed / c.total) * 100 : 0} /></div>)}
          {!data.courses.length && <p className="text-sm text-slate-500">Chưa học khóa nào.</p>}
        </div>
        <div className="card p-4">
          <h2 className="mb-2 font-semibold">Điểm yếu (14 ngày)</h2>
          {data.weak_points.map((p, k) => <div key={k} className="flex justify-between py-1 text-sm"><span>{p.kind === 'pronunciation' ? `Phát âm: ${p.text}` : p.label}</span><span className="text-rose-500">{p.kind === 'pronunciation' ? p.score : pct(p.accuracy)}</span></div>)}
          {!data.weak_points.length && <p className="text-sm text-slate-500">Không có.</p>}
        </div>
      </div>
    </div>
  )
}
