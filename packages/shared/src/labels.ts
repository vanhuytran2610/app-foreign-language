import type { Skill, StepType } from './types'

export const SKILL_LABEL: Record<Skill, string> = {
  vocab: 'Từ vựng', grammar: 'Ngữ pháp', conversation: 'Hội thoại', real_world: 'Tài liệu thực tế', pronunciation: 'Phát âm',
}
export const SKILL_COLOR: Record<Skill, string> = {
  vocab: '#2b59ff', grammar: '#8e4ec6', conversation: '#12a594', real_world: '#f76b15', pronunciation: '#e5484d',
}
export const STEP_LABEL: Record<StepType, string> = {
  vocab_card: 'Thẻ từ vựng', match_pairs: 'Ghép cặp', image_choice: 'Nhìn hình chọn từ', listen_choose: 'Nghe và chọn',
  dictation: 'Nghe và viết', tone_pick: 'Phân biệt âm', pron_word: 'Phát âm từ', pron_sentence: 'Phát âm câu',
  grammar_card: 'Thẻ ngữ pháp', fill_blank: 'Điền chỗ trống', arrange: 'Sắp xếp câu', listen_dialogue: 'Nghe tình huống',
  situation_choice: 'Chọn câu theo tình huống', convo_choice: 'Hội thoại tình huống', real_world: 'Tài liệu thực tế',
}
export const FEEDBACK_TYPE: Record<string, string> = { content_error: 'Lỗi nội dung', feature: 'Đề xuất tính năng', bug: 'Lỗi kỹ thuật', other: 'Khác' }
export const FEEDBACK_STATUS: Record<string, { label: string; color: string }> = {
  new: { label: 'Mới', color: 'blue' }, in_progress: { label: 'Đang xử lý', color: 'gold' },
  resolved: { label: 'Đã xử lý', color: 'green' }, wont_fix: { label: 'Không xử lý', color: 'default' },
}

export function pct(n: number | null | undefined): string {
  return n == null ? '—' : `${Math.round(n * 100)}%`
}

/** Thay đổi so với tuần trước, dạng "+12%" / "−5" / "mới". */
export function delta(now: number, before: number, asPercent = true): { text: string; up: boolean | null } {
  if (!before && !now) return { text: '0', up: null }
  if (!before) return { text: 'mới', up: true }
  const d = asPercent ? Math.round(((now - before) / before) * 100) : Math.round(now - before)
  return { text: `${d > 0 ? '+' : d < 0 ? '−' : ''}${Math.abs(d)}${asPercent ? '%' : ''}`, up: d === 0 ? null : d > 0 }
}

export function fmtDate(s: string | null | undefined, withTime = false): string {
  if (!s) return '—'
  const d = new Date(s)
  return withTime ? d.toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' }) : d.toLocaleDateString('vi-VN')
}
