import { SKILL_COLOR, SKILL_LABEL, delta, pct } from '@polyglot/shared'
import { Skeleton, Table } from 'antd'
import { Link } from 'react-router-dom'
import { useOverviewQuery } from '../api'
import { Kpi, Title } from './ui'

export default function DashboardPage() {
  const { data, isLoading } = useOverviewQuery()
  if (isLoading || !data) return <Skeleton active />
  const a = data.platform.active_learners
  const d = delta(a.this_week, a.last_week)
  return (
    <div className="space-y-6">
      <Title sub={`Tuần từ ${new Date(data.platform.week_start).toLocaleDateString('vi-VN')}, so với cùng kỳ tuần trước`}>Tổng quan</Title>
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <Kpi label="Người học" value={data.learners} />
        <Kpi label="Hoạt động tuần này" value={a.this_week} sub={`${d.text} · tuần trước ${a.last_week}`} />
        <Kpi label="Bài đã xuất bản" value={data.lessons_published} sub={<Link to="/courses">{data.lessons_in_review} bài chờ duyệt</Link>} />
        <Kpi label="Cờ kiểm duyệt mở" value={<Link to="/qa">{data.open_flags}</Link>} />
        <Kpi label="Góp ý mới" value={<Link to="/feedback">{data.new_feedback}</Link>} />
      </div>
      <div className="card p-4">
        <h2 className="mb-3 font-semibold">Hoạt động theo kỹ năng (toàn hệ thống)</h2>
        <Table rowKey="skill" pagination={false} size="middle" scroll={{ x: 640 }} dataSource={data.platform.skills} columns={[
          { title: 'Kỹ năng', dataIndex: 'skill', render: (s: keyof typeof SKILL_LABEL) => <b style={{ color: SKILL_COLOR[s] }}>{SKILL_LABEL[s]}</b> },
          { title: 'Lượt làm', render: (_, r) => <>{r.this_week.attempts} <span className="text-xs text-slate-400">({delta(r.this_week.attempts, r.last_week.attempts).text})</span></> },
          { title: 'Người học', render: (_, r) => `${r.this_week.learners} (trước ${r.last_week.learners})` },
          { title: 'Tỉ lệ đúng', render: (_, r) => `${pct(r.this_week.accuracy)} (trước ${pct(r.last_week.accuracy)})` },
          { title: 'Thời gian', render: (_, r) => `${Math.round(r.this_week.seconds / 60)} phút` },
        ]} />
      </div>
    </div>
  )
}
