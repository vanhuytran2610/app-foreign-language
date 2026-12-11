import { errorText } from '@polyglot/shared'
import { Alert, Button, Form, Input } from 'antd'
import { useNavigate } from 'react-router-dom'
import { useLoginMutation } from '../api'

export default function LoginPage() {
  const [login, l] = useLoginMutation()
  const nav = useNavigate()
  return (
    <div className="grid min-h-screen place-items-center bg-ink px-4">
      <div className="w-full max-w-sm rounded-2xl bg-white p-6">
        <div className="mb-5 flex items-center gap-2 text-lg font-bold"><span className="grid h-9 w-9 place-items-center rounded-lg bg-brand text-white">H</span>Havoy Admin</div>
        {l.error && <Alert type="error" showIcon className="mb-3" message={errorText(l.error)} />}
        <Form layout="vertical" requiredMark={false} onFinish={async (v) => { const r = await login(v); if (!('error' in r)) nav('/', { replace: true }) }}>
          <Form.Item name="username" label="Username" rules={[{ required: true, message: 'Nhập username' }]}><Input autoComplete="username" autoCapitalize="none" spellCheck={false} /></Form.Item>
          <Form.Item name="password" label="Mật khẩu" rules={[{ required: true }]}><Input.Password autoComplete="current-password" /></Form.Item>
          <Button type="primary" htmlType="submit" block loading={l.isLoading}>Đăng nhập</Button>
        </Form>
      </div>
    </div>
  )
}
