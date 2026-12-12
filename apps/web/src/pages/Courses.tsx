import { Search01Icon } from '@hugeicons/core-free-icons'
import { Icon } from '@polyglot/shared'
import { useState } from 'react'
import { useCoursesQuery } from '../api'
import { CardGridSkeleton } from '../components/Skeletons'
import { Chips, CourseCard, PageTitle } from '../components/ui'

export default function CoursesPage() {
  const { data, isLoading } = useCoursesQuery()
  const [lang, setLang] = useState('all')
  const [q, setQ] = useState('')
  const langs = data ? [...new Map(data.map((c) => [c.language.code, c.language])).values()] : []
  const needle = q.trim().toLowerCase()
  const list = data?.filter((c) => (lang === 'all' || c.language.code === lang) && (!needle || `${c.title} ${c.domain.name}`.toLowerCase().includes(needle))) ?? []
  return (
    <div>
      <PageTitle title="Khóa học" />
      <label className="mb-4 flex items-center gap-3 rounded-full bg-white px-5 py-3.5 md:max-w-md">
        <Icon icon={Search01Icon} size={20} className="text-muted" />
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Tìm khóa học..." className="w-full bg-transparent text-base outline-none placeholder:text-muted" />
      </label>
      <div className="mb-5">
        <Chips value={lang} onChange={setLang} options={[{ value: 'all', label: 'Tất cả' }, ...langs.map((l) => ({ value: l.code, label: l.name }))]} />
      </div>
      {isLoading ? <CardGridSkeleton /> : list.length ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">{list.map((c) => <CourseCard key={c.id} c={c} />)}</div>
      ) : <p className="py-10 text-center text-muted">Không có khóa học phù hợp.</p>}
    </div>
  )
}
