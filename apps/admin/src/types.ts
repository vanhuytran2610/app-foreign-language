import type { Language, Step } from '@polyglot/shared'

export interface Flag {
  id: number; lesson_id: number | null; resource_id: number | null; step_id: string | null; source: string; rule: string
  severity: 'info' | 'warn' | 'error'; message: string; detail: Record<string, unknown>; status: string; created_at: string
  lesson_title?: string; course_title?: string; course_id?: number
}
export interface AdminResource {
  id: number; lesson_id: number; kind: string; url: string; title: string; source_domain: string; video_id: string | null
  summary_vi: string; excerpt: string; vocab_hits: string[]; coverage: number | null; status: string; link_status: string; created_at: string
  lesson_title?: string; course_title?: string
}
export interface AdminCourse {
  id: number; slug: string; title: string; status: string; language: Language; domain: { code: string; name: string }
  lessons: Record<string, number>; open_flags: number; learners: number
}
export interface AdminLessonRow { id: number; position: number; title: string; status: string; steps: number; created_by_ai: boolean; open_flags: number; updated_at: string }
export interface AdminCourseDetail extends Omit<AdminCourse, 'lessons' | 'open_flags' | 'learners'> {
  description: string; levels: { id: number; position: number; name: string; goal: string; lessons: AdminLessonRow[] }[]
}
export interface AdminLesson {
  id: number; title: string; objectives_vi: string; est_minutes: number; status: string; version: number; content: { steps: Step[] }
  created_by_ai: boolean; updated_at: string; course: { id: number; title: string }; level: { id: number; position: number; name: string }
  language: Language; flags: Flag[]; resources: AdminResource[]
}
export interface Job {
  id: number; status: string; stage: string; total: number; done: number; failed: number; flag_count: number; error: string
  params: { level_id: number; count: number; hint: string; course_id: number }; result: { outline?: { title: string }[]; errors?: string[] }
  created_at: string; lessons?: { id: number; title: string; status: string }[]
}
export interface AdminUserRow { id: number; name: string; username: string; avatar_url: string | null; role: string; created_at: string; last_active_at: string | null; week_xp: number; week_minutes: number }
export interface SkillPlat { attempts: number; correct: number; graded: number; seconds: number; learners: number; accuracy: number | null }
export interface Overview {
  learners: number; lessons_published: number; lessons_in_review: number; open_flags: number; new_feedback: number
  platform: { week_start: string; active_learners: { this_week: number; last_week: number }; skills: { skill: import('@polyglot/shared').Skill; this_week: SkillPlat; last_week: SkillPlat }[] }
}
