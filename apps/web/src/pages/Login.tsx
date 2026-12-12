import { SquareLock01Icon } from "@hugeicons/core-free-icons";
import { Icon, errorText } from "@polyglot/shared";
import { Alert, Button, Form, Input } from "antd";
import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useLoginMutation, useRegisterMutation } from "../api";
import Logo from "../components/Logo";

export default function LoginPage() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [login, l] = useLoginMutation();
  const [register, r] = useRegisterMutation();
  const nav = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from ?? "/";
  const err = mode === "login" ? l.error : r.error;

  async function submit(v: {
    username: string;
    password: string;
    name?: string;
    confirm_password?: string;
  }) {
    const res =
      mode === "login"
        ? await login({ username: v.username, password: v.password })
        : await register({
            username: v.username,
            name: v.name ?? "",
            password: v.password,
            confirm_password: v.confirm_password ?? "",
          });
    if (!("error" in res))
      nav(from === "/login" ? "/" : from, { replace: true });
  }

  return (
    <div className="min-h-screen bg-canvas md:grid md:grid-cols-[1.1fr_1fr]">
      {/* Cột giới thiệu: chỉ hiện trên màn rộng */}
      <aside className="relative hidden overflow-hidden bg-brand-soft md:flex md:flex-col md:justify-between md:p-14">
        <div className="flex items-center gap-12 text-6xl font-medium">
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

        <div>
          <h1 className="text-5xl font-normal leading-[1.1]">
            Welcome in
            <br />
            Havoy
          </h1>
          <p className="mt-6 max-w-md text-base leading-relaxed text-ink/80">
            Học tiếng Anh, Trung, Hàn cho công việc: giao tiếp, văn phòng, khách
            sạn, nhà hàng và CNTT. Mỗi ngày chỉ cần 15 phút, từ nhập môn đến vận
            dụng.
          </p>
        </div>
        <div className="pointer-events-none absolute -bottom-24 -right-24 h-80 w-80 rounded-full bg-white/50" />
        <div className="pointer-events-none absolute -right-10 top-32 h-40 w-40 rounded-[3rem_3rem_0_3rem] bg-nav/70" />
      </aside>

      <main className="flex min-h-screen items-center justify-center px-5 py-10 md:min-h-0">
        <div className="w-full max-w-sm">
          <Logo className="mb-8 text-4xl md:hidden" />
          
          <div className="mx-auto mb-7 grid h-16 w-16 place-items-center rounded-full border-2 border-ink">
            <Icon icon={SquareLock01Icon} size={36} />
          </div>
          <div className="mb-5 grid grid-cols-2 rounded-full bg-white p-1.5 text-sm font-semibold">
            {(["login", "register"] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setMode(m)}
                className={`rounded-full py-3 transition ${mode === m ? "bg-brand-soft" : "text-ink/60"}`}
              >
                {m === "login" ? "Đăng nhập" : "Đăng ký"}
              </button>
            ))}
          </div>
          {err && (
            <Alert
              type="error"
              showIcon
              className="mb-3 !rounded-2xl"
              message={errorText(err)}
            />
          )}
          <Form layout="vertical" onFinish={submit} requiredMark={false}>
            <Form.Item
              name="username"
              label={<span className="text-xs text-ink/70">Username</span>}
              extra={
                mode === "register"
                  ? "3–30 ký tự: chữ không dấu, số, dấu _ hoặc ."
                  : undefined
              }
              rules={
                mode === "register"
                  ? [
                      { required: true, message: "Nhập username" },
                      {
                        pattern:
                          /^(?![.])(?!.*[.]{2})[A-Za-z0-9_.]{3,30}(?<![.])$/,
                        message:
                          "Username 3–30 ký tự, chỉ gồm chữ không dấu, số, _ hoặc . (không bắt đầu/kết thúc bằng dấu chấm)",
                      },
                    ]
                  : [{ required: true, message: "Nhập username" }]
              }
            >
              <Input
                autoComplete="username"
                autoCapitalize="none"
                spellCheck={false}
                placeholder="Username"
              />
            </Form.Item>
            {mode === "register" && (
              <Form.Item
                name="name"
                label={
                  <span className="text-xs text-ink/70">Tên hiển thị</span>
                }
                rules={[{ required: true, message: "Nhập tên" }]}
              >
                <Input autoComplete="name" placeholder="Tên hiển thị" />
              </Form.Item>
            )}
            <Form.Item
              name="password"
              label={<span className="text-xs text-ink/70">Mật khẩu</span>}
              rules={[
                { required: true, message: "Nhập mật khẩu" },
                ...(mode === "register"
                  ? [{ min: 8, message: "Mật khẩu tối thiểu 8 ký tự" }]
                  : []),
              ]}
            >
              <Input.Password
                autoComplete={
                  mode === "login" ? "current-password" : "new-password"
                }
                placeholder="Mật khẩu"
              />
            </Form.Item>
            {mode === "register" && (
              <Form.Item
                name="confirm_password"
                label={
                  <span className="text-xs text-ink/70">Xác nhận mật khẩu</span>
                }
                dependencies={["password"]}
                rules={[
                  { required: true, message: "Nhập lại mật khẩu" },
                  ({ getFieldValue }) => ({
                    validator: (_, v) =>
                      !v || getFieldValue("password") === v
                        ? Promise.resolve()
                        : Promise.reject(
                            new Error("Mật khẩu xác nhận không khớp"),
                          ),
                  }),
                ]}
              >
                <Input.Password
                  autoComplete="new-password"
                  placeholder="Nhập lại mật khẩu"
                />
              </Form.Item>
            )}
            <Button
              type="primary"
              htmlType="submit"
              block
              size="large"
              className="!h-14 !text-base"
              loading={l.isLoading || r.isLoading}
            >
              {mode === "login" ? "Đăng nhập" : "Tạo tài khoản"}
            </Button>
          </Form>
        </div>
      </main>
    </div>
  );
}
