import { BrowserRouter, Routes, Route, NavLink, Navigate } from 'react-router-dom'
import { Shield, LayoutDashboard, FileSearch, Users } from 'lucide-react'
import CasesPage from './pages/CasesPage'
import InvestigationPage from './pages/InvestigationPage'

function Layout({ children }: { children: React.ReactNode }) {
  const navCls = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm transition-colors ${
      isActive
        ? 'bg-gray-100 text-gray-900 font-medium'
        : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
    }`

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <aside className="w-56 bg-white border-r border-gray-200 flex flex-col flex-shrink-0">
        <div className="flex items-center gap-2.5 px-4 py-4 border-b border-gray-100">
          <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center">
            <Shield size={15} className="text-white" />
          </div>
          <div>
            <div className="text-sm font-semibold text-gray-900">AML System</div>
            <div className="text-xs text-gray-400">Multi-agent</div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-0.5">
          <NavLink to="/cases" className={navCls}>
            <LayoutDashboard size={15} />
            Cases
          </NavLink>
          <NavLink to="/agents" className={navCls}>
            <Users size={15} />
            Agents
          </NavLink>
        </nav>

        <div className="px-4 py-3 border-t border-gray-100">
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 bg-green-500 rounded-full" />
            <span className="text-xs text-gray-400">9 agents online</span>
          </div>
        </div>
      </aside>

      {/* Main */}
      <main className="flex-1 overflow-y-auto">
        {children}
      </main>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<Navigate to="/cases" replace />} />
          <Route path="/cases" element={<CasesPage />} />
          <Route path="/cases/:caseId" element={<InvestigationPage />} />
          <Route path="/cases/:caseId/investigate" element={<InvestigationPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  )
}
