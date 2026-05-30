export type RiskLevel = 'critical' | 'high' | 'medium' | 'low'
export type CaseStatus = 'open' | 'escalated' | 'closed' | 'sar_filed'
export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info'
export type AgentStatus = 'idle' | 'running' | 'done' | 'error'

export interface Case {
  id: string
  subject_name: string
  subject_type: 'individual' | 'corporate'
  risk_level: RiskLevel
  amount_flagged: number
  currency: string
  pattern_type: string
  accounts_count: number
  jurisdictions: string[]
  status: CaseStatus
  created_at: string
  updated_at: string
}

export interface AgentLog {
  agent_id: string
  agent_name: string
  message: string
  severity: 'info' | 'warning' | 'error' | 'critical' | 'ok'
  elapsed_ms: number
  created_at: string
}

export interface Finding {
  id?: number
  severity: Severity
  title: string
  detail: string
  agent_id: string
  agent_name?: string
  indicators: string[]
}

export interface InvestigationResult {
  investigation_id: string
  case_id: string
  risk_score: number
  sar_recommended: boolean
  escalation_level: string
  key_reasons: string[]
  logs: AgentLog[]
  findings: Finding[]
  sar_narrative: string
  matched_typologies: Array<{ name: string; confidence: number; fatf_ref?: string }>
  status: string
  total_elapsed_ms?: number
}

export interface NetworkNode {
  id: string
  label: string
  risk: 'high' | 'med' | 'low'
}

export interface Transaction {
  id: string
  case_id: string
  from_account: string
  to_account: string
  amount: number
  currency: string
  tx_date: string
  tx_type: string
  jurisdiction: string | null
  flagged: boolean | number
  flag_reason: string | null
}
