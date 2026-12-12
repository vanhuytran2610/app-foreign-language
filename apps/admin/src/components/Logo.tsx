const LETTERS = [
  ['H', 'text-blue-600'],
  ['A', 'text-cyan-500'],
  ['V', 'text-orange-400'],
  ['O', 'text-green-400'],
  ['Y', 'text-yellow-400'],
] as const

/** Logo chữ HAVOY nhiều màu. `compact` chỉ hiện chữ H (cho sidebar thu gọn). */
export default function Logo({ className = 'text-3xl', compact = false }: { className?: string; compact?: boolean }) {
  return (
    <div className={`flex items-center justify-center gap-[0.18em] font-semibold leading-none ${className}`} aria-label="Havoy">
      {(compact ? LETTERS.slice(0, 1) : LETTERS).map(([c, color]) => <span key={c} className={color}>{c}</span>)}
    </div>
  )
}
