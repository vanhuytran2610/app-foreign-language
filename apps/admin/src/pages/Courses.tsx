import { Skeleton, Table, Tag } from 'antd'
import { Link } from 'react-router-dom'
import { useCoursesQuery } from '../api'
import { Title } from './ui'

export default function CoursesPage() {
  const { data, isLoading } = useCoursesQuery()
  if (isLoading) return <Skeleton active />
  return (
    <div>
      <Title sub="15 khóa = 3 ngôn ngữ × 5 lĩnh vực, mỗi khóa 5 cấp">Khóa học</Title>
      <div className="card">
        <Table rowKey="id" dataSource={data} pagination={false} scroll={{ x: 720 }} columns={[
          { title: 'Khóa học', render: (_, c) => <Link to={`/courses/${c.id}`} className="font-medium">{c.title}</Link> },
          { title: 'Ngôn ngữ', render: (_, c) => <Tag color={c.language.color}>{c.language.name}</Tag>, filters: [...new Set(data?.map((c) => c.language.name))].map((n) => ({ text: n, value: n })), onFilter: (v, c) => c.language.name === v },
          { title: 'Lĩnh vực', render: (_, c) => c.domain.name },
          { title: 'Bài học', render: (_, c) => <span>{c.lessons.published ?? 0} xuất bản · {c.lessons.review ?? 0} chờ duyệt · {c.lessons.draft ?? 0} nháp</span> },
          { title: 'Người học', dataIndex: 'learners' },
          { title: 'Cờ mở', dataIndex: 'open_flags', render: (n: number) => n ? <Tag color="orange">{n}</Tag> : '—', sorter: (a, b) => a.open_flags - b.open_flags },
          { title: 'Trạng thái', dataIndex: 'status', render: (s: string) => <Tag color={s === 'published' ? 'green' : 'default'}>{s === 'published' ? 'Hiển thị' : 'Ẩn'}</Tag> },
        ]} />
      </div>
    </div>
  )
}
