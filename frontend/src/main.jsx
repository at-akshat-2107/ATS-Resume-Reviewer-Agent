import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import ErrorBoundary from './components/ErrorBoundary.jsx'
import { AnalysisProvider } from './context/AnalysisContext.jsx'
import './styles/index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <ErrorBoundary>
      <AnalysisProvider>
        <App />
      </AnalysisProvider>
    </ErrorBoundary>
  </React.StrictMode>,
)
