import { StyleProvider } from '@ant-design/cssinjs'
import { antdTheme } from '@polyglot/shared'
import { App as AntApp, ConfigProvider, type ThemeConfig } from 'antd'
import viVN from 'antd/locale/vi_VN'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { Provider } from 'react-redux'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import './index.css'
import { store } from './store'

// Giao diện của web học (admin dùng antdTheme gốc, không bị ảnh hưởng).
const pill = { borderRadius: 999, borderRadiusLG: 999, borderRadiusSM: 999 }
const webTheme: ThemeConfig = {
  ...antdTheme,
  token: {
    ...antdTheme.token,
    colorPrimary: '#3b6fe0',
    colorTextBase: '#212121',
    colorBgLayout: '#f7f7f7',
    borderRadius: 16,
    fontFamily: 'Poppins, Inter, "Segoe UI", system-ui, -apple-system, "Noto Sans SC", "Noto Sans KR", sans-serif',
  },
  components: {
    ...antdTheme.components,
    Button: {
      controlHeight: 44, fontWeight: 600, ...pill, primaryShadow: 'none', defaultShadow: 'none', dangerShadow: 'none',
      colorPrimary: '#d0e3ff', colorPrimaryHover: '#c0d6fb', colorPrimaryActive: '#b0cbf7', primaryColor: '#212121',
    },
    Input: { controlHeight: 48, borderRadius: 24, borderRadiusLG: 24, activeBorderColor: '#8fb4ff', hoverBorderColor: '#b9d2ff', colorBorder: 'transparent', colorBgContainer: '#ffffff' },
    InputNumber: { controlHeight: 48, borderRadius: 24, colorBorder: 'transparent' },
    Select: { controlHeight: 48, borderRadius: 24, colorBorder: 'transparent' },
    Segmented: { ...pill, trackBg: '#ffffff', itemSelectedBg: '#d0e3ff', itemSelectedColor: '#212121', trackPadding: 4 },
    Progress: { defaultColor: '#5be04a', remainingColor: '#e6eff2' },
    Modal: { borderRadiusLG: 28 },
  },
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Provider store={store}>
      <StyleProvider layer>
        <ConfigProvider theme={webTheme} locale={viVN}>
          <AntApp>
            <BrowserRouter>
              <App />
            </BrowserRouter>
          </AntApp>
        </ConfigProvider>
      </StyleProvider>
    </Provider>
  </StrictMode>,
)
