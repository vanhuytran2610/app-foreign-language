import { fmtDate } from '@polyglot/shared'
import { Avatar, Input, Table, Tag } from 'antd'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useUsersQuery } from '../api'
import { Title } from './ui'

export default function UsersPage() {
  const [q, setQ] = useState('')
  const [page, setPage] = useState(1)
  const { data, isFetching } = useUsersQuery({ q, page })
  return (
    <div>
      <Title extra={<Input.Search allowClear placeholder="Tìm tên hoặc username" onSearch={(v) => { setQ(v); setPage(1) }} className="max-w-xs" />}>Người học</Title>
      <div className="card">
        <Table rowKey="id" loading={isFetching} dataSource={data?.items} scroll={{ x: 700 }}
          pagination={{ current: page, total: data?.total, pageSize: 20, onChange: setPage, showSizeChanger: false }} columns={[
            { title: 'Tên', render: (_, u) => <Link to={`/users/${u.id}`} className="flex items-center gap-2"><Avatar size={28} src={u.avatar_url ?? undefined}>{u.name.charAt(0).toUpperCase()}</Avatar>{u.name}</Link> },
            { title: 'Username', dataIndex: 'username', render: (v: string) => `@${v}` },
            { title: 'Vai trò', dataIndex: 'role', render: (r: string) => <Tag color={r === 'admin' ? 'red' : 'default'}>{r === 'admin' ? 'Quản trị' : 'Người dùng'}</Tag> },
            { title: 'Tuần này', render: (_, u) => `${u.week_minutes} phút · ${u.week_xp} XP` },
            { title: 'Hoạt động gần nhất', render: (_, u) => fmtDate(u.last_active_at, true) },
            { title: 'Tham gia', render: (_, u) => fmtDate(u.created_at) },
          ]} />
      </div>
    </div>
  )
}
