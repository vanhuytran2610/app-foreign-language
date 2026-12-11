import { HugeiconsIcon, type IconSvgElement } from '@hugeicons/react'

export function Icon({ icon, size = 20, className, color }: { icon: IconSvgElement; size?: number; className?: string; color?: string }) {
  return <HugeiconsIcon icon={icon} size={size} className={className} color={color ?? 'currentColor'} strokeWidth={1.8} />
}
