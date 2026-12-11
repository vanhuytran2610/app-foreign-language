import {
  AiMagicIcon, BookOpen01Icon, DashboardSquare01Icon, Flag01Icon, Link01Icon, Logout01Icon, Message01Icon, UserGroupIcon,
} from '@hugeicons/core-free-icons'
import { Icon } from '@polyglot/shared'
import { Badge, Button, Layout, Menu, Result, Spin } from 'antd'
import { useDispatch } from 'react-redux'
import { Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { api, useLogoutMutation, useMeQuery, useOverviewQuery } from './api'
import AiPage from './pages/Ai'
import CoursePage from './pages/Course'
import CoursesPage from './pages/Courses'
import DashboardPage from './pages/Dashboard'
import FeedbackPage from './pages/Feedback'
import LessonEditor from './pages/LessonEditor'
import LoginPage from './pages/Login'
import QaPage from './pages/Qa'
import ResourcesPage from './pages/Resources'
import UserPage from './pages/User'
import UsersPage from './pages/Users'

export default function App() {
  const { data: me, isLoading, isError } = useMeQuery()
  if (isLoading) return <div className="grid h-screen place-items-center"><Spin size="large" /></div>
  if (isError || !me) {
    return <Routes><Route path="/login" element={<LoginPage />} /><Route path="*" element={<Navigate to="/login" replace />} /></Routes>
  }
  if (me.role !== 'admin') return <NoAccess />
  return <Shell name={me.name} />
}

function NoAccess() {
  const [logout] = useLogoutMutation()
  const dispatch = useDispatch()
  return <Result status="403" title="Tài khoản không có quyền quản trị"
    extra={<Button onClick={async () => { await logout(); dispatch(api.util.resetApiState()) }}>Đăng nhập tài khoản khác</Button>} />
}

function Shell({ name }: { name: string }) {
  const nav = useNavigate()
  const loc = useLocation()
  const { data: ov } = useOverviewQuery(undefined, { pollingInterval: 60_000, skipPollingIfUnfocused: true })
  const [logout] = useLogoutMutation()
  const dispatch = useDispatch()
  const items = [
    { key: '/', icon: <Icon icon={DashboardSquare01Icon} size={18} />, label: 'Tổng quan' },
    { key: '/courses', icon: <Icon icon={BookOpen01Icon} size={18} />, label: 'Khóa học' },
    { key: '/ai', icon: <Icon icon={AiMagicIcon} size={18} />, label: 'Tạo bài bằng AI' },
    { key: '/qa', icon: <Icon icon={Flag01Icon} size={18} />, label: <span>Kiểm duyệt <Badge count={ov?.open_flags} size="small" /></span> },
    { key: '/resources', icon: <Icon icon={Link01Icon} size={18} />, label: 'Tài liệu thực tế' },
    { key: '/users', icon: <Icon icon={UserGroupIcon} size={18} />, label: 'Người học' },
    { key: '/feedback', icon: <Icon icon={Message01Icon} size={18} />, label: <span>Góp ý <Badge count={ov?.new_feedback} size="small" /></span> },
  ]
  const active = items.map((i) => i.key).filter((k) => (k === '/' ? loc.pathname === '/' : loc.pathname.startsWith(k))).pop() ?? '/'
  return (
    <Layout className="min-h-screen">
      <Layout.Sider breakpoint="lg" collapsedWidth={0} width={232} theme="dark" className="!bg-ink">
        <div className="flex h-14 items-center gap-2 px-5 font-bold text-white"><span className="grid h-8 w-8 place-items-center rounded-lg bg-brand">H</span>Havoy Admin</div>
        <Menu theme="dark" mode="inline" selectedKeys={[active]} items={items} onClick={(e) => nav(e.key)} className="!bg-ink" />
        <div className="absolute inset-x-0 bottom-4 px-5 text-sm text-slate-400">
          <div className="truncate">{name}</div>
          <button type="button" className="mt-1 flex items-center gap-1 text-slate-300 hover:text-white"
            onClick={async () => { await logout(); dispatch(api.util.resetApiState()) }}><Icon icon={Logout01Icon} size={16} />Đăng xuất</button>
        </div>
      </Layout.Sider>
      <Layout.Content className="min-w-0 bg-slate-50 p-4 md:p-6">
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/courses" element={<CoursesPage />} />
          <Route path="/courses/:id" element={<CoursePage />} />
          <Route path="/lessons/:id" element={<LessonEditor />} />
          <Route path="/ai" element={<AiPage />} />
          <Route path="/qa" element={<QaPage />} />
          <Route path="/resources" element={<ResourcesPage />} />
          <Route path="/users" element={<UsersPage />} />
          <Route path="/users/:id" element={<UserPage />} />
          <Route path="/feedback" element={<FeedbackPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Layout.Content>
    </Layout>
  )
}
