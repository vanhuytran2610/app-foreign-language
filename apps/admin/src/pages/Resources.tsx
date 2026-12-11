import { Button, Segmented, Space, Table, Tag } from 'antd'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useResourcesQuery, useUpdateResourceMutation } from '../api'
import { STATUS_COLOR, STATUS_LABEL, Title } from './ui'

export default function ResourcesPage() {
  const [status, setStatus] = useState('candidate')
  const { data, isFetching } = useResourcesQuery({ status: status || undefined })
  const [upd] = useUpdateResourceMutation()
  return (
    <div>
      <Title sub="Thêm tài liệu trong trang sửa bài học. Chỉ lưu tiêu đề, link, tóm tắt và trích đoạn ngắn.">Tài liệu thực tế</Title>
      <Segmented className="mb-3" value={status} onChange={(v) => setStatus(String(v))}
        options={[{ label: 'Chờ duyệt', value: 'candidate' }, { label: 'Đã duyệt', value: 'approved' }, { label: 'Từ chối', value: 'rejected' }, { label: 'Tất cả', value: '' }]} />
      <div className="card">
        <Table rowKey="id" loading={isFetching} dataSource={data} scroll={{ x: 800 }} columns={[
          { title: 'Tài liệu', render: (_, r) => <div><Tag>{r.kind}</Tag><a href={r.url} target="_blank" rel="noopener noreferrer">{r.title || r.url}</a><div className="text-xs text-slate-400">{r.source_domain}</div></div> },
          { title: 'Bài học', render: (_, r) => <Link to={`/lessons/${r.lesson_id}`}>{r.lesson_title}</Link> },
          { title: 'Phủ từ vựng', render: (_, r) => r.coverage == null ? '—' : `${Math.round(r.coverage * 100)}% (${r.vocab_hits.join(', ')})` },
          { title: 'Link', dataIndex: 'link_status', render: (s: string) => <Tag color={s === 'ok' ? 'green' : s === 'unchecked' ? 'default' : 'red'}>{s}</Tag> },
          { title: 'Trạng thái', dataIndex: 'status', render: (s: string) => <Tag color={STATUS_COLOR[s]}>{STATUS_LABEL[s]}</Tag> },
          { title: '', render: (_, r) => <Space>
            {r.status !== 'approved' && <Button size="small" onClick={() => upd({ id: r.id, status: 'approved' })}>Duyệt</Button>}
            {r.status !== 'rejected' && <Button size="small" type="text" onClick={() => upd({ id: r.id, status: 'rejected' })}>Từ chối</Button>}
          </Space> },
        ]} />
      </div>
    </div>
  )
}
