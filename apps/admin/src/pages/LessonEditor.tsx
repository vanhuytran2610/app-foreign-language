import { STEP_LABEL, errorText, type Step } from '@polyglot/shared'
import { Alert, App, Button, Form, Input, InputNumber, Popconfirm, Select, Skeleton, Space, Tabs, Tag } from 'antd'
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import {
  useAddResourceMutation, useDeleteLessonMutation, useDeleteResourceMutation, useLessonQuery, useResourceQuestionsMutation,
  useSaveLessonMutation, useSetStatusMutation, useUpdateFlagMutation, useUpdateResourceMutation, useValidateMutation,
} from '../api'
import type { AdminResource } from '../types'
import { SEV_COLOR, SOURCE_LABEL, STATUS_COLOR, STATUS_LABEL, Title } from './ui'

function summary(s: Step): string {
  switch (s.type) {
    case 'vocab_card': return `${s.term} — ${s.meaning_vi}`
    case 'pron_word': case 'pron_sentence': return s.text
    case 'grammar_card': return s.pattern
    case 'listen_choose': case 'dictation': case 'tone_pick': return s.audio_text
    case 'fill_blank': return `${s.before ?? ''} ___ ${s.after ?? ''}`
    case 'arrange': return s.vi
    case 'listen_dialogue': case 'convo_choice': return s.title
    case 'situation_choice': return s.prompt_vi
    case 'match_pairs': return s.pairs.map((p) => p.left).join(', ')
    case 'real_world': return `${s.questions.length} câu hỏi`
    case 'image_choice': return s.prompt_vi
  }
}

export default function LessonEditor() {
  const id = Number(useParams().id)
  const { data: l, isLoading } = useLessonQuery(id)
  const [save, sv] = useSaveLessonMutation()
  const [setStatus, st] = useSetStatusMutation()
  const [del] = useDeleteLessonMutation()
  const [validate, va] = useValidateMutation()
  const [updateFlag] = useUpdateFlagMutation()
  const [json, setJson] = useState('')
  const [parseErr, setParseErr] = useState<string | null>(null)
  const [serverErr, setServerErr] = useState<{ message: string; errors?: string[] } | null>(null)
  const [form] = Form.useForm()
  const { message } = App.useApp()
  const nav = useNavigate()

  useEffect(() => {
    if (l) { setJson(JSON.stringify(l.content, null, 2)); form.setFieldsValue({ title: l.title, objectives_vi: l.objectives_vi, est_minutes: l.est_minutes }) }
  }, [l, form])

  if (isLoading || !l) return <Skeleton active />

  function parsed(): unknown | null {
    try { setParseErr(null); return JSON.parse(json) } catch (e) { setParseErr(`JSON lỗi: ${(e as Error).message}`); return null }
  }

  async function onSave() {
    const content = parsed()
    if (!content || !l) return
    const v = await form.validateFields()
    const r = await save({ id, ...v, content, version: l.version })
    if ('error' in r) { setServerErr(r.error as never); return }
    setServerErr(null)
    message.success(`Đã lưu phiên bản ${r.data.version}${r.data.status === 'review' ? ' — bài chuyển về Chờ duyệt' : ''}`)
  }

  let preview: Step[] = l.content.steps
  try { preview = JSON.parse(json).steps ?? [] } catch { /* giữ bản cũ khi JSON đang gõ dở */ }

  return (
    <div>
      <Link to={`/courses/${l.course.id}`} className="text-sm text-slate-500">← {l.course.title} · Cấp {l.level.position}</Link>
      <Title sub={<>Phiên bản {l.version} · {l.created_by_ai && <Tag>AI tạo</Tag>}<Tag color={STATUS_COLOR[l.status]}>{STATUS_LABEL[l.status]}</Tag></>}
        extra={<Space wrap>
          <Button onClick={() => { const c = parsed(); if (c) validate({ content: c, lang: l.language.code, level: l.level.position }) }} loading={va.isLoading}>Kiểm tra</Button>
          <Button type="primary" onClick={onSave} loading={sv.isLoading}>Lưu</Button>
          {l.status !== 'published'
            ? <Button className="!bg-emerald-600 !text-white" loading={st.isLoading} onClick={async () => {
                const r = await setStatus({ id, status: 'published' }); 'error' in r ? message.error(errorText(r.error)) : message.success('Đã xuất bản') }}>Xuất bản</Button>
            : <Button onClick={() => setStatus({ id, status: 'review' })}>Gỡ xuất bản</Button>}
          {l.status !== 'published' && <Popconfirm title="Xóa bài học này?" onConfirm={async () => { await del(id); nav(`/courses/${l.course.id}`) }}><Button danger>Xóa</Button></Popconfirm>}
        </Space>}>{l.title}</Title>

      {serverErr && <Alert className="mb-3" type="error" showIcon message={serverErr.message} description={serverErr.errors && <ul className="list-disc pl-4">{serverErr.errors.map((e) => <li key={e}>{e}</li>)}</ul>} />}
      {parseErr && <Alert className="mb-3" type="error" showIcon message={parseErr} />}
      {va.data && <Alert className="mb-3" type={va.data.flags.some((f) => f.severity === 'error') ? 'error' : va.data.flags.length ? 'warning' : 'success'} showIcon closable
        message={va.data.flags.length ? `Validator tìm thấy ${va.data.flags.length} vấn đề (chưa lưu)` : 'Không phát hiện vấn đề'}
        description={<ul className="list-disc pl-4">{va.data.flags.map((f, k) => <li key={k}><Tag color={SEV_COLOR[f.severity]}>{f.severity}</Tag>{f.step_id && <b>{f.step_id}: </b>}{f.message}</li>)}</ul>} />}

      <div className="grid gap-4 xl:grid-cols-[1fr_380px]">
        <div className="card p-4">
          <Form form={form} layout="vertical">
            <div className="grid gap-3 md:grid-cols-[2fr_1fr]">
              <Form.Item name="title" label="Tiêu đề" rules={[{ required: true }]}><Input /></Form.Item>
              <Form.Item name="est_minutes" label="Thời lượng (phút)"><InputNumber min={1} max={120} className="!w-full" /></Form.Item>
            </div>
            <Form.Item name="objectives_vi" label="Mục tiêu"><Input.TextArea autoSize /></Form.Item>
          </Form>
          <Tabs items={[
            { key: 'steps', label: `Các bước (${preview.length})`, children: (
              <ol className="space-y-1">
                {preview.map((s, k) => {
                  const f = l.flags.filter((x) => x.step_id === s.id)
                  return (
                    <li key={k} className="flex items-center gap-2 rounded-lg bg-slate-50 px-3 py-2 text-sm">
                      <span className="w-6 text-slate-400">{k + 1}</span><Tag>{s.id}</Tag><span className="w-40 shrink-0 text-slate-500">{STEP_LABEL[s.type] ?? s.type}</span>
                      <span className="target truncate">{summary(s)}</span>
                      {f.map((x) => <Tag key={x.id} color={SEV_COLOR[x.severity]} className="ml-auto">{x.rule}</Tag>)}
                    </li>
                  )
                })}
              </ol>
            ) },
            { key: 'json', label: 'Sửa JSON', children: (
              <>
                <p className="mb-2 text-xs text-slate-500">Cấu trúc 15 dạng bài theo <code>app/content/schemas.py</code>. Server từ chối lưu nếu sai cấu trúc.</p>
                <Input.TextArea value={json} onChange={(e) => setJson(e.target.value)} rows={28} spellCheck={false} className="!font-mono !text-xs" />
              </>
            ) },
          ]} />
        </div>
        <div className="space-y-4">
          <div className="card p-4">
            <h3 className="mb-2 font-semibold">Cờ đang mở ({l.flags.length})</h3>
            {!l.flags.length && <p className="text-sm text-slate-500">Không có vấn đề nào.</p>}
            <div className="space-y-2">
              {l.flags.map((f) => (
                <div key={f.id} className="rounded-lg border border-slate-200 p-2 text-sm">
                  <div className="mb-1 flex flex-wrap gap-1"><Tag color={SEV_COLOR[f.severity]}>{f.severity}</Tag><Tag>{SOURCE_LABEL[f.source] ?? f.source}</Tag>{f.step_id && <Tag>{f.step_id}</Tag>}</div>
                  <div>{f.message}</div>
                  {typeof f.detail?.suggestion === 'string' && f.detail.suggestion && <div className="mt-1 text-xs text-slate-500">Gợi ý: {f.detail.suggestion}</div>}
                  <div className="mt-2 flex gap-2">
                    <Button size="small" onClick={() => updateFlag({ id: f.id, status: 'fixed' })}>Đã sửa</Button>
                    <Button size="small" type="text" onClick={() => updateFlag({ id: f.id, status: 'dismissed' })}>Bỏ qua</Button>
                  </div>
                </div>
              ))}
            </div>
          </div>
          <Resources lessonId={id} items={l.resources} />
        </div>
      </div>
    </div>
  )
}

function Resources({ lessonId, items }: { lessonId: number; items: AdminResource[] }) {
  const [add, a] = useAddResourceMutation()
  const [upd] = useUpdateResourceMutation()
  const [del] = useDeleteResourceMutation()
  const [qs, q] = useResourceQuestionsMutation()
  const [form] = Form.useForm()
  const { message } = App.useApp()
  return (
    <div className="card p-4">
      <h3 className="mb-2 font-semibold">Tài liệu thực tế</h3>
      <div className="space-y-2">
        {items.map((r) => (
          <div key={r.id} className="rounded-lg border border-slate-200 p-2 text-sm">
            <div className="flex items-center gap-1"><Tag color={STATUS_COLOR[r.status]}>{STATUS_LABEL[r.status]}</Tag><Tag>{r.kind}</Tag>
              {r.coverage != null && <Tag color={r.coverage >= 0.3 ? 'green' : 'default'}>phủ {Math.round(r.coverage * 100)}% từ</Tag>}</div>
            <a href={r.url} target="_blank" rel="noopener noreferrer" className="break-all">{r.title || r.url}</a>
            <div className="mt-2 flex flex-wrap gap-1">
              {r.status !== 'approved' && <Button size="small" onClick={() => upd({ id: r.id, status: 'approved' })}>Duyệt</Button>}
              {r.status !== 'rejected' && <Button size="small" onClick={() => upd({ id: r.id, status: 'rejected' })}>Từ chối</Button>}
              <Button size="small" loading={q.isLoading} disabled={!r.excerpt} title={r.excerpt ? '' : 'Cần trích đoạn'}
                onClick={async () => { const res = await qs(r.id); if ('error' in res) message.error(errorText(res.error)); else { message.success('Đã thêm bước câu hỏi') } }}>AI viết câu hỏi</Button>
              <Popconfirm title="Xóa tài liệu?" onConfirm={() => del(r.id)}><Button size="small" type="text" danger>Xóa</Button></Popconfirm>
            </div>
          </div>
        ))}
      </div>
      <Form form={form} layout="vertical" className="mt-3" initialValues={{ kind: 'article' }} onFinish={async (v) => {
        const r = await add({ lessonId, ...v })
        if ('error' in r) return message.error(errorText(r.error))
        form.resetFields()
      }}>
        <Form.Item name="kind" label="Loại" className="!mb-2"><Select options={[{ value: 'article', label: 'Bài báo' }, { value: 'video', label: 'Video YouTube' }, { value: 'link', label: 'Link khác' }]} /></Form.Item>
        <Form.Item name="url" label="URL" className="!mb-2" rules={[{ required: true, type: 'url' }]}><Input /></Form.Item>
        <Form.Item name="title" label="Tiêu đề" className="!mb-2"><Input /></Form.Item>
        <Form.Item name="summary_vi" label="Tóm tắt (tự viết)" className="!mb-2"><Input.TextArea autoSize /></Form.Item>
        <Form.Item name="excerpt" label="Trích đoạn ngắn (≤ 1500 ký tự, không chép toàn văn)" className="!mb-2"><Input.TextArea autoSize maxLength={1500} /></Form.Item>
        <Button htmlType="submit" loading={a.isLoading} block>Thêm tài liệu</Button>
      </Form>
    </div>
  )
}
