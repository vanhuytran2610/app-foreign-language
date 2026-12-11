import { Camera01Icon, Delete02Icon, Logout01Icon } from '@hugeicons/core-free-icons'
import { Icon, errorText, fmtDate } from '@polyglot/shared'
import { App, Button, Form, Input, InputNumber, Upload } from 'antd'
import { useDispatch } from 'react-redux'
import { api, useChangePasswordMutation, useDeleteAvatarMutation, useLogoutAllMutation, useLogoutMutation, useMeQuery, useUpdateMeMutation, useUploadAvatarMutation } from '../api'
import UserAvatar from '../components/UserAvatar'
import { PageTitle } from '../components/ui'

const MAX_AVATAR = 3_000_000

export default function ProfilePage() {
  const { data: me } = useMeQuery()
  const [update, u] = useUpdateMeMutation()
  const [changePw, p] = useChangePasswordMutation()
  const [uploadAvatar, up] = useUploadAvatarMutation()
  const [deleteAvatar, del] = useDeleteAvatarMutation()
  const [logoutAll] = useLogoutAllMutation()
  const [logout] = useLogoutMutation()
  const dispatch = useDispatch()
  const { message } = App.useApp()
  const [pwForm] = Form.useForm()
  if (!me) return null
  return (
    <div className="mx-auto max-w-xl space-y-5">
      <PageTitle title="Hồ sơ" actions={
        <button type="button" aria-label="Đăng xuất" title="Đăng xuất" className="round-btn md:hidden" onClick={async () => { await logout(); dispatch(api.util.resetApiState()) }}><Icon icon={Logout01Icon} size={22} /></button>
      } />
      <div className="flex flex-col items-center gap-1 pb-1 text-center">
        <div className="rounded-full border-2 border-brand-soft p-1"><UserAvatar name={me.name} src={me.avatar_url} size={112} /></div>
        <div className="mt-3 text-2xl font-normal">{me.name}</div>
        <div className="text-xs text-ink/60">@{me.username} · tham gia {fmtDate(me.created_at)}</div>
      </div>
      <div className="card flex flex-wrap items-center gap-5 p-5">
        <div className="space-y-2">
          <div className="font-medium">Ảnh đại diện</div>
          <div className="text-sm text-slate-500">JPG, PNG, WebP hoặc GIF, tối đa 3 MB. Ảnh sẽ được cắt vuông theo khuôn mặt.</div>
          <div className="flex flex-wrap gap-2">
            <Upload accept="image/jpeg,image/png,image/webp,image/gif" showUploadList={false}
              beforeUpload={async (file) => {
                if (!/^image\/(jpeg|png|webp|gif)$/.test(file.type)) { message.error('Chỉ nhận ảnh JPG, PNG, WebP hoặc GIF'); return Upload.LIST_IGNORE }
                if (file.size > MAX_AVATAR) { message.error('Ảnh tối đa 3 MB'); return Upload.LIST_IGNORE }
                const fd = new FormData()
                fd.append('file', file)
                const r = await uploadAvatar(fd)
                if ('error' in r) message.error(errorText(r.error))
                else message.success('Đã cập nhật ảnh đại diện')
                return Upload.LIST_IGNORE
              }}>
              <Button icon={<Icon icon={Camera01Icon} size={16} />} loading={up.isLoading}>{me.avatar_url ? 'Đổi ảnh' : 'Tải ảnh lên'}</Button>
            </Upload>
            {me.avatar_url && (
              <Button danger icon={<Icon icon={Delete02Icon} size={16} />} loading={del.isLoading}
                onClick={async () => { const r = await deleteAvatar(); 'error' in r ? message.error(errorText(r.error)) : message.success('Đã xóa ảnh') }}>Xóa ảnh</Button>
            )}
          </div>
        </div>
      </div>
      <div className="card p-5">
        <Form layout="vertical" initialValues={{ name: me.name, daily_goal_min: me.daily_goal_min }}
          onFinish={async (v) => { const r = await update(v); 'error' in r ? message.error(errorText(r.error)) : message.success('Đã lưu') }}>
          <Form.Item name="name" label="Tên hiển thị" rules={[{ required: true }]}><Input className="border-gray-600" /></Form.Item>
          <Form.Item name="daily_goal_min" label="Mục tiêu mỗi ngày (phút)"><InputNumber min={5} max={120} className="!w-full border-gray-600" /></Form.Item>
          <Button type="primary" htmlType="submit" loading={u.isLoading}>Lưu</Button>
        </Form>
      </div>
      <div className="card p-5">
        <h2 className="mb-3 text-lg font-normal">Đổi mật khẩu</h2>
        <Form form={pwForm} layout="vertical" onFinish={async (v) => {
          const r = await changePw(v)
          if ('error' in r) return message.error(errorText(r.error))
          message.success('Đã đổi mật khẩu'); pwForm.resetFields()
        }}>
          <Form.Item name="current" label="Mật khẩu hiện tại" rules={[{ required: true }]}><Input.Password className="border-gray-600" autoComplete="current-password" /></Form.Item>
          <Form.Item name="new" label="Mật khẩu mới" rules={[{ required: true, min: 8, message: 'Tối thiểu 8 ký tự' }]}><Input.Password className="border-gray-600" autoComplete="new-password" /></Form.Item>
          <Form.Item name="confirm" label="Xác nhận mật khẩu mới" dependencies={['new']} rules={[{ required: true, message: 'Nhập lại mật khẩu mới' }, ({ getFieldValue }) => ({
            validator: (_, v) => (!v || getFieldValue('new') === v ? Promise.resolve() : Promise.reject(new Error('Mật khẩu xác nhận không khớp'))),
          })]}><Input.Password className="border-gray-600" autoComplete="new-password" /></Form.Item>
          <Button htmlType="submit" loading={p.isLoading}>Đổi mật khẩu</Button>
        </Form>
      </div>
      <div className="card p-5">
        <h2 className="mb-1 text-lg font-normal">Phiên đăng nhập</h2>
        <p className="mb-3 text-sm text-slate-500">Đăng xuất khỏi tất cả trình duyệt và thiết bị đang đăng nhập tài khoản này, kể cả thiết bị hiện tại.</p>
        <Button danger onClick={async () => { await logoutAll(); dispatch(api.util.resetApiState()) }}>Đăng xuất khỏi mọi thiết bị</Button>
      </div>
    </div>
  )
}
