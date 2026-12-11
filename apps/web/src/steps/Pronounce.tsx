import { Mic01Icon, StopIcon } from '@hugeicons/core-free-icons'
import { Icon, errorText, useRecorder, type SpeechResult } from '@polyglot/shared'
import { Alert, Button, Progress, Tag } from 'antd'
import { useState } from 'react'
import { useAssessMutation, useExplainMutation } from '../api'
import { Prompt, Reading, SpeakBtn, type StepCtx } from './common'

const ERR: Record<string, string> = { Mispronunciation: 'sai âm', Omission: 'bỏ sót', Insertion: 'thừa', Tone: 'sai thanh' }

export function Pronounce({ step, ctx }: { step: { id: string; type: 'pron_word' | 'pron_sentence'; text: string; reading?: string; vi: string }; ctx: StepCtx }) {
  const rec = useRecorder(step.type === 'pron_word' ? 5000 : 12000)
  const [assess, a] = useAssessMutation()
  const [explain, ex] = useExplainMutation()
  const [result, setResult] = useState<SpeechResult | null>(null)

  async function record() {
    if (rec.state === 'recording') return rec.stop()
    const r = await rec.start()
    if (!r) return
    const fd = new FormData()
    fd.append('lesson_id', String(ctx.lessonId))
    fd.append('step_id', step.id)
    fd.append('duration_ms', String(r.ms))
    fd.append('audio', r.wav, 'speech.wav')
    const res = await assess(fd)
    if ('data' in res && res.data) {
      setResult(res.data)
      if (!ctx.answered) ctx.onAnswer({ speech: res.data.id }, { correct: res.data.passed, skipPost: true })
    }
  }

  const busy = rec.state === 'processing' || a.isLoading
  return (
    <div>
      <Prompt sub="Nghe mẫu, bấm micro rồi đọc to. Bấm lại để dừng.">{step.type === 'pron_word' ? 'Phát âm từ' : 'Đọc to câu'}</Prompt>
      <div className="card mb-5 flex items-center gap-4 p-5">
        <SpeakBtn ctx={ctx} text={step.text} big />
        <div className="min-w-0">
          <div className={`target font-semibold ${step.type === 'pron_word' ? 'text-4xl' : 'text-2xl'}`}>{step.text}</div>
          <Reading text={step.reading} />
          <div className="text-sm text-slate-600">{step.vi}</div>
        </div>
      </div>
      <div className="flex flex-col items-center gap-2">
        <button type="button" onClick={record} disabled={busy}
          className={`grid h-20 w-20 place-items-center rounded-full shadow-sm transition ${rec.state === 'recording' ? 'animate-pulse bg-rose-500 text-white' : 'bg-brand-soft text-ink hover:scale-105'} disabled:opacity-50`}>
          <Icon icon={rec.state === 'recording' ? StopIcon : Mic01Icon} size={34} />
        </button>
        <span className="text-sm text-slate-500">{rec.state === 'recording' ? 'Đang ghi… bấm để dừng' : busy ? 'Đang chấm…' : result ? 'Bấm để thử lại' : 'Bấm để nói'}</span>
      </div>
      {rec.error && <Alert className="mt-4" type="warning" showIcon message={rec.error} />}
      {a.error && <Alert className="mt-4" type="error" showIcon message={errorText(a.error)} />}
      {result && (
        <div className="card mt-5 p-4">
          <div className="flex items-center gap-4">
            <Progress type="circle" size={72} percent={result.overall} strokeColor={result.overall >= 85 ? '#10b981' : result.overall >= 70 ? '#2b59ff' : '#f59e0b'} />
            <div className="grid flex-1 grid-cols-3 gap-2 text-center text-xs text-slate-500">
              <div><div className="text-base font-semibold text-ink">{result.accuracy}</div>Chính xác</div>
              <div><div className="text-base font-semibold text-ink">{result.fluency}</div>Trôi chảy</div>
              <div><div className="text-base font-semibold text-ink">{result.completeness}</div>Đầy đủ</div>
            </div>
          </div>
          <div className="target mt-3 flex flex-wrap gap-1">
            {result.words.map((w, i) => (
              <Tag key={i} color={w.error !== 'None' ? 'red' : w.accuracy >= 80 ? 'green' : 'gold'} title={ERR[w.error] ?? `${w.accuracy}`}>
                {w.word}{w.error !== 'None' && <span className="ml-1 text-[10px]">{ERR[w.error] ?? ''}</span>}
              </Tag>
            ))}
          </div>
          {result.recognized && <div className="mt-2 text-xs text-slate-500">Máy nghe được: <span className="target">{result.recognized}</span></div>}
          <p className="mt-2 text-sm">{result.feedback_vi}</p>
          {result.provider === 'mock' && <Alert className="mt-2" type="info" showIcon message="Chế độ thử: chưa cấu hình XAI_API_KEY hoặc AZURE_SPEECH_KEY nên điểm là giả lập." />}
          {ex.data ? <Alert className="mt-3" type="info" message={<span className="whitespace-pre-line">{ex.data.text}</span>} /> : (
            <Button size="small" className="mt-3" loading={ex.isLoading} onClick={() => explain(result.id)}>Giải thích thêm (AI)</Button>
          )}
          {ex.error && <div className="mt-2 text-xs text-rose-500">{errorText(ex.error)}</div>}
        </div>
      )}
    </div>
  )
}
