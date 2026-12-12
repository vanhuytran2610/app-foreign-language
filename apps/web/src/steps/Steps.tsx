import { gradeLocal, type Question, type Resource, type Step } from '@polyglot/shared'
import { Button, Input } from 'antd'
import { useMemo, useState } from 'react'
import { Choices, Prompt, Reading, SpeakBtn, say, type StepCtx } from './common'
import { Pronounce } from './Pronounce'

type S<T extends Step['type']> = Extract<Step, { type: T }>

function shuffle<T>(arr: T[], seed: string): T[] {
  let h = [...seed].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7)
  const out = [...arr]
  for (let i = out.length - 1; i > 0; i--) {
    h = (h * 1103515245 + 12345) >>> 0
    const j = h % (i + 1);
    [out[i], out[j]] = [out[j], out[i]]
  }
  return out
}

function SingleChoice({ step, ctx, children, target }: { step: { id: string; options: string[]; answer: number } & Step; ctx: StepCtx; children: React.ReactNode; target?: boolean }) {
  const [picked, setPicked] = useState<number | null>(null)
  return (
    <div>
      {children}
      <Choices options={step.options} answer={step.answer} picked={picked} target={target}
        onPick={(i) => { setPicked(i); ctx.onAnswer(i, { correct: gradeLocal(step, i) }) }} />
    </div>
  )
}

function VocabCard({ step, ctx }: { step: S<'vocab_card'>; ctx: StepCtx }) {
  return (
    <div>
      <Prompt>Từ mới</Prompt>
      <div className="card p-6 text-center">
        <div className="target text-5xl font-semibold">{step.term}</div>
        <div className="mt-2 text-slate-500">{step.reading}</div>
        <div className="mt-3 flex justify-center gap-2"><SpeakBtn ctx={ctx} text={step.term} /></div>
        <div className="mt-4 text-xl font-semibold">{step.meaning_vi}</div>
        {step.pos && <div className="text-xs text-slate-400">{step.pos}</div>}
      </div>
      {step.example && (
        <div className="card mt-3 flex items-start gap-3 p-4">
          <SpeakBtn ctx={ctx} text={step.example.text} />
          <div><div className="target text-lg">{step.example.text}</div><Reading text={step.example.reading} /><div className="text-sm text-slate-600">{step.example.vi}</div></div>
        </div>
      )}
      {!ctx.answered && <Button type="primary" block className="mt-5" onClick={() => ctx.onAnswer(null, { correct: null })}>Đã nhớ</Button>}
    </div>
  )
}

function GrammarCard({ step, ctx }: { step: S<'grammar_card'>; ctx: StepCtx }) {
  return (
    <div>
      <Prompt>Ngữ pháp</Prompt>
      <div className="card p-5">
        <div className="target text-2xl font-semibold text-brand">{step.pattern}</div>
        <Reading text={step.reading} />
        <p className="mt-2">{step.usage_vi}</p>
        <div className="mt-4 space-y-3">
          {step.examples.map((e, i) => (
            <div key={i} className="flex items-start gap-3 rounded-2xl bg-surface p-3">
              <SpeakBtn ctx={ctx} text={e.text} />
              <div><div className="target text-lg">{e.text}</div><Reading text={e.reading} /><div className="text-sm text-slate-600">{e.vi}</div></div>
            </div>
          ))}
        </div>
        {step.note_vi && <p className="mt-3 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">💡 {step.note_vi}</p>}
      </div>
      {!ctx.answered && <Button type="primary" block className="mt-5" onClick={() => ctx.onAnswer(null, { correct: null })}>Đã hiểu</Button>}
    </div>
  )
}

function MatchPairs({ step, ctx }: { step: S<'match_pairs'>; ctx: StepCtx }) {
  const rights = useMemo(() => shuffle(step.pairs.map((p) => p.right), step.id), [step])
  const [left, setLeft] = useState<number | null>(null)
  const [done, setDone] = useState<Set<number>>(new Set())
  const [wrong, setWrong] = useState<string | null>(null)
  const [mistakes, setMistakes] = useState(0)
  function pickRight(r: string) {
    if (left === null) return
    if (step.pairs[left].right === r) {
      const nd = new Set(done).add(left)
      setDone(nd)
      setLeft(null)
      if (nd.size === step.pairs.length) ctx.onAnswer({ mistakes }, { correct: mistakes === 0 })
    } else {
      setMistakes((m) => m + 1)
      setWrong(r)
      setTimeout(() => setWrong(null), 500)
    }
  }
  const doneRights = new Set([...done].map((i) => step.pairs[i].right))
  return (
    <div>
      <Prompt sub="Chọn một từ bên trái rồi chọn nghĩa đúng bên phải.">Ghép cặp</Prompt>
      <div className="grid grid-cols-2 gap-3">
        <div className="grid grid-cols-1 gap-2">
          {step.pairs.map((p, i) => (
            <button key={i} type="button" disabled={done.has(i)} onClick={() => setLeft(i)}
              className={`opt target text-center ${done.has(i) ? 'opt-ok opacity-60' : left === i ? 'opt-sel' : ''}`}>{p.left}</button>
          ))}
        </div>
        <div className="grid grid-cols-1 gap-2">
          {rights.map((r) => (
            <button key={r} type="button" disabled={doneRights.has(r)} onClick={() => pickRight(r)}
              className={`opt text-center ${doneRights.has(r) ? 'opt-ok opacity-60' : wrong === r ? 'opt-bad' : ''}`}>{r}</button>
          ))}
        </div>
      </div>
      {mistakes > 0 && <div className="mt-2 text-xs text-slate-500">Số lần ghép sai: {mistakes}</div>}
    </div>
  )
}

function Dictation({ step, ctx }: { step: S<'dictation'>; ctx: StepCtx }) {
  const [val, setVal] = useState('')
  const [res, setRes] = useState<boolean | null>(null)
  return (
    <div>
      <Prompt sub={step.hint_vi}>Nghe và viết lại</Prompt>
      <div className="mb-4 flex justify-center gap-3"><SpeakBtn ctx={ctx} text={step.audio_text} big /></div>
      <Input size="large" className="target border-gray-600" value={val} disabled={res !== null} onChange={(e) => setVal(e.target.value)} placeholder="Gõ những gì bạn nghe được"
        onPressEnter={() => val.trim() && check()} />
      {res === null ? <Button type="primary" block className="mt-3" disabled={!val.trim()} onClick={check}>Kiểm tra</Button>
        : <div className={`mt-3 rounded-lg p-3 ${res ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>Đáp án: <span className="target font-semibold">{step.display}</span></div>}
    </div>
  )
  function check() {
    const ok = gradeLocal(step, val)
    setRes(!!ok)
    ctx.onAnswer(val, { correct: ok })
  }
}

function Arrange({ step, ctx }: { step: S<'arrange'>; ctx: StepCtx }) {
  const order = useMemo(() => shuffle(step.tokens.map((_, i) => i), step.id + 'x'), [step])
  const [picked, setPicked] = useState<number[]>([])
  const [res, setRes] = useState<boolean | null>(null)
  const joiner = step.joiner ?? ''
  return (
    <div>
      <Prompt sub={step.vi}>Sắp xếp thành câu đúng</Prompt>
      <div className="card mb-4 flex min-h-16 flex-wrap items-center gap-2 p-3">
        {picked.map((i, k) => (
          <button key={k} type="button" disabled={res !== null} onClick={() => setPicked(picked.filter((_, x) => x !== k))}
            className="target rounded-full border border-brand bg-brand-soft px-4 py-2 text-lg">{step.tokens[i]}</button>
        ))}
        {!picked.length && <span className="text-sm text-slate-400">Chạm vào các từ bên dưới</span>}
      </div>
      <div className="flex flex-wrap gap-2">
        {order.map((i) => (
          <button key={i} type="button" disabled={picked.includes(i) || res !== null} onClick={() => setPicked([...picked, i])}
            className="target rounded-full border border-transparent bg-white px-4 py-2 text-lg shadow-sm disabled:opacity-30">{step.tokens[i]}</button>
        ))}
      </div>
      {res === null ? <Button type="primary" block className="mt-5" disabled={picked.length !== step.tokens.length}
        onClick={() => { const ok = !!gradeLocal(step, picked); setRes(ok); ctx.onAnswer(picked, { correct: ok }) }}>Kiểm tra</Button>
        : <div className={`mt-4 rounded-lg p-3 ${res ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>
            Câu đúng: <span className="target font-semibold">{step.answer.map((i) => step.tokens[i]).join(joiner)}</span>
            <SpeakBtn ctx={ctx} text={step.answer.map((i) => step.tokens[i]).join(joiner)} />
          </div>}
    </div>
  )
}

function Questions({ qs, ctx, onDone }: { qs: Question[]; ctx: StepCtx; onDone: (answers: number[]) => void }) {
  const [ans, setAns] = useState<(number | null)[]>(qs.map(() => null))
  return (
    <div className="space-y-4">
      {qs.map((q, qi) => (
        <div key={qi}>
          <div className="mb-2 font-medium">{qi + 1}. {q.q}</div>
          <Choices options={q.options} answer={q.answer} picked={ans[qi]} disabled={ctx.answered}
            onPick={(i) => {
              const next = ans.map((v, k) => (k === qi ? i : v))
              setAns(next)
              if (next.every((v) => v !== null)) onDone(next as number[])
            }} />
        </div>
      ))}
    </div>
  )
}

function ListenDialogue({ step, ctx }: { step: S<'listen_dialogue'>; ctx: StepCtx }) {
  const [show, setShow] = useState(false)
  async function playAll() {
    for (const l of step.lines) {
      await say(ctx, l.text)
      await new Promise((r) => setTimeout(r, 900 + l.text.length * 120))
    }
  }
  return (
    <div>
      <Prompt sub="Nghe đoạn hội thoại rồi trả lời câu hỏi. Có thể bật lời thoại nếu cần.">{step.title}</Prompt>
      <div className="mb-4 flex items-center gap-3">
        <Button type="primary" onClick={playAll}>▶ Nghe cả đoạn</Button>
        <Button onClick={() => setShow(!show)}>{show || ctx.answered ? 'Ẩn lời thoại' : 'Hiện lời thoại'}</Button>
      </div>
      {(show || ctx.answered) && (
        <div className="card mb-4 space-y-2 p-3">
          {step.lines.map((l, i) => (
            <div key={i} className="flex items-start gap-2">
              <SpeakBtn ctx={ctx} text={l.text} />
              <div><span className="text-xs font-semibold text-slate-500">{l.speaker}</span><div className="target">{l.text}</div><Reading text={l.reading} /><div className="text-sm text-slate-500">{l.vi}</div></div>
            </div>
          ))}
        </div>
      )}
      <Questions qs={step.questions} ctx={ctx} onDone={(a) => ctx.onAnswer(a, { correct: gradeLocal(step, a) })} />
    </div>
  )
}

function ConvoChoice({ step, ctx }: { step: S<'convo_choice'>; ctx: StepCtx }) {
  const [turn, setTurn] = useState(0)
  const [answers, setAnswers] = useState<number[]>([])
  const [picked, setPicked] = useState<number | null>(null)
  const t = step.turns[turn]
  function pick(i: number) {
    setPicked(i)
    const next = [...answers, i]
    setAnswers(next)
    if (next.length === step.turns.length) {
      const right = next.filter((v, k) => v === step.turns[k].answer).length
      ctx.onAnswer(next, { correct: right === step.turns.length })
    }
  }
  return (
    <div>
      <Prompt sub={step.role_vi}>{step.title}</Prompt>
      <div className="space-y-3">
        {step.turns.slice(0, turn + 1).map((tn, k) => (
          <div key={k} className="space-y-2">
            <div className="flex max-w-[85%] items-start gap-2 rounded-3xl rounded-tl-md bg-surface p-3">
              <SpeakBtn ctx={ctx} text={tn.partner.text} />
              <div><div className="text-xs text-slate-500">{tn.partner.speaker}</div><div className="target">{tn.partner.text}</div><Reading text={tn.partner.reading} /><div className="text-xs text-slate-500">{tn.partner.vi}</div></div>
            </div>
            {k < answers.length && (
              <div className={`target ml-auto max-w-[85%] rounded-2xl rounded-tr-sm p-3 text-right ${answers[k] === tn.answer ? 'bg-emerald-100' : 'bg-rose-100'}`}>
                {tn.options[answers[k]]}
                {answers[k] !== tn.answer && <div className="mt-1 text-xs text-slate-600">Nên nói: {tn.options[tn.answer]}</div>}
                {tn.why_vi && <div className="mt-1 text-xs text-slate-500">{tn.why_vi}</div>}
              </div>
            )}
          </div>
        ))}
      </div>
      {answers.length <= turn && t && (
        <div className="mt-4"><Choices options={t.options} answer={t.answer} picked={null} onPick={pick} target /></div>
      )}
      {picked !== null && answers.length < step.turns.length && (
        <Button className="mt-4" block onClick={() => { setPicked(null); setTurn(turn + 1) }}>Lượt tiếp theo</Button>
      )}
      {answers.length === step.turns.length && (
        <div className="mt-3 text-sm text-slate-600">Đúng {answers.filter((v, k) => v === step.turns[k].answer).length}/{step.turns.length} lượt</div>
      )}
    </div>
  )
}

export function ResourceCard({ r }: { r: Resource }) {
  return (
    <div className="card overflow-hidden">
      {r.kind === 'video' && r.video_id && (
        <div className="aspect-video bg-black">
          <iframe className="h-full w-full" title={r.title} allow="encrypted-media; picture-in-picture" allowFullScreen
            src={`https://www.youtube-nocookie.com/embed/${r.video_id}?rel=0${r.start_s ? `&start=${r.start_s}` : ''}${r.end_s ? `&end=${r.end_s}` : ''}`} />
        </div>
      )}
      <div className="p-4">
        <div className="text-xs uppercase text-slate-400">{r.kind === 'video' ? 'Video' : 'Bài đọc'} · {r.source_domain}</div>
        <a href={r.url} target="_blank" rel="noopener noreferrer" className="font-semibold text-brand">{r.title || r.url}</a>
        {r.summary_vi && <p className="mt-1 text-sm text-slate-600">{r.summary_vi}</p>}
        {r.excerpt && <blockquote className="target mt-2 border-l-4 border-slate-200 pl-3 text-slate-700">{r.excerpt}</blockquote>}
        {!!r.vocab_hits.length && <div className="mt-2 text-xs text-slate-500">Từ của bài xuất hiện: <span className="target">{r.vocab_hits.join(', ')}</span></div>}
      </div>
    </div>
  )
}

function RealWorld({ step, ctx, resources }: { step: S<'real_world'>; ctx: StepCtx; resources: Resource[] }) {
  const rid = Number(step.id.replace(/^rw/, ''))
  const r = resources.find((x) => x.id === rid) ?? resources[0]
  return (
    <div>
      <Prompt sub={step.intro_vi}>Tài liệu thực tế</Prompt>
      {r && <div className="mb-4"><ResourceCard r={r} /></div>}
      <Questions qs={step.questions} ctx={ctx} onDone={(a) => ctx.onAnswer(a, { correct: gradeLocal(step, a) })} />
    </div>
  )
}

export function StepView({ step, ctx, resources }: { step: Step; ctx: StepCtx; resources: Resource[] }) {
  switch (step.type) {
    case 'vocab_card': return <VocabCard step={step} ctx={ctx} />
    case 'grammar_card': return <GrammarCard step={step} ctx={ctx} />
    case 'match_pairs': return <MatchPairs step={step} ctx={ctx} />
    case 'dictation': return <Dictation step={step} ctx={ctx} />
    case 'arrange': return <Arrange step={step} ctx={ctx} />
    case 'listen_dialogue': return <ListenDialogue step={step} ctx={ctx} />
    case 'convo_choice': return <ConvoChoice step={step} ctx={ctx} />
    case 'real_world': return <RealWorld step={step} ctx={ctx} resources={resources} />
    case 'pron_word':
    case 'pron_sentence': return <Pronounce step={step} ctx={ctx} />
    case 'listen_choose':
      return <SingleChoice step={step} ctx={ctx}><Prompt sub="Bấm loa để nghe lại.">Nghe và chọn nghĩa đúng</Prompt><AutoPlay ctx={ctx} text={step.audio_text} /></SingleChoice>
    case 'tone_pick':
      return <SingleChoice step={step} ctx={ctx} target><Prompt sub={step.hint_vi}>Nghe và chọn cách đọc đúng</Prompt>
        <div className="mb-4 flex items-center justify-center gap-4"><SpeakBtn ctx={ctx} text={step.audio_text} big /><span className="target text-4xl">{step.display.length <= 6 ? step.display : ''}</span></div>
        {step.display.length > 6 && <p className="mb-3 text-center text-slate-500">{step.display}</p>}</SingleChoice>
    case 'fill_blank':
      return <SingleChoice step={step} ctx={ctx} target><Prompt sub={step.vi}>Điền vào chỗ trống</Prompt>
        <div className="target card mb-4 p-4 text-center text-2xl">{step.before} <span className="inline-block min-w-12 border-b-2 border-brand">&nbsp;</span> {step.after}</div></SingleChoice>
    case 'situation_choice':
      return <SingleChoice step={step} ctx={ctx} target><Prompt>Chọn câu phù hợp</Prompt><div className="card mb-4 bg-amber-50 p-4">{step.prompt_vi}</div>
        {ctx.answered && step.explain_vi && <p className="mb-3 text-sm text-slate-600">{step.explain_vi}</p>}</SingleChoice>
    case 'image_choice':
      return <SingleChoice step={step} ctx={ctx} target><Prompt>{step.prompt_vi}</Prompt><img src={step.image_url} alt="" className="mx-auto mb-4 max-h-48 rounded-xl" /></SingleChoice>
  }
}

function AutoPlay({ ctx, text }: { ctx: StepCtx; text: string }) {
  return <div className="mb-5 flex justify-center gap-3"><SpeakBtn ctx={ctx} text={text} big /></div>
}
