import { api } from './api'
import { preloadPage } from './pages/loaders'

/** Tải trước chunk trang và dữ liệu của nó khi người dùng rê chuột / chạm vào liên kết, để bấm vào là hiện ngay. */
export function usePrefetchRoute() {
  const courses = api.usePrefetch('courses')
  const progress = api.usePrefetch('progress')
  const course = api.usePrefetch('course')
  const lesson = api.usePrefetch('lesson')
  return (path: string) => {
    preloadPage(path)
    if (path === '/' || path.startsWith('/courses')) courses(undefined, { ifOlderThan: 60 })
    if (path === '/' || path.startsWith('/progress')) progress(undefined, { ifOlderThan: 60 })
    const c = path.match(/^\/courses\/([^/]+)$/)
    if (c) course(c[1], { ifOlderThan: 60 })
    const l = path.match(/^\/lesson\/(\d+)$/)
    if (l) lesson(Number(l[1]), { ifOlderThan: 20 })
  }
}
