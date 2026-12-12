export type Skill = 'vocab' | 'grammar' | 'conversation' | 'real_world' | 'pronunciation'

export interface Language { code: string; name: string; native_name: string; reading_system: string; speech_lang: string; color: string }
export interface User { id: number; username: string; name: string; role: 'user' | 'admin'; avatar_url: string | null; daily_goal_min: number; created_at: string }

export interface CourseSummary {
  id: number; slug: string; title: string; description: string; language: Language; domain: { code: string; name: string }
  lessons_total: number; lessons_completed: number; enrolled: boolean; current_lesson_id: number | null; last_seen_at: string | null
}
export interface LessonBrief { id: number; position: number; title: string; objectives_vi: string; est_minutes: number; status: 'new' | 'in_progress' | 'completed'; best_score: number | null }
export interface CourseDetail extends Omit<CourseSummary, 'lessons_total' | 'lessons_completed' | 'enrolled' | 'current_lesson_id' | 'last_seen_at'> {
  levels: { id: number; position: number; name: string; goal: string; lessons: LessonBrief[] }[]
  next_lesson_id: number | null
}

export interface Example { text: string; reading?: string; vi: string }
export interface Question { q: string; options: string[]; answer: number }
export interface Line { speaker: string; text: string; reading?: string; vi: string }

export type Step =
  | { id: string; type: 'vocab_card'; term: string; reading?: string; meaning_vi: string; pos?: string; example?: Example }
  | { id: string; type: 'match_pairs'; pairs: { left: string; right: string }[] }
  | { id: string; type: 'image_choice'; image_url: string; prompt_vi: string; options: string[]; answer: number }
  | { id: string; type: 'listen_choose'; audio_text: string; options: string[]; answer: number }
  | { id: string; type: 'dictation'; audio_text: string; answers: string[]; display: string; hint_vi?: string }
  | { id: string; type: 'tone_pick'; display: string; audio_text: string; options: string[]; answer: number; hint_vi?: string }
  | { id: string; type: 'pron_word'; text: string; reading?: string; vi: string }
  | { id: string; type: 'pron_sentence'; text: string; reading?: string; vi: string }
  | { id: string; type: 'grammar_card'; pattern: string; reading?: string; usage_vi: string; examples: Example[]; note_vi?: string }
  | { id: string; type: 'fill_blank'; before?: string; after?: string; vi: string; options: string[]; answer: number }
  | { id: string; type: 'arrange'; vi: string; tokens: string[]; answer: number[]; joiner?: string }
  | { id: string; type: 'listen_dialogue'; title: string; lines: Line[]; questions: Question[] }
  | { id: string; type: 'situation_choice'; prompt_vi: string; options: string[]; answer: number; explain_vi?: string }
  | { id: string; type: 'convo_choice'; title: string; role_vi?: string; turns: { partner: Line; options: string[]; answer: number; why_vi?: string }[] }
  | { id: string; type: 'real_world'; intro_vi?: string; questions: Question[] }

export type StepType = Step['type']

export interface Resource {
  id: number; kind: 'article' | 'video' | 'link'; url: string; title: string; source_domain: string; video_id: string | null
  start_s: number | null; end_s: number | null; summary_vi: string; excerpt: string; vocab_hits: string[]
}

export interface LessonFull {
  id: number; title: string; objectives_vi: string; est_minutes: number; status: string; version: number
  content: { steps: Step[] }; course: { id: number; slug: string; title: string }; level: { position: number; name: string }
  language: Language; tts_enabled: boolean; next_lesson_id: number | null; resources: Resource[]
}

export interface SkillAgg { attempts: number; correct: number; graded: number; seconds: number; xp: number; new_items: number; accuracy: number | null }
export interface Weekly {
  week_start: string; today: string; streak: number
  skills: { skill: Skill; this_week: SkillAgg; last_week: SkillAgg }[]
  totals: { this_week: SkillAgg & { minutes: number }; last_week: SkillAgg & { minutes: number } }
  days: { day: string; minutes: number; last_week_minutes: number; future: boolean }[]
}
export interface CourseProgress { course_id: number; slug: string; title: string; language: Language; total: number; completed: number; current_lesson_id: number | null; last_seen_at: string }
export interface WeakPoint { kind: 'step_type' | 'pronunciation'; type?: string; text?: string; label: string; attempts: number; accuracy?: number; score?: number }
export interface Progress { weekly: Weekly; courses: CourseProgress[]; weak_points: WeakPoint[]; daily_goal_min: number }

export interface Feedback {
  id: number; type: 'content_error' | 'feature' | 'bug' | 'other'; rating: number | null; message: string; course_id: number | null
  lesson_id: number | null; step_id: string | null; page: string; status: 'new' | 'in_progress' | 'resolved' | 'wont_fix'; reply: string
  created_at: string; updated_at: string; user?: { id: number; name: string; username: string }
  read_at?: string | null // chỉ admin thấy: null = chưa đọc
}

export interface SpeechResult {
  id: number; provider: 'azure' | 'xai' | 'mock'; overall: number; accuracy: number; fluency: number; completeness: number
  recognized: string; words: { word: string; accuracy: number; error: string }[]; feedback_vi: string; passed: boolean
}
