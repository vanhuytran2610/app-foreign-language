import { fmtDate } from '@polyglot/shared'
import { Alert, Button, Cascader, Progress, Table, Tag } from 'antd'
import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useCourseQuery, useCoursesQuery, useJobQuery, useJobsQuery } from '../api'
import { GenerateModal } from './Course'
import { Title } from './ui'

const JOB_STATUS: Record<string, { label: string; color: string }> = {
  queued: { label: 'Đang chờ', color: 'default' }, running: { label: 'Đang chạy', color: 'processing' }, done: { label: 'Xong', color: 'green' }, failed: { label: 'Thất bại', color: 'red' },
}

export default function AiPage() {
  const [params, setParams] = useSearchParams()
  const jobId = Number(params.get('job')) || null
  const [poll, setPoll] = useState(5000)
  const { data: jobs } = useJobsQuery(undefined, { pollingInterval: poll, skipPollingIfUnfocused: true })
  const running = !!jobs?.some((j) => j.status === 'running' || j.status === 'queued' || j.status === 'pending')
  useEffect(() => { setPoll(running || !jobs ? 5000 : 0) }, [running, jobs]) // không còn job chạy thì ngừng gọi
  const { data: courses } = useCoursesQuery()
  const [courseId, setCourseId] = useState<number | null>(null)
  const { data: course } = useCourseQuery(courseId ?? 0, { skip: !courseId })
  const [levelId, setLevelId] = useState<number | null>(null)
  const [open, setOpen] = useState(false)
  const options = useMemo(() => courses?.map((c) => ({
    value: c.id, label: c.title, isLeaf: false,
    children: c.id === courseId ? course?.levels.map((l) => ({ value: l.id, label: `Cấp ${l.position} · ${l.name}` })) : undefined,
  })), [courses, course, courseId])

  return (
    <div className="space-y-5">
      <Title sub="Grok soạn bài theo từng cấp. Bài tạo ra luôn ở trạng thái Chờ duyệt.">Tạo bài bằng AI</Title>
      <div className="card flex flex-wrap items-center gap-3 p-4">
        <Cascader className="min-w-72" options={options} placeholder="Chọn khóa học / cấp"
          loadData={(sel) => setCourseId(Number(sel[0].value))}
          onChange={(v) => { if (v?.length === 2) { setCourseId(Number(v[0])); setLevelId(Number(v[1])) } else setLevelId(null) }} changeOnSelect={false} />
        <Button type="primary" disabled={!levelId} onClick={() => setOpen(true)}>Tạo bài…</Button>
      </div>
      {jobId && <JobDetail id={jobId} onClose={() => setParams({})} />}
      <div className="card">
        <Table rowKey="id" dataSource={jobs} pagination={false} scroll={{ x: 640 }} onRow={(j) => ({ onClick: () => setParams({ job: String(j.id) }), className: 'cursor-pointer' })} columns={[
          { title: '#', dataIndex: 'id', width: 60 },
          { title: 'Khóa', render: (_, j) => courses?.find((c) => c.id === j.params.course_id)?.title },
          { title: 'Số bài', render: (_, j) => `${j.done}/${j.total || j.params.count}` },
          { title: 'Trạng thái', render: (_, j) => <Tag color={JOB_STATUS[j.status]?.color}>{JOB_STATUS[j.status]?.label}</Tag> },
          { title: 'Cờ', dataIndex: 'flag_count' },
          { title: 'Lúc', render: (_, j) => fmtDate(j.created_at, true) },
        ]} />
      </div>
      <GenerateModal levelId={open ? levelId : null} onClose={() => setOpen(false)} />
    </div>
  )
}

function JobDetail({ id, onClose }: { id: number; onClose: () => void }) {
  const [poll, setPoll] = useState(3000)
  const { data: j } = useJobQuery(id, { pollingInterval: poll, skipPollingIfUnfocused: true })
  const finished = j?.status === 'done' || j?.status === 'failed'
  useEffect(() => { setPoll(finished ? 0 : 3000) }, [finished])
  if (!j) return null
  const pct = j.total ? Math.round(((j.done + j.failed) / j.total) * 100) : 5
  return (
    <div className="card p-4">
      <div className="flex items-center justify-between"><h3 className="font-semibold">Lượt tạo #{j.id} — {j.stage}</h3><Button size="small" type="text" onClick={onClose}>Đóng</Button></div>
      <Progress percent={pct} status={j.status === 'failed' ? 'exception' : j.status === 'done' ? 'success' : 'active'} />
      {j.error && <Alert type="error" showIcon message={j.error} />}
      {j.result.errors?.map((e) => <Alert key={e} className="mt-2" type="warning" message={e} />)}
      {!!j.result.outline?.length && (
        <ol className="mt-2 list-decimal pl-5 text-sm">
          {j.result.outline.map((o, k) => {
            const done = j.lessons?.find((l) => l.title === o.title)
            return <li key={k}>{done ? <Link to={`/lessons/${done.id}`}>{o.title}</Link> : <span className="text-slate-500">{o.title}</span>} {done && <Tag color="gold">chờ duyệt</Tag>}</li>
          })}
        </ol>
      )}
      <p className="mt-2 text-xs text-slate-500">Mỗi bài: sinh nội dung → sửa lỗi cấu trúc → validator → AI review chéo. Mở từng bài để xem cờ và xuất bản.</p>
    </div>
  )
}
