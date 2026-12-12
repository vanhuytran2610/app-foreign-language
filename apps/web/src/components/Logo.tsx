const LETTERS = [
  ['H', 'text-blue-600'],
  ['A', 'text-cyan-500'],
  ['V', 'text-orange-400'],
  ['O', 'text-green-400'],
  ['Y', 'text-yellow-400'],
] as const

/** Logo chữ HAVOY nhiều màu, cùng bảng màu với logo ở thanh điều hướng. */
export default function Logo({ className = 'text-4xl' }: { className?: string }) {
  return (
    <div className={`flex items-center justify-center gap-[0.18em] font-semibold ${className}`} aria-label="Havoy">
      {LETTERS.map(([c, color]) => <span key={c} className={color}>{c}</span>)}
    </div>
  )
}
