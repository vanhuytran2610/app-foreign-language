import type { ThemeConfig } from 'antd'

export const brand = { primary: '#2b59ff', ink: '#0f172a', radius: 12 }

export const antdTheme: ThemeConfig = {
  token: {
    colorPrimary: brand.primary,
    borderRadius: brand.radius,
    fontFamily: 'Inter, "Segoe UI", system-ui, -apple-system, "Noto Sans SC", "Noto Sans KR", sans-serif',
    colorTextBase: brand.ink,
  },
  components: { Button: { controlHeight: 40, fontWeight: 500 }, Input: { controlHeight: 40 }, Select: { controlHeight: 40 } },
}
