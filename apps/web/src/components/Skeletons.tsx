/** Khung chờ đúng hình dạng nội dung (thay cho vòng xoay), có hiệu ứng ánh sáng chạy ngang. */
export function Sk({ className = '' }: { className?: string }) {
  return <div className={`skeleton rounded-2xl ${className}`} aria-hidden />
}

export function CardGridSkeleton({ n = 6 }: { n?: number }) {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3" role="status" aria-label="Đang tải">
      {Array.from({ length: n }, (_, i) => <Sk key={i} className="h-44 !rounded-[20px]" />)}
    </div>
  )
}

export function PageSkeleton() {
  return (
    <div className="space-y-6" role="status" aria-label="Đang tải">
      <Sk className="h-10 w-56" />
      <Sk className="h-4 w-80 max-w-full" />
      <CardGridSkeleton />
    </div>
  )
}
