import { FEEDBACK_STATUS, FEEDBACK_TYPE, errorText, fmtDate, type Feedback } from '@polyglot/shared'
import { App, Button, Form, Input, Modal, Rate, Segmented, Select, Table, Tag } from 'antd'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useFeedbackQuery, useReadAllFeedbackMutation, useReadFeedbackMutation, useUpdateFeedbackMutation } from '../api'
import { Title } from './ui'

export default function FeedbackPage() {
  const [status, setStatus] = useState('new')
  const [type, setType] = useState<string | undefined>()
  const { data, isFetching } = useFeedbackQuery({ status: status || undefined, type })
  const [edit, setEdit] = useState<Feedback | null>(null)
  const [markRead] = useReadFeedbackMutation()
  const [markAll, all] = useReadAllFeedbackMutation()
  const { message } = App.useApp()
  const unread = data?.unread ?? 0
  const open = (f: Feedback) => { if (!f.read_at) markRead(f.id); setEdit(f) }
  return (
    <div>
      <Title extra={<Button disabled={!unread} loading={all.isLoading}
        onClick={async () => { const r = await markAll(); 'error' in r ? message.error(errorText(r.error)) : message.success(`Đã đọc ${r.data.marked} góp ý`) }}>
        Đánh dấu đã đọc tất cả{unread ? ` (${unread})` : ''}</Button>}>Góp ý của học viên</Title>
      <div className="mb-3 flex flex-wrap gap-2">
        <Segmented value={status} onChange={(v) => setStatus(String(v))} options={[
          ...Object.entries(FEEDBACK_STATUS).map(([value, s]) => ({ value, label: `${s.label} (${data?.counts[value] ?? 0})` })), { value: '', label: 'Tất cả' }]} />
        <Select allowClear placeholder="Loại" style={{ width: 180 }} value={type} onChange={setType} options={Object.entries(FEEDBACK_TYPE).map(([value, label]) => ({ value, label }))} />
      </div>
      <div className="card">
        <Table rowKey="id" loading={isFetching} dataSource={data?.items} scroll={{ x: 800 }}
          rowClassName={(f) => `cursor-pointer ${f.read_at ? '' : 'font-bold'}`}
          onRow={(f) => ({ onClick: () => { if (!f.read_at) markRead(f.id) } })} columns={[
          { title: 'Lúc', render: (_, f) => fmtDate(f.created_at, true), width: 120 },
          { title: 'Người gửi', render: (_, f) => f.user && <Link to={`/users/${f.user.id}`}>{f.user.name}</Link>, width: 140 },
          { title: 'Loại', render: (_, f) => <Tag>{FEEDBACK_TYPE[f.type]}</Tag>, width: 130 },
          { title: 'Nội dung', render: (_, f) => <div><div className="line-clamp-2">{f.message}</div>{f.lesson_id && <Link className="text-xs" to={`/lessons/${f.lesson_id}`}>Bài #{f.lesson_id}{f.step_id && ` · bước ${f.step_id}`}</Link>}</div> },
          { title: 'Đánh giá', render: (_, f) => f.rating ? <Rate disabled value={f.rating} className="!text-xs" /> : '—', width: 120 },
          { title: 'Trạng thái', render: (_, f) => <Tag color={FEEDBACK_STATUS[f.status].color}>{FEEDBACK_STATUS[f.status].label}</Tag>, width: 110 },
          { title: '', render: (_, f) => <Button size="small" onClick={() => open(f)}>Xử lý</Button>, width: 80 },
        ]} />
      </div>
      {edit && <EditModal f={edit} onClose={() => setEdit(null)} />}
    </div>
  )
}

function EditModal({ f, onClose }: { f: Feedback; onClose: () => void }) {
  const [form] = Form.useForm()
  const [upd, u] = useUpdateFeedbackMutation()
  const { message } = App.useApp()
  return (
    <Modal open title="Xử lý góp ý" okText="Lưu" cancelText="Hủy" onCancel={onClose} confirmLoading={u.isLoading}
      onOk={async () => { const v = await form.validateFields(); const r = await upd({ id: f.id, ...v }); if ('error' in r) return message.error(errorText(r.error)); onClose() }}>
      <p className="mb-3 whitespace-pre-line rounded-lg bg-slate-50 p-3 text-sm">{f.message}</p>
      <Form form={form} layout="vertical" initialValues={{ status: f.status === 'new' ? 'in_progress' : f.status, reply: f.reply }}>
        <Form.Item name="status" label="Trạng thái"><Select options={Object.entries(FEEDBACK_STATUS).map(([value, s]) => ({ value, label: s.label }))} /></Form.Item>
        <Form.Item name="reply" label="Phản hồi cho học viên (họ sẽ thấy trong trang Góp ý)"><Input.TextArea rows={3} maxLength={2000} /></Form.Item>
      </Form>
    </Modal>
  )
}
