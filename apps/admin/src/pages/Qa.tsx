import { fmtDate } from '@polyglot/shared'
import { Button, Segmented, Space, Table, Tag } from 'antd'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useFlagsQuery, useUpdateFlagMutation } from '../api'
import { SEV_COLOR, SOURCE_LABEL, Title } from './ui'

export default function QaPage() {
  const [source, setSource] = useState('')
  const [status, setStatus] = useState('open')
  const { data, isFetching } = useFlagsQuery({ status, source: source || undefined })
  const [upd] = useUpdateFlagMutation()
  return (
    <div>
      <Title sub="Cờ từ validator, AI review, học viên báo lỗi, thống kê bất thường và kiểm tra link.">Hàng chờ kiểm duyệt</Title>
      <Space wrap className="mb-3">
        <Segmented value={status} onChange={(v) => setStatus(String(v))} options={[{ label: 'Đang mở', value: 'open' }, { label: 'Đã sửa', value: 'fixed' }, { label: 'Bỏ qua', value: 'dismissed' }]} />
        <Segmented value={source} onChange={(v) => setSource(String(v))} options={[{ label: 'Tất cả', value: '' }, ...Object.entries(SOURCE_LABEL).map(([value, label]) => ({ label, value }))]} />
      </Space>
      <div className="card">
        <Table rowKey="id" loading={isFetching} dataSource={data} scroll={{ x: 800 }} columns={[
          { title: 'Mức', dataIndex: 'severity', width: 80, render: (s: string) => <Tag color={SEV_COLOR[s]}>{s}</Tag> },
          { title: 'Nguồn', dataIndex: 'source', width: 120, render: (s: string) => SOURCE_LABEL[s] ?? s },
          { title: 'Bài học', render: (_, f) => f.lesson_id ? <Link to={`/lessons/${f.lesson_id}`}>{f.lesson_title}</Link> : '—', width: 220 },
          { title: 'Bước', dataIndex: 'step_id', width: 70 },
          { title: 'Nội dung', dataIndex: 'message' },
          { title: 'Lúc', render: (_, f) => fmtDate(f.created_at, true), width: 120 },
          { title: '', width: 160, render: (_, f) => f.status === 'open' ? <Space><Button size="small" onClick={() => upd({ id: f.id, status: 'fixed' })}>Đã sửa</Button><Button size="small" type="text" onClick={() => upd({ id: f.id, status: 'dismissed' })}>Bỏ qua</Button></Space>
            : <Button size="small" type="text" onClick={() => upd({ id: f.id, status: 'open' })}>Mở lại</Button> },
        ]} />
      </div>
    </div>
  )
}
