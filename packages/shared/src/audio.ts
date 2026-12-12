import { useCallback, useEffect, useRef, useState } from 'react'
import { encodeWav } from './wav'

let current: HTMLAudioElement | null = null
let seq = 0 // mỗi lần bấm nghe là một "lượt"; lượt cũ bị hủy hoàn toàn
const failed = new Set<string>()

function stopAll() {
  seq++
  if (current) { current.onended = null; current.pause(); current = null }
  if ('speechSynthesis' in window) speechSynthesis.cancel()
}

function browserSpeak(text: string, lang: string, rate = 0.9) {
  if (!('speechSynthesis' in window)) return
  const u = new SpeechSynthesisUtterance(text)
  u.lang = lang
  u.rate = rate
  const voice = speechSynthesis.getVoices().find((v) => v.lang.replace('_', '-').startsWith(lang.split('-')[0]))
  if (voice) u.voice = voice
  speechSynthesis.speak(u)
}

/**
 * Phát audio mẫu: ưu tiên audio x.ai (đã cache trên server/CDN), lỗi thật sự mới dùng giọng đọc của trình duyệt.
 * Luôn dừng mọi âm thanh đang phát trước khi phát mới → không bao giờ có 2 giọng chồng nhau.
 */
export async function speak(opts: { text: string; lang: string; lessonId?: number; tts?: boolean }) {
  stopAll()
  const mine = seq
  const key = `${opts.lessonId}|${opts.text}`
  if (opts.tts && opts.lessonId && !failed.has(key)) {
    const a = new Audio(`/api/lessons/${opts.lessonId}/tts?text=${encodeURIComponent(opts.text)}`)
    current = a
    try {
      await a.play()
      return
    } catch (e) {
      if (mine !== seq) return // bị lượt nghe mới thay thế (AbortError) → im lặng, KHÔNG đọc bằng giọng dự phòng
      if (e instanceof DOMException && e.name === 'NotAllowedError') return // trình duyệt chặn tự phát
      failed.add(key)
    }
  }
  if (mine === seq) browserSpeak(opts.text, opts.lang, 0.9)
}

const warmed = new Set<string>()

/** Tải trước audio mẫu của một câu (server sinh và cache sẵn, lần bấm loa sau phát ngay). Lỗi thì bỏ qua. */
export function preloadTts(opts: { text: string; lessonId?: number; tts?: boolean }) {
  if (!opts.tts || !opts.lessonId || !opts.text) return
  const key = `${opts.lessonId}|${opts.text}`
  if (warmed.has(key)) return
  warmed.add(key)
  fetch(`/api/lessons/${opts.lessonId}/tts?text=${encodeURIComponent(opts.text)}`, { credentials: 'include' })
    .then((r) => { if (!r.ok) warmed.delete(key) })
    .catch(() => warmed.delete(key))
}

const TARGET_RATE = 16000

async function toWav16k(blob: Blob): Promise<Uint8Array> {
  const ctx = new AudioContext()
  const decoded = await ctx.decodeAudioData(await blob.arrayBuffer())
  await ctx.close()
  const frames = Math.ceil(decoded.duration * TARGET_RATE)
  const off = new OfflineAudioContext(1, frames, TARGET_RATE)
  const src = off.createBufferSource()
  src.buffer = decoded
  src.connect(off.destination)
  src.start()
  const rendered = await off.startRendering()
  return encodeWav(rendered.getChannelData(0), TARGET_RATE)
}

export type RecorderState = 'idle' | 'recording' | 'processing'

/** Ghi âm bằng MediaRecorder rồi chuyển sang WAV 16 kHz mono ngay trên trình duyệt. Tự dừng sau maxMs. */
export function useRecorder(maxMs = 10_000) {
  const [state, setState] = useState<RecorderState>('idle')
  const [error, setError] = useState<string | null>(null)
  const rec = useRef<MediaRecorder | null>(null)
  const timer = useRef<number>(0)
  const started = useRef(0)
  const resolver = useRef<((v: { wav: Blob; ms: number } | null) => void) | null>(null)

  useEffect(() => () => { window.clearTimeout(timer.current); rec.current?.stream.getTracks().forEach((t) => t.stop()) }, [])

  const start = useCallback(async (): Promise<{ wav: Blob; ms: number } | null> => {
    setError(null)
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('Trình duyệt không hỗ trợ ghi âm')
      return null
    }
    let stream: MediaStream
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true } })
    } catch {
      setError('Bạn cần cho phép dùng micro để luyện phát âm')
      return null
    }
    const chunks: Blob[] = []
    const r = new MediaRecorder(stream)
    rec.current = r
    r.ondataavailable = (e) => e.data.size && chunks.push(e.data)
    const done = new Promise<{ wav: Blob; ms: number } | null>((res) => (resolver.current = res))
    r.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop())
      setState('processing')
      try {
        const wav = await toWav16k(new Blob(chunks, { type: r.mimeType }))
        resolver.current?.({ wav: new Blob([wav.buffer as ArrayBuffer], { type: 'audio/wav' }), ms: Date.now() - started.current })
      } catch {
        setError('Không xử lý được bản ghi, hãy thử lại')
        resolver.current?.(null)
      } finally {
        setState('idle')
      }
    }
    started.current = Date.now()
    r.start()
    setState('recording')
    timer.current = window.setTimeout(() => r.state === 'recording' && r.stop(), maxMs)
    return done
  }, [maxMs])

  const stop = useCallback(() => {
    window.clearTimeout(timer.current)
    if (rec.current?.state === 'recording') rec.current.stop()
  }, [])

  return { state, error, start, stop }
}
