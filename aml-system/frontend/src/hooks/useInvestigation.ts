import { useState, useCallback, useRef } from 'react'
import type { AgentLog, Finding, InvestigationResult } from '../types'
import { api } from './useApi'

export type AgentState = Record<string, 'idle' | 'running' | 'done' | 'error'>

export interface StreamState {
  running: boolean
  agentStates: AgentState
  logs: AgentLog[]
  findings: Finding[]
  result: Partial<InvestigationResult> | null
  error: string | null
}

export function useInvestigation() {
  const [state, setState] = useState<StreamState>({
    running: false,
    agentStates: {},
    logs: [],
    findings: [],
    result: null,
    error: null,
  })
  const esRef = useRef<EventSource | null>(null)

  const reset = useCallback(() => {
    esRef.current?.close()
    setState({ running: false, agentStates: {}, logs: [], findings: [], result: null, error: null })
  }, [])

  const setAgent = (id: string, status: 'idle' | 'running' | 'done' | 'error') =>
    setState(s => ({ ...s, agentStates: { ...s.agentStates, [id]: status } }))

  const runStreaming = useCallback((caseId: string) => {
    esRef.current?.close()
    setState({ running: true, agentStates: {}, logs: [], findings: [], result: null, error: null })

    const es = new EventSource(api.investigations.streamUrl(caseId))
    esRef.current = es

    es.addEventListener('start', () => {})

    es.addEventListener('log', (e) => {
      const data = JSON.parse(e.data) as AgentLog
      setState(s => ({ ...s, logs: [...s.logs, { ...data, created_at: new Date().toISOString() }] }))
    })

    es.addEventListener('agent_start', (e) => {
      const { agent_id } = JSON.parse(e.data)
      setAgent(agent_id, 'running')
    })

    es.addEventListener('agent_done', (e) => {
      const data = JSON.parse(e.data)
      setAgent(data.agent_id, 'done')
      setState(s => ({
        ...s,
        logs: [...s.logs, {
          agent_id: data.agent_id,
          agent_name: data.agent_name,
          message: data.summary || 'Complete',
          severity: data.risk_contribution >= 70 ? 'warning' : 'info',
          elapsed_ms: data.elapsed_ms || 0,
          created_at: new Date().toISOString(),
        }]
      }))
    })

    es.addEventListener('finding', (e) => {
      const finding = JSON.parse(e.data) as Finding
      setState(s => ({ ...s, findings: [...s.findings, finding] }))
    })

    es.addEventListener('complete', (e) => {
      const data = JSON.parse(e.data)
      setState(s => ({
        ...s,
        running: false,
        result: { ...data, logs: s.logs, findings: s.findings },
      }))
      es.close()
    })

    es.onerror = () => {
      setState(s => ({ ...s, running: false, error: 'Stream connection failed' }))
      es.close()
    }
  }, [])

  // Non-streaming fallback
  const runBlocking = useCallback(async (caseId: string) => {
    reset()
    setState(s => ({ ...s, running: true }))
    try {
      const result = await api.investigations.start(caseId)
      setState(s => ({
        ...s,
        running: false,
        logs: result.logs,
        findings: result.findings,
        result,
        agentStates: Object.fromEntries(
          result.logs.map(l => [l.agent_id, 'done' as const])
        ),
      }))
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : 'Investigation failed'
      setState(s => ({ ...s, running: false, error: msg }))
    }
  }, [reset])

  return { state, runStreaming, runBlocking, reset }
}
