import type { BaseQueryFn } from '@reduxjs/toolkit/query'
import axios, { type AxiosError, type AxiosRequestConfig, type InternalAxiosRequestConfig } from 'axios'

/**
 * Mọi request đi qua axios.
 * - Access token / refresh token là JWT trong cookie httpOnly (JS không đọc được → an toàn trước XSS).
 * - Header X-Requested-With: chống CSRF. Header X-Client: web | admin để server dùng đúng cặp cookie/quyền.
 * - Gặp 401 → tự gọi /auth/refresh một lần (dùng chung cho các request song song) rồi gửi lại request.
 */
export const http = axios.create({
  baseURL: '/api',
  withCredentials: true,
  headers: { 'X-Requested-With': 'XMLHttpRequest' },
  timeout: 30_000,
})

let currentClient: 'web' | 'admin' = 'web'

/** Chọn cặp token: web học (mặc định) hoặc web quản trị. Gắn vào mọi request qua interceptor. */
export function setClient(client: 'web' | 'admin') {
  currentClient = client
}

http.interceptors.request.use((cfg) => {
  cfg.headers.set('X-Client', currentClient)
  return cfg
})

const NO_REFRESH = ['/auth/login', '/auth/register', '/auth/refresh', '/auth/logout']
let refreshing: Promise<boolean> | null = null

function refreshOnce(): Promise<boolean> {
  refreshing ??= http.post('/auth/refresh', null, { _noRetry: true } as AxiosRequestConfig)
    .then(() => true, () => false)
    .finally(() => setTimeout(() => (refreshing = null), 0))
  return refreshing
}

http.interceptors.response.use(undefined, async (error: AxiosError) => {
  const cfg = error.config as (InternalAxiosRequestConfig & { _retried?: boolean; _noRetry?: boolean }) | undefined
  if (error.response?.status !== 401 || !cfg || cfg._retried || cfg._noRetry || NO_REFRESH.some((u) => cfg.url?.startsWith(u))) {
    throw error
  }
  cfg._retried = true
  if (await refreshOnce()) return http.request(cfg)
  throw error
})

export type ApiError = { status: number; message: string; errors?: string[] }

export function toApiError(e: unknown): ApiError {
  const err = e as AxiosError<{ detail?: unknown; errors?: { field: string; message: string }[] }>
  const status = err.response?.status ?? 0
  const detail = err.response?.data?.detail
  if (!err.response) return { status, message: 'Không kết nối được máy chủ' }
  if (typeof detail === 'string') {
    const fieldErrors = err.response.data?.errors?.map((x) => `${x.field}: ${x.message}`)
    return { status, message: detail, errors: fieldErrors }
  }
  if (detail && typeof detail === 'object' && 'message' in detail) {
    const d = detail as { message: string; errors?: string[] }
    return { status, message: d.message, errors: d.errors }
  }
  return { status, message: `Lỗi ${status}` }
}

type Args = { url: string; method?: AxiosRequestConfig['method']; data?: unknown; params?: unknown }

/** Base query cho RTK Query dùng axios. */
export const axiosBaseQuery = (): BaseQueryFn<Args | string, unknown, ApiError> => async (args) => {
  const a = typeof args === 'string' ? { url: args } : args
  try {
    const res = await http.request({ url: a.url, method: a.method ?? 'GET', data: a.data, params: a.params })
    return { data: res.data }
  } catch (e) {
    return { error: toApiError(e) }
  }
}

export function errorText(e: unknown): string {
  if (e && typeof e === 'object' && 'message' in e) return String((e as ApiError).message)
  return 'Đã có lỗi xảy ra'
}
