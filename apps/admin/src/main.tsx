import { StyleProvider } from '@ant-design/cssinjs'
import { antdTheme, setClient } from '@polyglot/shared'
import { App as AntApp, ConfigProvider } from 'antd'
import viVN from 'antd/locale/vi_VN'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { Provider } from 'react-redux'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import './index.css'
import { store } from './store'

setClient('admin') // dùng cặp token riêng của web quản trị

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Provider store={store}>
      <StyleProvider layer>
        <ConfigProvider theme={antdTheme} locale={viVN}>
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
