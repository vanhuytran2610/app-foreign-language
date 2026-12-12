import { FEEDBACK_STATUS, FEEDBACK_TYPE, errorText, fmtDate, type Feedback } from '@polyglot/shared'
import { Alert, App, Button, Form, Input, Rate, Select, Tag } from 'antd'
import { useCoursesQuery, useMyFeedbackQuery, useSendFeedbackMutation } from '../api'
import { PageTitle } from '../components/ui'

export default function FeedbackPage() {
  const [form] = Form.useForm()
  const { data: list } = useMyFeedbackQuery()
  const { data: courses } = useCoursesQuery()
  const [send, s] = useSendFeedbackMutation()
  const { message } = App.useApp()
  async function submit(v: Partial<Feedback>) {
    const r = await send({ ...v, page: '/feedback' })
    if ('error' in r) return
    message.success('Đã gửi góp ý. Cảm ơn bạn!')
    form.resetFields()
  }
  return (
    <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
      <div>
        <PageTitle title="Góp ý" sub="Mọi góp ý đều được đội ngũ đọc và phản hồi." />
        <div className="card p-5 md:p-6">
          {s.error && <Alert className="mb-3" type="error" showIcon message={errorText(s.error)} />}
          <Form form={form} layout="vertical" onFinish={submit} initialValues={{ type: 'feature' }} requiredMark={false}>
            <Form.Item name="type" label="Loại góp ý">
              <Select className="border-gray-600" options={Object.entries(FEEDBACK_TYPE).map(([value, label]) => ({ value, label }))} />
            </Form.Item>
            <Form.Item name="rating" label="Bạn thấy ứng dụng thế nào?"><Rate /></Form.Item>
            <Form.Item name="course_id" label="Khóa học liên quan (không bắt buộc)">
              <Select className="border-gray-600" allowClear placeholder="Chọn khóa học" options={courses?.map((c) => ({ value: c.id, label: c.title }))} />
            </Form.Item>
            <Form.Item name="message" label="Nội dung" rules={[{ required: true, min: 5, message: 'Viết ít nhất 5 ký tự' }]}>
              <Input.TextArea className="border-gray-600" rows={5} maxLength={3000} showCount placeholder="Bạn muốn chúng tôi cải thiện điều gì?" />
            </Form.Item>
            <Button type="primary" htmlType="submit" loading={s.isLoading} block>Gửi góp ý</Button>
          </Form>
        </div>
      </div>
      <div className="md:ml-6">
        <h2 className="mb-3 mt-1 pt-5 text-2xl font-normal md:mt-16">Góp ý của bạn</h2>
        <div className="space-y-3">
          {list?.length ? list.map((f) => (
            <div key={f.id} className="tile p-4">
              <div className="mb-1 flex items-center gap-2 text-xs text-slate-500">
                <Tag color={FEEDBACK_STATUS[f.status].color}>{FEEDBACK_STATUS[f.status].label}</Tag>{FEEDBACK_TYPE[f.type]} · {fmtDate(f.created_at, true)}
              </div>
              <p className="whitespace-pre-line text-sm">{f.message}</p>
              {f.reply && <div className="mt-2 rounded-2xl bg-white p-3 text-sm"><b>Phản hồi:</b> {f.reply}</div>}
            </div>
          )) : <p className="text-sm text-slate-500">Bạn chưa gửi góp ý nào.</p>}
        </div>
      </div>
    </div>
  )
}
