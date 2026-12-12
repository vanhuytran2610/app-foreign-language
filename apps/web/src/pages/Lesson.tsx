import { Cancel01Icon, CheckmarkCircle02Icon, Flag01Icon } from '@hugeicons/core-free-icons'
import { Icon, errorText, preloadTts, type Step } from '@polyglot/shared'
import { App, Button, Input, Modal, Progress, Result } from 'antd'
import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useAttemptMutation, useCompleteMutation, useLessonQuery, useSendFeedbackMutation } from '../api'
import { Sk } from '../components/Skeletons'
import type { StepCtx } from '../steps/common'
import { ResourceCard, StepView } from '../steps/Steps'

type Res = { correct: boolean | null }

export default function LessonPage() {
  const id = Number(useParams().id)
  const { data: lesson, isLoading, isError } = useLessonQuery(id)
  const [attempt] = useAttemptMutation()
  const [complete] = useCompleteMutation()
  const [i, setI] = useState(0)
  const [results, setResults] = useState<Record<string, Res>>({})
  const [finished, setFinished] = useState(false)
  const [report, setReport] = useState(false)
  const started = useRef(Date.now())
  const nav = useNavigate()
  const { message } = App.useApp()

  useEffect(() => { setI(0); setResults({}); setFinished(false) }, [id])
  useEffect(() => { started.current = Date.now() }, [i])

  const steps: Step[] = lesson?.content.steps ?? []
  const step = steps[i]
  // Tải trước audio của bước hiện tại và 2 bước kế tiếp (chỉ từ/câu chính), để bấm loa là phát ngay
  useEffect(() => {
    if (!lesson?.tts_enabled) return
    for (const s of steps.slice(i, i + 3)) {
      const text = s.type === 'vocab_card' ? s.term
        : s.type === 'listen_choose' || s.type === 'dictation' || s.type === 'tone_pick' ? s.audio_text
        : s.type === 'pron_word' || s.type === 'pron_sentence' ? s.text : ''
      if (text) preloadTts({ text, lessonId: lesson.id, tts: true })
    }
  }, [lesson, i]) // eslint-disable-line react-hooks/exhaustive-deps

  const answered = !!step && step.id in results
  const graded = Object.values(results).filter((r) => r.correct !== null)
  const score = graded.length ? graded.filter((r) => r.correct).length / graded.length : 1

  const ctx: StepCtx | null = useMemo(() => lesson && step ? {
    lessonId: lesson.id, lang: lesson.language.speech_lang, tts: lesson.tts_enabled, reading: lesson.language.reading_system, answered,
    onAnswer: (answer, opts) => {
      setResults((r) => ({ ...r, [step.id]: { correct: opts?.correct ?? null } }))
      if (!opts?.skipPost) {
        attempt({ lessonId: lesson.id, step_id: step.id, answer, duration_ms: Date.now() - started.current })
          .unwrap().catch((e) => message.warning(`Chưa lưu được kết quả: ${errorText(e)}`))
      }
    },
  } : null, [lesson, step, answered, attempt, message])

  if (isLoading) return <div className="mx-auto max-w-2xl space-y-4 p-4"><Sk className="h-12" /><Sk className="h-64" /><Sk className="h-14" /></div>
  if (isError || !lesson) return <Result status="404" title="Không mở được bài học" extra={<Link to="/courses">Về khóa học</Link>} />

  async function next() {
    if (i < steps.length - 1) return setI(i + 1)
    setFinished(true)
    await complete({ lessonId: id, score }).unwrap().catch(() => message.warning('Chưa lưu được tiến độ bài học'))
  }

  if (finished) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-10">
        <Result status="success" title="Hoàn thành bài học!" subTitle={`Đúng ${Math.round(score * 100)}% số câu có chấm điểm · ${steps.length} bước`}
          extra={[
            lesson.next_lesson_id && <Button key="n" type="primary" onClick={() => nav(`/lesson/${lesson.next_lesson_id}`)}>Bài tiếp theo</Button>,
            <Button key="c" onClick={() => nav(`/courses/${lesson.course.slug}`)}>Về lộ trình</Button>,
          ]} />
        {!!lesson.resources.length && !steps.some((s) => s.type === 'real_world') && (
          <div className="space-y-3"><h3 className="font-semibold">Đọc / xem thêm từ tài liệu thực tế</h3>{lesson.resources.map((r) => <ResourceCard key={r.id} r={r} />)}</div>
        )}
      </div>
    )
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-2xl flex-col px-4">
      <div className="sticky top-0 z-10 -mx-4 flex items-center gap-3 bg-canvas/90 px-4 py-4 backdrop-blur">
        <button type="button" aria-label="Thoát bài" onClick={() => nav(`/courses/${lesson.course.slug}`)} className="round-btn"><Icon icon={Cancel01Icon} size={20} /></button>
        <Progress className="!m-0 flex-1" percent={Math.round(((i + (answered ? 1 : 0)) / steps.length) * 100)} showInfo={false} size={['100%', 10]} />
        <span className="rounded-full bg-white px-3.5 py-2 text-xs"><b className="font-medium">{i + 1}</b><span className="text-muted">/{steps.length}</span></span>
      </div>
      <div className="mb-4 flex items-center gap-2">
        <span className="text-sm text-ink/70">{lesson.title}</span>
        <button type="button" onClick={() => setReport(true)} className="ml-auto flex items-center gap-1 text-xs text-muted hover:text-rose-500"><Icon icon={Flag01Icon} size={14} />Báo lỗi</button>
      </div>
      <div className="flex-1 pb-36">{ctx && <div key={step.id} className="step-enter"><StepView step={step} ctx={ctx} resources={lesson.resources} /></div>}</div>
      <div className={`fixed inset-x-0 bottom-0 z-10 rounded-t-[28px] p-5 shadow-[0_-4px_20px_rgba(75,75,75,0.12)] transition-colors ${answered ? (results[step.id].correct === false ? 'bg-rose-50' : results[step.id].correct ? 'bg-emerald-50' : 'bg-white') : 'bg-white'}`}>
        <div className="mx-auto flex max-w-2xl items-center gap-3">
          {answered && results[step.id].correct !== null && (
            <span className={`flex items-center gap-1.5 text-sm font-medium ${results[step.id].correct ? 'text-emerald-600' : 'text-rose-600'}`}>
              {results[step.id].correct ? <><Icon icon={CheckmarkCircle02Icon} />Chính xác!</> : 'Chưa đúng, xem đáp án ở trên'}
            </span>
          )}
          <Button type="primary" size="large" className="ml-auto !h-14 min-w-40 !text-base" disabled={!answered && !isSkippable(step)} onClick={next}>
            {i === steps.length - 1 ? 'Hoàn thành' : answered ? 'Tiếp tục' : 'Bỏ qua'}
          </Button>
        </div>
      </div>
      <ReportModal open={report} onClose={() => setReport(false)} lessonId={lesson.id} stepId={step.id} />
    </div>
  )
}

/** Bước phát âm cho phép bỏ qua (không có micro / nơi ồn). */
function isSkippable(s: Step) {
  return s.type === 'pron_word' || s.type === 'pron_sentence'
}

function ReportModal({ open, onClose, lessonId, stepId }: { open: boolean; onClose: () => void; lessonId: number; stepId: string }) {
  const [msg, setMsg] = useState('')
  const [send, s] = useSendFeedbackMutation()
  const { message } = App.useApp()
  return (
    <Modal open={open} title="Báo lỗi nội dung" okText="Gửi" cancelText="Hủy" onCancel={onClose} confirmLoading={s.isLoading} okButtonProps={{ disabled: msg.trim().length < 5 }}
      onOk={async () => {
        const r = await send({ type: 'content_error', message: msg, lesson_id: lessonId, step_id: stepId, page: location.pathname })
        if ('error' in r) return message.error(errorText(r.error))
        message.success('Cảm ơn bạn! Đội nội dung sẽ kiểm tra.')
        setMsg('')
        onClose()
      }}>
      <p className="mb-2 text-sm text-ink/60">Bước hiện tại: {stepId}. Mô tả lỗi bạn thấy (sai nghĩa, sai phiên âm, đáp án sai…)</p>
      <Input.TextArea rows={4} maxLength={1000} showCount value={msg} onChange={(e) => setMsg(e.target.value)} />
    </Modal>
  )
}
