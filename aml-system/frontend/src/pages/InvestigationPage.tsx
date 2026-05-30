import { useState, useEffect, useRef } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  Play, ArrowLeft, Bot, FileText, AlertTriangle,
  CheckCircle, Clock, Network, Download
} from 'lucide-react'
import { api } from '../hooks/useApi'
import { useInvestigation } from '../hooks/useInvestigation'
import type { Case } from '../types'
import {
  RiskBadge, SeverityBadge, Card, MetricCard,
  formatAmount, logColor, Spinner, AgentDot, RiskScoreBar
} from '../components/ui'

const AGENT_LIST = [
  { id: 'orchestrator',       name: 'Orchestrator',       icon: '🤖' },
  { id: 'transaction_analyst',name: 'Transaction Analyst', icon: '📊' },
  { id: 'entity_resolver',    name: 'Entity Resolver',     icon: '🔍' },
  { id: 'network_mapper',     name: 'Network Mapper',      icon: '🕸️' },
  { id: 'kyc_cdd_agent',      name: 'KYC/CDD',             icon: '🛡️' },
  { id: 'geo_risk_agent',     name: 'Geo-Risk',            icon: '🌏' },
  { id: 'behaviour_analyst',  name: 'Behaviour Analyst',   icon: '🧠' },
  { id: 'typology_matcher',   name: 'Typology Matcher',    icon: '🔗' },
  { id: 'narrative_writer',   name: 'Narrative Writer',    icon: '✍️' },
]

type Tab = 'agents' | 'logs' | 'findings' | 'narrative'

export default function InvestigationPage() {
  const { caseId } = useParams<{ caseId: string }>()
  const [caseData, setCaseData] = useState<Case | null>(null)
  const [tab, setTab] = useState<Tab>('agents')
  const { state, runStreaming, reset } = useInvestigation()
  const logRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (caseId) api.cases.get(caseId).then(setCaseData)
  }, [caseId])

  useEffect(() => {
    if (logRef.current) logRef.current.scrollTop = logRef.current.scrollHeight
  }, [state.logs])

  const start = () => {
    if (caseId) runStreaming(caseId)
    setTab('agents')
  }

  const downloadNarrative = () => {
    if (!state.result?.sar_narrative) return
    const blob = new Blob([state.result.sar_narrative], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a'); a.href = url
    a.download = `SAR-${caseId}-narrative.txt`; a.click()
  }

  if (!caseData) return (
    <div className="p-6 flex items-center justify-center text-sm text-gray-400">
      <Spinner size={18} /><span className="ml-2">Loading case…</span>
    </div>
  )

  const result = state.result
  const riskScore = result?.risk_score ?? null

  return (
    <div className="p-6 max-w-6xl mx-auto">
      {/* Back + header */}
      <div className="flex items-center gap-3 mb-6">
        <Link to="/cases" className="text-gray-400 hover:text-gray-600 transition-colors">
          <ArrowLeft size={18} />
        </Link>
        <div className="flex-1">
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-medium text-gray-900">{caseData.subject_name}</h1>
            <RiskBadge level={caseData.risk_level} />
          </div>
          <p className="text-sm text-gray-500 mt-0.5">{caseData.id} · {caseData.pattern_type}</p>
        </div>
        <div className="flex gap-2">
          {result?.sar_narrative && (
            <button
              onClick={downloadNarrative}
              className="flex items-center gap-2 px-3 py-2 border border-gray-200 rounded-lg text-sm text-gray-600 hover:bg-gray-50 transition-colors"
            >
              <Download size={14} />
              SAR narrative
            </button>
          )}
          <button
            onClick={state.running ? reset : start}
            disabled={state.running}
            className="flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-60 transition-colors"
          >
            {state.running ? <><Spinner size={14} /> Investigating…</> : <><Play size={14} /> Run investigation</>}
          </button>
        </div>
      </div>

      {/* Case metrics */}
      <div className="grid grid-cols-5 gap-3 mb-6">
        <MetricCard label="Amount flagged" value={formatAmount(caseData.amount_flagged)} />
        <MetricCard label="Pattern type" value={caseData.pattern_type} />
        <MetricCard label="Accounts" value={caseData.accounts_count} />
        <MetricCard label="Jurisdictions" value={caseData.jurisdictions.length} />
        <MetricCard label="Subject type" value={caseData.subject_type} />
      </div>

      {/* Result summary */}
      {result && (
        <div className="grid grid-cols-3 gap-3 mb-6">
          <Card className="p-4">
            <div className="text-xs text-gray-500 mb-2">Overall risk score</div>
            <RiskScoreBar score={result.risk_score ?? 0} />
          </Card>
          <Card className="p-4">
            <div className="text-xs text-gray-500 mb-1">SAR recommendation</div>
            <div className={`text-lg font-medium ${result.sar_recommended ? 'text-red-600' : 'text-green-600'}`}>
              {result.sar_recommended ? '⚠ File SAR' : '✓ No SAR required'}
            </div>
            <div className="text-xs text-gray-400 mt-1">{result.escalation_level?.replace('_', ' ')}</div>
          </Card>
          <Card className="p-4">
            <div className="text-xs text-gray-500 mb-1">Key reasons</div>
            <ul className="text-xs text-gray-600 space-y-0.5">
              {(result.key_reasons ?? []).slice(0, 3).map((r, i) => (
                <li key={i} className="flex items-start gap-1"><span className="text-amber-500 mt-0.5">▸</span>{r}</li>
              ))}
            </ul>
          </Card>
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-0 border-b border-gray-200 mb-4">
        {([
          { id: 'agents',   label: 'Agents',   icon: Bot },
          { id: 'logs',     label: 'Activity log', icon: Clock },
          { id: 'findings', label: `Findings${state.findings.length ? ` (${state.findings.length})` : ''}`, icon: AlertTriangle },
          { id: 'narrative',label: 'SAR narrative', icon: FileText },
        ] as { id: Tab; label: string; icon: React.ComponentType<{size:number}> }[]).map(t => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`flex items-center gap-2 px-4 py-2.5 text-sm border-b-2 transition-colors ${
              tab === t.id
                ? 'border-blue-600 text-blue-600 font-medium'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            <t.icon size={14} />
            {t.label}
          </button>
        ))}
      </div>

      {/* AGENTS TAB */}
      {tab === 'agents' && (
        <div className="grid grid-cols-3 gap-3">
          {AGENT_LIST.map(agent => {
            const status = state.agentStates[agent.id] ?? 'idle'
            return (
              <Card key={agent.id} className={`p-4 transition-all ${status === 'running' ? 'ring-1 ring-amber-300' : status === 'done' ? 'ring-1 ring-green-200' : ''}`}>
                <div className="flex items-start justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <span className="text-xl">{agent.icon}</span>
                    <span className="text-sm font-medium text-gray-900">{agent.name}</span>
                  </div>
                  <AgentDot status={status} />
                </div>
                <div className="text-xs text-gray-400">
                  {status === 'idle' && 'Waiting'}
                  {status === 'running' && <span className="text-amber-600 font-medium">Analyzing…</span>}
                  {status === 'done' && <span className="text-green-600 font-medium flex items-center gap-1"><CheckCircle size={11} />Complete</span>}
                  {status === 'error' && <span className="text-red-600 font-medium">Error</span>}
                </div>
              </Card>
            )
          })}
        </div>
      )}

      {/* LOGS TAB */}
      {tab === 'logs' && (
        <Card>
          <div className="flex items-center gap-2 px-4 py-3 border-b border-gray-100">
            <Clock size={14} className="text-gray-400" />
            <span className="text-sm font-medium text-gray-700">Agent activity log</span>
            <span className="ml-auto text-xs text-gray-400">{state.logs.length} entries</span>
          </div>
          <div ref={logRef} className="p-4 max-h-96 overflow-y-auto space-y-2 font-mono text-xs">
            {state.logs.length === 0 ? (
              <div className="text-gray-400 text-center py-6">No activity yet. Run investigation to start.</div>
            ) : state.logs.map((log, i) => (
              <div key={i} className="flex gap-3 items-start">
                <span className="text-gray-400 w-32 flex-shrink-0">{log.agent_name}</span>
                <span className={logColor(log.severity)}>{log.message}</span>
                {log.elapsed_ms > 0 && (
                  <span className="ml-auto text-gray-300 flex-shrink-0">{log.elapsed_ms}ms</span>
                )}
              </div>
            ))}
            {state.running && (
              <div className="flex gap-2 items-center text-amber-500">
                <Spinner size={12} />
                <span>Agents running…</span>
              </div>
            )}
          </div>
        </Card>
      )}

      {/* FINDINGS TAB */}
      {tab === 'findings' && (
        <div className="space-y-3">
          {state.findings.length === 0 ? (
            <div className="text-center py-12 text-sm text-gray-400">
              {state.running ? 'Findings will appear as agents complete…' : 'No findings yet. Run investigation to analyze this case.'}
            </div>
          ) : state.findings.map((f, i) => (
            <Card key={i} className="p-4">
              <div className="flex items-center gap-3 mb-2">
                <SeverityBadge severity={f.severity} />
                <span className="text-sm font-medium text-gray-900">{f.title}</span>
                <span className="ml-auto text-xs text-gray-400">
                  {AGENT_LIST.find(a => a.id === f.agent_id)?.icon} {f.agent_name || f.agent_id}
                </span>
              </div>
              <p className="text-sm text-gray-600 mb-2">{f.detail}</p>
              <div className="flex gap-1.5 flex-wrap">
                {(f.indicators || []).map(tag => (
                  <span key={tag} className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded">{tag}</span>
                ))}
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* SAR NARRATIVE TAB */}
      {tab === 'narrative' && (
        <Card>
          <div className="flex items-center justify-between px-4 py-3 border-b border-gray-100">
            <div className="flex items-center gap-2">
              <FileText size={14} className="text-gray-400" />
              <span className="text-sm font-medium text-gray-700">SAR narrative draft</span>
            </div>
            {result?.sar_narrative && (
              <button
                onClick={downloadNarrative}
                className="flex items-center gap-1.5 text-xs text-blue-600 hover:text-blue-700"
              >
                <Download size={12} /> Download
              </button>
            )}
          </div>
          <div className="p-4">
            {!result?.sar_narrative ? (
              <div className="text-center py-12 text-sm text-gray-400">
                SAR narrative will be generated after investigation completes.
              </div>
            ) : (
              <pre className="text-sm text-gray-700 whitespace-pre-wrap font-sans leading-relaxed">
                {result.sar_narrative}
              </pre>
            )}
          </div>
          {result?.matched_typologies && result.matched_typologies.length > 0 && (
            <div className="px-4 pb-4">
              <div className="text-xs text-gray-500 mb-2 font-medium">Matched FATF typologies</div>
              <div className="space-y-1">
                {result.matched_typologies.map((t, i) => (
                  <div key={i} className="flex items-center gap-3 text-xs">
                    <span className="text-gray-700">{t.name}</span>
                    <div className="flex-1 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                      <div className="h-full bg-blue-400 rounded-full" style={{ width: `${t.confidence}%` }} />
                    </div>
                    <span className="text-gray-400 w-8 text-right">{t.confidence}%</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </Card>
      )}

      {state.error && (
        <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
          {state.error}
        </div>
      )}
    </div>
  )
}
