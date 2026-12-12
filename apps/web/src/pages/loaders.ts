/** Mỗi trang là một chunk JS riêng: dùng chung cho React.lazy và tải trước khi rê chuột / chạm vào liên kết. */
export const pages = {
  home: () => import('./Home'),
  courses: () => import('./Courses'),
  course: () => import('./Course'),
  lesson: () => import('./Lesson'),
  progress: () => import('./Progress'),
  feedback: () => import('./Feedback'),
  profile: () => import('./Profile'),
}

const byPath: [RegExp, () => Promise<unknown>][] = [
  [/^\/$/, pages.home],
  [/^\/courses\/[^/]+$/, pages.course],
  [/^\/courses\/?$/, pages.courses],
  [/^\/lesson\//, pages.lesson],
  [/^\/progress/, pages.progress],
  [/^\/feedback/, pages.feedback],
  [/^\/profile/, pages.profile],
]

export function preloadPage(path: string) {
  byPath.find(([re]) => re.test(path))?.[1]().catch(() => {})
}
