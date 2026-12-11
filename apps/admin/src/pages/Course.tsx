import { AiMagicIcon } from '@hugeicons/core-free-icons'
import { Icon, errorText } from '@polyglot/shared'
import { App, Button, Collapse, Form, Input, InputNumber, Modal, Select, Skeleton, Table, Tag } from 'antd'
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useCourseQuery, useCreateLessonMutation, useGenerateMutation, useUpdateCourseMutation, useUpdateLevelMutation } from '../api'
import { STATUS_COLOR, STATUS_LABEL, Title } from './ui'

export default function CoursePage() {
  const id = Number(useParams().id)
  const { data: c, isLoading } = useCourseQuery(id)
  const [updateCourse] = useUpdateCourseMutation()
  const [updateLevel] = useUpdateLevelMutation()
  const [createLesson] = useCreateLessonMutation()
  const [genLevel, setGenLevel] = useState<number | null>(null)
  const nav = useNavigate()
  const { message, modal } = App.useApp()
  if (isLoading || !c) return <Skeleton active />

  return (
    <div>
      <Link to="/courses" className="text-sm text-slate-500">← Khóa học</Link>
      <Title extra={
        <Select value={c.status} style={{ width: 160 }} onChange={(status) => updateCourse({ id, status })}
          options={[{ value: 'published', label: 'Hiển thị cho học viên' }, { value: 'draft', label: 'Ẩn khóa học' }]} />
      } sub={`${c.language.name} · ${c.domain.name}`}>{c.title}</Title>
      <div className="card mb-5 p-4">
        <Form layout="vertical" initialValues={{ title: c.title, description: c.description }} onFinish={async (v) => { await updateCourse({ id, ...v }); message.success('Đã lưu') }}>
          <div className="grid gap-3 md:grid-cols-[1fr_2fr]">
            <Form.Item name="title" label="Tên khóa" rules={[{ required: true }]}><Input /></Form.Item>
            <Form.Item name="description" label="Mô tả"><Input /></Form.Item>
          </div>
          <Button htmlType="submit">Lưu thông tin</Button>
        </Form>
      </div>
      <Collapse defaultActiveKey={c.levels.map((l) => l.id)} items={c.levels.map((lv) => ({
        key: lv.id,
        label: <span className="font-semibold">Cấp {lv.position} · {lv.name} <span className="font-normal text-slate-400">({lv.lessons.length} bài)</span></span>,
        extra: (
          <span className="flex gap-2" onClick={(e) => e.stopPropagation()}>
            <Button size="small" icon={<Icon icon={AiMagicIcon} size={14} />} onClick={() => setGenLevel(lv.id)}>Tạo bằng AI</Button>
            <Button size="small" onClick={() => {
              let title = ''
              modal.confirm({
                title: 'Thêm bài học trống', content: <Input autoFocus placeholder="Tiêu đề bài" onChange={(e) => (title = e.target.value)} />,
                okText: 'Tạo', cancelText: 'Hủy',
                onOk: async () => { if (!title.trim()) return; const r = await createLesson({ levelId: lv.id, title }); if ('data' in r && r.data) nav(`/lessons/${r.data.id}`) },
              })
            }}>+ Bài</Button>
          </span>
        ),
        children: (
          <div>
            <Input.TextArea className="mb-3" defaultValue={lv.goal} autoSize placeholder="Mục tiêu của cấp"
              onBlur={(e) => e.target.value !== lv.goal && updateLevel({ id: lv.id, goal: e.target.value }).then(() => message.success('Đã lưu mục tiêu'))} />
            <Table rowKey="id" size="small" pagination={false} dataSource={lv.lessons} scroll={{ x: 600 }} locale={{ emptyText: 'Chưa có bài — thêm bài hoặc tạo bằng AI' }} columns={[
              { title: '#', dataIndex: 'position', width: 50 },
              { title: 'Bài học', render: (_, x) => <Link to={`/lessons/${x.id}`}>{x.title}</Link> },
              { title: 'Bước', dataIndex: 'steps', width: 70 },
              { title: 'Trạng thái', render: (_, x) => <><Tag color={STATUS_COLOR[x.status]}>{STATUS_LABEL[x.status]}</Tag>{x.created_by_ai && <Tag>AI</Tag>}</> },
              { title: 'Cờ', dataIndex: 'open_flags', width: 70, render: (n: number) => n ? <Tag color="orange">{n}</Tag> : '—' },
            ]} />
          </div>
        ),
      }))} />
      <GenerateModal levelId={genLevel} onClose={() => setGenLevel(null)} />
    </div>
  )
}

export function GenerateModal({ levelId, onClose }: { levelId: number | null; onClose: () => void }) {
  const [gen, g] = useGenerateMutation()
  const nav = useNavigate()
  const { message } = App.useApp()
  const [form] = Form.useForm()
  return (
    <Modal open={levelId !== null} title="Tạo bài học bằng AI (Grok)" okText="Bắt đầu tạo" cancelText="Hủy" confirmLoading={g.isLoading} onCancel={onClose}
      onOk={async () => {
        const v = await form.validateFields()
        const r = await gen({ level_id: levelId!, ...v })
        if ('error' in r) return message.error(errorText(r.error))
        onClose()
        nav(`/ai?job=${r.data.id}`)
      }}>
      <p className="mb-3 text-sm text-slate-500">AI lập dàn ý rồi soạn từng bài. Mỗi bài được validator và AI tự kiểm tra, sau đó nằm ở trạng thái <b>Chờ duyệt</b> — học viên chưa thấy cho tới khi bạn xuất bản.</p>
      <Form form={form} layout="vertical" initialValues={{ count: 3, hint: '' }}>
        <Form.Item name="count" label="Số bài"><InputNumber min={1} max={10} /></Form.Item>
        <Form.Item name="hint" label="Gợi ý chủ đề (không bắt buộc)"><Input.TextArea rows={3} maxLength={1000} placeholder="VD: xử lý phàn nàn về phòng, gọi dịch vụ buồng phòng…" /></Form.Item>
      </Form>
    </Modal>
  )
}
