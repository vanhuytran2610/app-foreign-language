import { VolumeHighIcon } from '@hugeicons/core-free-icons'
import { Icon, speak } from '@polyglot/shared'
import type { ReactNode } from 'react'

export interface StepCtx {
  lessonId: number
  lang: string // speech_lang, ví dụ zh-CN
  tts: boolean
  reading: string // none | pinyin | romaja
  answered: boolean
  onAnswer: (answer: unknown, opts?: { correct?: boolean | null; skipPost?: boolean }) => void
}

export function say(ctx: StepCtx, text: string) {
  return speak({ text, lang: ctx.lang, lessonId: ctx.lessonId, tts: ctx.tts })
}

export function SpeakBtn({ ctx, text, big }: { ctx: StepCtx; text: string; big?: boolean }) {
  return (
    <button type="button" aria-label="Nghe" onClick={() => say(ctx, text)}
      className={`inline-grid shrink-0 place-items-center rounded-full bg-brand-soft text-brand transition hover:bg-brand hover:text-white ${big ? 'h-16 w-16' : 'h-9 w-9'}`}>
      <Icon icon={VolumeHighIcon} size={big ? 30 : 18} />
    </button>
  )
}

export function Prompt({ children, sub }: { children: ReactNode; sub?: ReactNode }) {
  return (
    <div className="mb-5">
      <h2 className="text-lg font-semibold">{children}</h2>
      {sub && <p className="text-sm text-slate-500">{sub}</p>}
    </div>
  )
}

/** Danh sách lựa chọn: tự tô xanh/đỏ sau khi trả lời. */
export function Choices({ options, answer, picked, onPick, disabled, target }: {
  options: string[]; answer: number; picked: number | null; onPick: (i: number) => void; disabled?: boolean; target?: boolean
}) {
  return (
    <div className="grid grid-cols-1 gap-2">
      {options.map((o, i) => {
        const done = picked !== null
        const cls = done && i === answer ? 'opt-ok' : done && i === picked ? 'opt-bad' : ''
        return (
          <button key={i} type="button" disabled={done || disabled} onClick={() => onPick(i)} className={`opt ${cls} ${target ? 'target text-lg' : ''}`}>
            {o}
          </button>
        )
      })}
    </div>
  )
}

export function Reading({ text }: { text?: string }) {
  return text ? <div className="text-sm text-slate-500">{text}</div> : null
}
