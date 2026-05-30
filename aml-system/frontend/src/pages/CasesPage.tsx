import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { Plus, Search, Filter, AlertTriangle } from 'lucide-react'
import { api } from '../hooks/useApi'
import type { Case } from '../types'
import { RiskBadge, StatusBadge, formatAmount, Card } from '../components/ui'

export default function CasesPage() {
  const [cases, setCases] = useState<Case[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [riskFilter, setRiskFilter] = useState('')

  useEffect(() => {
    api.cases.list(riskFilter ? { risk_level: riskFilter } : undefined)
      .then(setCases)
      .finally(() => setLoading(false))
  }, [riskFilter])

  const filtered = cases.filter(c =>
    c.subject_name.toLowerCase().includes(search.toLowerCase()) ||
    c.id.toLowerCase().includes(search.toLowerCase()) ||
    c.pattern_type.toLowerCase().includes(search.toLowerCase())
  )

  const stats = {
    total: cases.length,
    critical: cases.filter(c => c.risk_level === 'critical').length,
    open: cases.filter(c => c.status === 'open').length,
    escalated: cases.filter(c => c.status === 'escalated').length,
  }

  return (
    <div className="p-6 max-w-6xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-medium text-gray-900">AML Cases</h1>
          <p className="text-sm text-gray-500 mt-0.5">Multi-agent investigation platform</p>
        </div>
        <Link
          to="/cases/new"
          className="flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-blue-700 transition-colors"
        >
          <Plus size={15} />
          New case
        </Link>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-3 mb-6">
        {[
          { label: 'Total cases', value: stats.total, color: '' },
          { label: 'Critical risk', value: stats.critical, color: 'text-red-600' },
          { label: 'Open', value: stats.open, color: 'text-blue-600' },
          { label: 'Escalated', value: stats.escalated, color: 'text-amber-600' },
        ].map(s => (
          <Card key={s.label} className="p-4">
            <div className="text-xs text-gray-500 mb-1">{s.label}</div>
            <div className={`text-2xl font-medium ${s.color || 'text-gray-900'}`}>{s.value}</div>
          </Card>
        ))}
      </div>

      {/* Filters */}
      <div className="flex gap-3 mb-4">
        <div className="flex-1 relative">
          <Search size={15} className="absolute left-3 top-2.5 text-gray-400" />
          <input
            className="w-full pl-9 pr-4 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            placeholder="Search by name, case ID, or pattern…"
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
        </div>
        <div className="relative">
          <Filter size={15} className="absolute left-3 top-2.5 text-gray-400" />
          <select
            className="pl-9 pr-8 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 appearance-none bg-white"
            value={riskFilter}
            onChange={e => setRiskFilter(e.target.value)}
          >
            <option value="">All risk levels</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <Card>
        {loading ? (
          <div className="p-8 text-center text-sm text-gray-400">Loading cases…</div>
        ) : filtered.length === 0 ? (
          <div className="p-8 text-center text-sm text-gray-400">No cases found</div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-100">
                {['Case ID', 'Subject', 'Pattern', 'Amount', 'Risk', 'Status', 'Jurisdictions', ''].map(h => (
                  <th key={h} className="text-left px-4 py-3 text-xs font-medium text-gray-500">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.map((c, i) => (
                <tr
                  key={c.id}
                  className={`border-b border-gray-50 hover:bg-gray-50 transition-colors ${i === filtered.length - 1 ? 'border-0' : ''}`}
                >
                  <td className="px-4 py-3 font-mono text-xs text-gray-700">{c.id}</td>
                  <td className="px-4 py-3">
                    <div className="font-medium text-gray-900">{c.subject_name}</div>
                    <div className="text-xs text-gray-400">{c.subject_type}</div>
                  </td>
                  <td className="px-4 py-3 text-gray-600">{c.pattern_type}</td>
                  <td className="px-4 py-3 font-medium text-gray-900">{formatAmount(c.amount_flagged)}</td>
                  <td className="px-4 py-3"><RiskBadge level={c.risk_level} /></td>
                  <td className="px-4 py-3"><StatusBadge status={c.status} /></td>
                  <td className="px-4 py-3">
                    <div className="flex gap-1 flex-wrap">
                      {c.jurisdictions.slice(0, 3).map(j => (
                        <span key={j} className="text-xs bg-gray-100 text-gray-600 px-1.5 py-0.5 rounded">{j}</span>
                      ))}
                      {c.jurisdictions.length > 3 && (
                        <span className="text-xs text-gray-400">+{c.jurisdictions.length - 3}</span>
                      )}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <Link
                      to={`/cases/${c.id}`}
                      className="flex items-center gap-1 text-blue-600 hover:text-blue-700 text-xs font-medium"
                    >
                      <AlertTriangle size={12} />
                      Investigate
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  )
}
