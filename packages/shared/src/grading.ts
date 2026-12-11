import type { Step } from './types'

/** Giống app/content/grading.py: bỏ dấu thanh pinyin, dấu câu, khoảng trắng, chữ hoa. */
export function normalize(text: string): string {
  return (text ?? '')
    .normalize('NFD')
    .replace(/\p{Mn}/gu, '')
    .normalize('NFC')
    .replace(/[\s\u3000，。、！？；：,.!?;:'"“”‘’()（）-]+/g, '')
    .toLowerCase()
}

/** Chấm tức thì trên trình duyệt để phản hồi ngay; server chấm lại khi lưu. */
export function gradeLocal(step: Step, answer: unknown): boolean | null {
  switch (step.type) {
    case 'vocab_card':
    case 'grammar_card':
    case 'pron_word':
    case 'pron_sentence':
      return null
    case 'dictation': {
      const t = normalize(String(answer ?? ''))
      return !!t && step.answers.some((a) => normalize(a) === t)
    }
    case 'arrange':
      return Array.isArray(answer) && answer.length === step.answer.length && answer.every((v, i) => v === step.answer[i])
    case 'match_pairs':
      return Number((answer as { mistakes?: number })?.mistakes ?? 0) === 0
    case 'listen_dialogue':
    case 'real_world':
      return Array.isArray(answer) && step.questions.every((q, i) => answer[i] === q.answer)
    case 'convo_choice':
      return Array.isArray(answer) && step.turns.every((t, i) => answer[i] === t.answer)
    default:
      return Number(answer) === step.answer
  }
}
