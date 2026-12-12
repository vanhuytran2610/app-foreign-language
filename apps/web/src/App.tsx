import {
  ArrowDown01Icon,
  BookOpen01Icon,
  ChartLineData01Icon,
  Home05Icon,
  Logout01Icon,
  Message01Icon,
  UserIcon,
} from "@hugeicons/core-free-icons";
import { Icon } from "@polyglot/shared";
import { Dropdown, Spin } from "antd";
import { Suspense, lazy, useEffect } from "react";
import { useDispatch } from "react-redux";
import {
  NavLink,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import { api, useLogoutMutation, useMeQuery } from "./api";
import UserAvatar from "./components/UserAvatar";
import { PageSkeleton } from "./components/Skeletons";
import LoginPage from "./pages/Login";
import { pages } from "./pages/loaders";
import { usePrefetchRoute } from "./prefetch";

// Mỗi trang là một chunk riêng, chỉ tải khi cần (và được tải trước khi rê chuột vào liên kết)
const HomePage = lazy(pages.home);
const CoursesPage = lazy(pages.courses);
const CoursePage = lazy(pages.course);
const LessonPage = lazy(pages.lesson);
const ProgressPage = lazy(pages.progress);
const FeedbackPage = lazy(pages.feedback);
const ProfilePage = lazy(pages.profile);

/** Chuyển trang thì cuộn về đầu trang (tức thì, không trượt). */
function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    document.documentElement.style.scrollBehavior = "auto";
    window.scrollTo(0, 0);
    document.documentElement.style.scrollBehavior = "";
  }, [pathname]);
  return null;
}

const NAV = [
  { to: "/", label: "Trang chủ", icon: Home05Icon, end: true },
  { to: "/courses", label: "Khóa học", icon: BookOpen01Icon },
  { to: "/progress", label: "Tiến độ", icon: ChartLineData01Icon },
  { to: "/feedback", label: "Góp ý", icon: Message01Icon },
  { to: "/profile", label: "Hồ sơ", icon: UserIcon },
];

function UserMenu({ name, avatar }: { name: string; avatar: string | null }) {
  const navigate = useNavigate();
  const dispatch = useDispatch();
  const [logout] = useLogoutMutation();
  return (
    <Dropdown
      trigger={["click"]}
      placement="bottomRight"
      menu={{
        items: [
          {
            key: "profile",
            icon: <Icon icon={UserIcon} size={16} />,
            label: "Hồ sơ",
          },
          { type: "divider" },
          {
            key: "logout",
            icon: <Icon icon={Logout01Icon} size={16} />,
            label: "Đăng xuất",
            danger: true,
          },
        ],
        onClick: async ({ key }) => {
          if (key === "profile") navigate("/profile");
          else {
            await logout();
            dispatch(api.util.resetApiState());
          }
        },
      }}
    >
      <button
        type="button"
        className="flex max-w-[50%] shrink-0 items-center gap-2 rounded-full bg-white py-1.5 pl-1.5 pr-3 text-sm shadow-[0_1px_2px_rgba(0,0,0,0.05)] transition hover:bg-brand-soft"
      >
        <UserAvatar name={name} src={avatar} size={32} />
        <span className="truncate">{name}</span>
        <Icon icon={ArrowDown01Icon} size={14} />
      </button>
    </Dropdown>
  );
}

export default function App() {
  const { data: me, isLoading, isError } = useMeQuery();
  const loc = useLocation();
  const prefetch = usePrefetchRoute();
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
        <Route
          path="*"
          element={
            <Navigate to="/login" replace state={{ from: loc.pathname }} />
          }
        />
      </Routes>
    );
  }
  const inLesson = loc.pathname.startsWith("/lesson/");
  return (
    <div className="min-h-screen">
      {!inLesson && (
        <header className="sticky top-0 z-20 hidden bg-canvas/80 backdrop-blur md:block">
          <div className="mx-auto flex h-20 max-w-6xl items-center gap-8 px-6">
            <NavLink
              to="/"
              className="flex items-center gap-7 text-4xl font-medium"
            >
              <span className="grid h-10 w-0 place-items-center font-semibold text-blue-600">
                H
              </span>
              <span className="grid h-10 w-0 place-items-center font-semibold text-cyan-500">
                A
              </span>
              <span className="grid h-10 w-0 place-items-center font-semibold text-orange-400">
                V
              </span>
              <span className="grid h-10 w-0 place-items-center font-semibold text-green-400">
                O
              </span>
              <span className="grid h-10 w-0 place-items-center font-semibold text-yellow-400">
                Y
              </span>
            </NavLink>
            <nav className="ml-auto -mr-2 flex gap-1.5">
              {NAV.filter((n) => n.to !== "/" && n.to !== "/profile").map(
                (n) => (
                  <NavLink
                    key={n.to}
                    to={n.to}
                    onMouseEnter={() => prefetch(n.to)}
                    onTouchStart={() => prefetch(n.to)}
                    onFocus={() => prefetch(n.to)}
                    className={({ isActive }) =>
                      `flex items-center gap-2 rounded-full px-4 py-2.5 text-sm transition ${isActive ? "bg-nav" : "text-ink/70 hover:bg-white"}`
                    }
                  >
                    <Icon icon={n.icon} size={20} />
                    {n.label}
                  </NavLink>
                ),
              )}
            </nav>
            <UserMenu name={me.name} avatar={me.avatar_url} />
          </div>
        </header>
      )}
      {!inLesson && (
        <header className="sticky top-0 z-20 flex justify-center bg-canvas/90 py-4 backdrop-blur md:hidden">
          <div className="flex items-center gap-7 text-4xl font-medium">
            <span className="grid h-10 w-0 place-items-center font-semibold text-blue-600">
              H
            </span>
            <span className="grid h-10 w-0 place-items-center font-semibold text-cyan-500">
              A
            </span>
            <span className="grid h-10 w-0 place-items-center font-semibold text-orange-400">
              V
            </span>
            <span className="grid h-10 w-0 place-items-center font-semibold text-green-400">
              O
            </span>
            <span className="grid h-10 w-0 place-items-center font-semibold text-yellow-400">
              Y
            </span>
          </div>
        </header>
      )}
      <main
        className={
          inLesson
            ? ""
            : "mx-auto max-w-6xl px-5 pb-32 pt-2 md:px-6 md:pb-12 md:pt-4"
        }
      >
        <ScrollToTop />
        <Suspense fallback={<PageSkeleton />}>
          <div key={loc.pathname} className="page-enter">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/courses" element={<CoursesPage />} />
          <Route path="/courses/:slug" element={<CoursePage />} />
          <Route path="/lesson/:id" element={<LessonPage />} />
          <Route path="/progress" element={<ProgressPage />} />
          <Route path="/feedback" element={<FeedbackPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
          </div>
        </Suspense>
      </main>
      {!inLesson && (
        <nav
          className="dock fixed inset-x-0 bottom-0 z-20 flex items-center justify-between rounded-t-[28px] px-5 pb-5 pt-2.5 md:hidden"
          aria-label="Điều hướng chính"
        >
          {NAV.map((n) => (
            <NavLink
              key={n.to}
              to={n.to}
                    onMouseEnter={() => prefetch(n.to)}
                    onTouchStart={() => prefetch(n.to)}
                    onFocus={() => prefetch(n.to)}
              end={n.end}
              aria-label={n.label}
              className={({ isActive }) =>
                `flex items-center gap-2 rounded-full p-3 text-sm transition ${isActive ? "bg-nav" : ""}`
              }
            >
              {({ isActive }) => (
                <>
                  <Icon icon={n.icon} size={26} />
                  {isActive && <span className="pr-1">{n.label}</span>}
                </>
              )}
            </NavLink>
          ))}
        </nav>
      )}
    </div>
  );
}
