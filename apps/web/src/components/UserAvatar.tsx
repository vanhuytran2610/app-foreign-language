import { Avatar } from 'antd'

/** Avatar người dùng: ảnh Cloudinary nếu có, không thì chữ cái đầu của tên. */
export default function UserAvatar({ name, src, size = 28 }: { name: string; src?: string | null; size?: number }) {
  return (
    <Avatar size={size} src={src ?? undefined} className="!bg-brand-soft !font-semibold !text-brand shrink-0">
      {name.trim().charAt(0).toUpperCase()}
    </Avatar>
  )
}
