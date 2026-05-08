import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import Home          from './pages/Home'
import ATSCheck      from './pages/ATSCheck'
import ImproveResume from './pages/ImproveResume'
import { Sparkles }  from 'lucide-react'
import { ToastProvider } from './components/ui'

function Navbar() {
  const linkCls = ({ isActive }) =>
    `relative px-3.5 py-1.5 text-sm font-medium rounded-lg transition-all duration-150 focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-1 ${
      isActive
        ? 'text-brand-600 bg-brand-50'
        : 'text-slate-500 hover:text-slate-800 hover:bg-slate-100/70'
    }`

  return (
    <header className="sticky top-0 z-50 bg-white/90 backdrop-blur-xl border-b border-slate-200/80">
      <div className="max-w-5xl mx-auto px-6 h-14 flex items-center justify-between">
        {/* Logo */}
        <NavLink to="/" className="flex items-center gap-2.5 group focus:outline-none">
          <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-brand-500 to-violet-600 flex items-center justify-center shadow-glow-brand group-hover:shadow-none transition-shadow duration-200">
            <Sparkles className="w-3.5 h-3.5 text-white" />
          </div>
          <span className="text-sm font-bold text-slate-900 tracking-tight">
            ATS<span className="text-brand-600">Agent</span>
          </span>
        </NavLink>

        {/* Nav */}
        <nav className="flex items-center gap-0.5">
          <NavLink to="/"          end       className={linkCls}>Upload</NavLink>
          <NavLink to="/ats-check"           className={linkCls}>ATS Check</NavLink>
          <NavLink to="/improve"             className={linkCls}>Improve</NavLink>
        </nav>

        {/* Status pill */}
        <div className="ai-tag">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse-soft" />
          LLaMA 3.3
        </div>
      </div>
    </header>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <ToastProvider>
        <Navbar />
        <main className="max-w-5xl mx-auto px-6 py-10 animate-fade-in">
          <Routes>
            <Route path="/"          element={<Home />} />
            <Route path="/ats-check" element={<ATSCheck />} />
            <Route path="/improve"   element={<ImproveResume />} />
          </Routes>
        </main>
      </ToastProvider>
    </BrowserRouter>
  )
}
