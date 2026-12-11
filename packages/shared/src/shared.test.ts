import { describe, expect, it } from 'vitest'
import { gradeLocal, normalize } from './grading'
import { delta } from './labels'
import { encodeWav } from './wav'

describe('normalize', () => {
  it('bỏ dấu thanh và dấu câu', () => {
    expect(normalize('Fáng kǎ!')).toBe('fangka')
    expect(normalize('房卡。')).toBe('房卡')
  })
})

describe('gradeLocal khớp với server', () => {
  it('dictation và arrange', () => {
    expect(gradeLocal({ id: 'd', type: 'dictation', audio_text: '房卡', answers: ['房卡', 'fangka'], display: '' }, 'fang ka')).toBe(true)
    expect(gradeLocal({ id: 'a', type: 'arrange', vi: '', tokens: ['a', 'b'], answer: [1, 0] }, [1, 0])).toBe(true)
    expect(gradeLocal({ id: 'a', type: 'arrange', vi: '', tokens: ['a', 'b'], answer: [1, 0] }, [0, 1])).toBe(false)
  })
})

describe('encodeWav', () => {
  it('header WAV hợp lệ', () => {
    const w = encodeWav(new Float32Array(16000), 16000)
    expect(w.length).toBe(44 + 32000)
    expect(new TextDecoder().decode(w.slice(0, 4))).toBe('RIFF')
    expect(new DataView(w.buffer).getUint32(24, true)).toBe(16000)
  })
})

describe('delta', () => {
  it('so với tuần trước', () => {
    expect(delta(12, 10).text).toBe('+20%')
    expect(delta(5, 0).text).toBe('mới')
  })
})
