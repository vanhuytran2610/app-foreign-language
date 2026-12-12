import {
  AiMagicIcon,
  BookOpen01Icon,
  DashboardSquare01Icon,
  ArrowLeft01Icon,
  ArrowRight01Icon,
  Cancel01Icon,
  Flag01Icon,
  Link01Icon,
  Logout01Icon,
  Menu01Icon,
  Message01Icon,
  UserGroupIcon,
} from "@hugeicons/core-free-icons";
import { Icon } from "@polyglot/shared";
import { Badge, Button, Result, Spin, Tooltip } from "antd";
import { useEffect, useState, type ReactNode } from "react";
import { useDispatch } from "react-redux";
import {
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import type { User } from "@polyglot/shared";
import { api, useLogoutMutation, useMeQuery, useOverviewQuery } from "./api";
import Logo from "./components/Logo";
import UserAvatar from "./components/UserAvatar";
import AiPage from "./pages/Ai";
import CoursePage from "./pages/Course";
import CoursesPage from "./pages/Courses";
import DashboardPage from "./pages/Dashboard";
import FeedbackPage from "./pages/Feedback";
import LessonEditor from "./pages/LessonEditor";
import LoginPage from "./pages/Login";
import QaPage from "./pages/Qa";
import ProfilePage from "./pages/Profile";
import ResourcesPage from "./pages/Resources";
import UserPage from "./pages/User";
import UsersPage from "./pages/Users";

export default function App() {
  const { data: me, isLoading, isError } = useMeQuery();
  if (isLoading)
    return (
      <div className="grid h-screen place-items-center">
        <Spin size="large" />
      </div>
    );
  if (isError || !me) {
    return (
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }
  if (me.role !== "admin") return <NoAccess />;
  return <Shell me={me} />;
}

function NoAccess() {
  const [logout] = useLogoutMutation();
  const dispatch = useDispatch();
  return (
    <Result
      status="403"
      title="Tài khoản không có quyền quản trị"
      extra={
        <Button
          onClick={async () => {
            await logout();
            dispatch(api.util.resetApiState());
          }}
        >
          Đăng nhập tài khoản khác
        </Button>
      }
    />
  );
}

const COLLAPSE_KEY = "havoy.admin.sidebar";

interface NavDef {
  key: string;
  icon: typeof DashboardSquare01Icon;
  label: string;
  badge?: number;
}

/** Một mục menu: đầy đủ (icon + tên) hoặc thu gọn (chỉ icon, có tooltip). */
function NavItem({
  icon,
  label,
  badge,
  active,
  collapsed,
  large,
  onClick,
  children,
}: {
  icon?: NavDef["icon"];
  label: string;
  badge?: number;
  active?: boolean;
  collapsed?: boolean;
  large?: boolean;
  onClick: () => void;
  children?: ReactNode;
}) {
  const btn = (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      aria-current={active ? "page" : undefined}
      className={`relative flex w-full items-center rounded-xl text-left transition-colors ${
        collapsed ? "justify-center px-0 py-3" : `gap-3 px-3.5 ${large ? "py-4 text-base" : "py-2.5 text-sm"}`
      } ${active ? "bg-brand text-white" : "text-slate-300 hover:bg-white/10"}`}
    >
      <span className="relative grid shrink-0 place-items-center">
        {children ?? (icon && <Icon icon={icon} size={large ? 22 : 18} />)}
        {collapsed && !!badge && <span className="absolute -right-1 -top-1 h-2.5 w-2.5 rounded-full bg-red-500 ring-2 ring-ink" />}
      </span>
      {!collapsed && <span className="min-w-0 flex-1 truncate">{label}</span>}
      {!collapsed && !!badge && <Badge count={badge} size="small" />}
    </button>
  );
  return collapsed ? (
    <Tooltip title={label} placement="right">
      {btn}
    </Tooltip>
  ) : (
    btn
  );
}

function SidebarBody({
  me,
  items,
  active,
  collapsed = false,
  large = false,
  go,
}: {
  me: User;
  items: NavDef[];
  active: string;
  collapsed?: boolean;
  large?: boolean;
  go: (to: string) => void;
}) {
  const [logout] = useLogoutMutation();
  const dispatch = useDispatch();
  return (
    <>
      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-2" aria-label="Menu quản trị">
        {items.map((i) => (
          <NavItem key={i.key} icon={i.icon} label={i.label} badge={i.badge} active={active === i.key} collapsed={collapsed} large={large} onClick={() => go(i.key)} />
        ))}
      </nav>
      <div className="space-y-1 border-t border-white/10 px-3 py-3">
        {/* Tab hồ sơ: hiện ảnh đại diện và tên hiển thị thay cho chữ "Profile" */}
        <NavItem label={me.name} active={active === "/profile"} collapsed={collapsed} large={large} onClick={() => go("/profile")}>
          <UserAvatar name={me.name} src={me.avatar_url} size={large ? 32 : 26} />
        </NavItem>
        <NavItem
          icon={Logout01Icon}
          label="Đăng xuất"
          collapsed={collapsed}
          large={large}
          onClick={async () => {
            await logout();
            dispatch(api.util.resetApiState());
          }}
        />
      </div>
    </>
  );
}

function Shell({ me }: { me: User }) {
  const nav = useNavigate();
  const loc = useLocation();
  const { data: ov } = useOverviewQuery(undefined, {
    pollingInterval: 60_000,
    skipPollingIfUnfocused: true,
  });
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem(COLLAPSE_KEY) === "1");
  const [open, setOpen] = useState(false); // menu toàn màn hình trên mobile
  useEffect(() => localStorage.setItem(COLLAPSE_KEY, collapsed ? "1" : "0"), [collapsed]);
  useEffect(() => {
    document.body.style.overflow = open ? "hidden" : "";
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", esc);
    return () => {
      document.body.style.overflow = "";
      window.removeEventListener("keydown", esc);
    };
  }, [open]);

  const items: NavDef[] = [
    { key: "/", icon: DashboardSquare01Icon, label: "Tổng quan" },
    { key: "/courses", icon: BookOpen01Icon, label: "Khóa học" },
    { key: "/ai", icon: AiMagicIcon, label: "Tạo bài bằng AI" },
    { key: "/qa", icon: Flag01Icon, label: "Kiểm duyệt", badge: ov?.open_flags },
    { key: "/resources", icon: Link01Icon, label: "Tài liệu thực tế" },
    { key: "/users", icon: UserGroupIcon, label: "Người học" },
    { key: "/feedback", icon: Message01Icon, label: "Góp ý", badge: ov?.new_feedback },
  ];
  const active =
    [...items.map((i) => i.key), "/profile"]
      .filter((k) => (k === "/" ? loc.pathname === "/" : loc.pathname.startsWith(k)))
      .pop() ?? "/";
  const go = (to: string) => {
    setOpen(false);
    nav(to);
  };

  return (
    <div className="flex min-h-screen">
      {/* Desktop: sidebar có 2 chế độ (đầy đủ / chỉ icon), nút mũi tên ở mép để thu gọn */}
      <aside
        className={`sticky top-0 z-30 hidden h-screen shrink-0 flex-col bg-ink transition-[width] duration-200 lg:flex ${collapsed ? "w-[76px]" : "w-[232px]"}`}
      >
        <div className={`flex h-[72px] shrink-0 items-center ${collapsed ? "justify-center" : "px-6"}`}>
          <Logo className="text-3xl" compact={collapsed} />
        </div>
        <button
          type="button"
          onClick={() => setCollapsed((c) => !c)}
          aria-label={collapsed ? "Mở rộng menu" : "Thu gọn menu"}
          title={collapsed ? "Mở rộng menu" : "Thu gọn menu"}
          className="absolute -right-3.5 top-6 grid h-7 w-7 place-items-center rounded-full border border-slate-200 bg-white text-slate-600 shadow-sm transition hover:bg-slate-100"
        >
          <Icon icon={collapsed ? ArrowRight01Icon : ArrowLeft01Icon} size={16} />
        </button>
        <SidebarBody me={me} items={items} active={active} collapsed={collapsed} go={go} />
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Mobile: thanh trên có nút menu và logo ở giữa */}
        <header className="sticky top-0 z-20 grid h-14 grid-cols-[2.5rem_1fr_2.5rem] items-center border-b border-slate-200 bg-white/90 px-3 backdrop-blur lg:hidden">
          <button type="button" aria-label="Mở menu" onClick={() => setOpen(true)} className="grid h-10 w-10 place-items-center rounded-xl text-ink hover:bg-slate-100">
            <Icon icon={Menu01Icon} size={22} />
          </button>
          <Logo className="text-2xl" />
          <span />
        </header>
        <main className="min-w-0 flex-1 bg-slate-50 p-4 md:p-6">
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
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>

      {/* Mobile: menu phủ toàn màn hình */}
      <div
        className={`fixed inset-0 z-50 flex flex-col bg-ink transition-transform duration-200 lg:hidden ${open ? "translate-x-0" : "-translate-x-full"}`}
        aria-hidden={!open}
        inert={!open}
        role="dialog"
        aria-modal="true"
        aria-label="Menu"
      >
        <div className="flex h-14 shrink-0 items-center justify-between px-4">
          <Logo className="text-2xl" />
          <button type="button" aria-label="Đóng menu" onClick={() => setOpen(false)} className="grid h-10 w-10 place-items-center rounded-xl text-white hover:bg-white/10">
            <Icon icon={Cancel01Icon} size={22} />
          </button>
        </div>
        <SidebarBody me={me} items={items} active={active} large go={go} />
      </div>
    </div>
  );
}
