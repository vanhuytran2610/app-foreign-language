import { Camera01Icon, Delete02Icon } from '@hugeicons/core-free-icons'
import { Icon, errorText, fmtDate } from '@polyglot/shared'
import { App, Button, Form, Input, Upload } from 'antd'
import { useDispatch } from 'react-redux'
import { api, useChangePasswordMutation, useDeleteAvatarMutation, useLogoutAllMutation, useMeQuery, useUpdateMeMutation, useUploadAvatarMutation } from '../api'
import UserAvatar from '../components/UserAvatar'

const MAX_AVATAR = 3_000_000

export default function ProfilePage() {
  const { data: me } = useMeQuery()
  const [update, u] = useUpdateMeMutation()
  const [changePw, p] = useChangePasswordMutation()
  const [uploadAvatar, up] = useUploadAvatarMutation()
  const [deleteAvatar, del] = useDeleteAvatarMutation()
  const [logoutAll] = useLogoutAllMutation()
  const dispatch = useDispatch()
  const { message } = App.useApp()
  const [pwForm] = Form.useForm()
  if (!me) return null
  return (
    <div className="mx-auto max-w-xl space-y-5">
      <div>
        <h1 className="text-2xl font-bold">Hồ sơ quản trị viên</h1>
        <p className="mt-1 text-slate-500">Quản trị viên · tham gia {fmtDate(me.created_at)}</p>
      </div>

      <div className="card flex flex-col items-center gap-1 p-6 text-center">
        <div className="rounded-full border-2 border-brand-soft p-1"><UserAvatar name={me.name} src={me.avatar_url} size={104} /></div>
        <div className="mt-3 text-xl font-semibold">{me.name}</div>
        <div className="text-sm text-slate-500">@{me.username}</div>
        <div className="mt-4 flex flex-wrap justify-center gap-2">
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
        <div className="mt-1 text-xs text-slate-400">JPG, PNG, WebP hoặc GIF, tối đa 3 MB. Ảnh được cắt vuông theo khuôn mặt.</div>
      </div>

      <div className="card p-5">
        <h2 className="mb-3 font-semibold">Thông tin</h2>
        <Form layout="vertical" initialValues={{ name: me.name }}
          onFinish={async (v) => { const r = await update(v); 'error' in r ? message.error(errorText(r.error)) : message.success('Đã lưu') }}>
          <Form.Item label="Username"><Input value={me.username} disabled /></Form.Item>
          <Form.Item name="name" label="Tên hiển thị" rules={[{ required: true, message: 'Nhập tên hiển thị' }]}><Input /></Form.Item>
          <Button type="primary" htmlType="submit" loading={u.isLoading}>Lưu</Button>
        </Form>
      </div>

      <div className="card p-5">
        <h2 className="mb-3 font-semibold">Đổi mật khẩu</h2>
        <Form form={pwForm} layout="vertical" onFinish={async (v) => {
          const r = await changePw(v)
          if ('error' in r) return message.error(errorText(r.error))
          message.success('Đã đổi mật khẩu'); pwForm.resetFields()
        }}>
          <Form.Item name="current" label="Mật khẩu hiện tại" rules={[{ required: true, message: 'Nhập mật khẩu hiện tại' }]}><Input.Password autoComplete="current-password" /></Form.Item>
          <Form.Item name="new" label="Mật khẩu mới" rules={[{ required: true, min: 8, message: 'Tối thiểu 8 ký tự' }]}><Input.Password autoComplete="new-password" /></Form.Item>
          <Form.Item name="confirm" label="Xác nhận mật khẩu mới" dependencies={['new']} rules={[{ required: true, message: 'Nhập lại mật khẩu mới' }, ({ getFieldValue }) => ({
            validator: (_, v) => (!v || getFieldValue('new') === v ? Promise.resolve() : Promise.reject(new Error('Mật khẩu xác nhận không khớp'))),
          })]}><Input.Password autoComplete="new-password" /></Form.Item>
          <Button htmlType="submit" loading={p.isLoading}>Đổi mật khẩu</Button>
        </Form>
      </div>

      <div className="card p-5">
        <h2 className="mb-1 font-semibold">Phiên đăng nhập</h2>
        <p className="mb-3 text-sm text-slate-500">Đăng xuất khỏi tất cả trình duyệt và thiết bị đang đăng nhập tài khoản này, kể cả thiết bị hiện tại.</p>
        <Button danger onClick={async () => { await logoutAll(); dispatch(api.util.resetApiState()) }}>Đăng xuất khỏi mọi thiết bị</Button>
      </div>
    </div>
  )
}
