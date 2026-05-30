"""
Multi-Agent AML Orchestrator
Runs 9 specialized agents using Claude claude-sonnet-4-20250514 API.
Each agent has a focused system prompt and receives structured case data.
"""

import asyncio
import time
import uuid
import json
from datetime import datetime
from typing import AsyncGenerator, Dict, Any, List

import anthropic

client = anthropic.AsyncAnthropic()
MODEL = "claude-sonnet-4-20250514"


# ─── Agent definitions ────────────────────────────────────────────────────────

AGENTS = {
    "transaction_analyst": {
        "name": "Transaction Analyst",
        "system": """You are a specialist AML Transaction Analyst AI agent.
Your job: analyze transaction data for money laundering patterns.
Focus on: structuring (smurfing), round-tripping, velocity anomalies,
unusual amounts, timing clusters, and threshold avoidance.

Respond ONLY with a JSON object:
{
  "findings": [
    {
      "severity": "critical|high|medium|low",
      "title": "short title",
      "detail": "2-3 sentence explanation",
      "indicators": ["tag1", "tag2"]
    }
  ],
  "risk_contribution": 0-100,
  "summary": "one sentence"
}""",
    },
    "entity_resolver": {
        "name": "Entity Resolver",
        "system": """You are an AML Entity Resolution agent.
Analyze the subject's corporate structure, beneficial ownership, and KYC profile.
Look for: shell companies, complex ownership chains, recently registered entities,
high-risk directors, mismatch between business stated and actual activity.

Respond ONLY with a JSON object:
{
  "findings": [...],
  "risk_contribution": 0-100,
  "summary": "one sentence"
}""",
    },
    "network_mapper": {
        "name": "Network Mapper",
        "system": """You are an AML Network Analysis agent.
Map relationships between accounts, entities, and transactions.
Identify: connected accounts that fan out funds, circular flows,
layering through intermediaries, and clusters of suspicious accounts.

Respond ONLY with a JSON object:
{
  "findings": [...],
  "network_nodes": [{"id": "x", "label": "Account X", "risk": "high|med|low"}],
  "risk_contribution": 0-100,
  "summary": "one sentence"
}""",
    },
    "kyc_cdd_agent": {
        "name": "KYC/CDD Agent",
        "system": """You are a KYC/CDD compliance agent.
Screen the subject against sanctions lists (OFAC SDN, UN, EU), PEP databases,
adverse media, and negative news. Assess customer due diligence gaps.

Respond ONLY with a JSON object:
{
  "findings": [...],
  "sanctions_hits": [],
  "pep_status": "yes|no|unclear",
  "risk_contribution": 0-100,
  "summary": "one sentence"
}""",
    },
    "geo_risk_agent": {
        "name": "Geo-Risk Agent",
        "system": """You are a Geographic Risk Assessment agent.
Evaluate all jurisdictions involved in the transaction flow.
Flag: FATF grey/blacklisted countries, high-corruption jurisdictions (CPI < 40),
secrecy jurisdictions, and unusual routing through low-risk countries.

Respond ONLY with a JSON object:
{
  "findings": [...],
  "jurisdiction_risk_map": {"country": "high|medium|low"},
  "risk_contribution": 0-100,
  "summary": "one sentence"
}""",
    },
    "behaviour_analyst": {
        "name": "Behaviour Analyst",
        "system": """You are a Behavioural Analytics agent.
Detect deviations from normal account behaviour. Look for:
structuring (amounts just below reporting thresholds), velocity spikes,
unusual hours, smurfing patterns, and inconsistency with stated business profile.

Respond ONLY with a JSON object:
{
  "findings": [...],
  "patterns_detected": ["structuring", "velocity_spike", ...],
  "risk_contribution": 0-100,
  "summary": "one sentence"
}""",
    },
    "typology_matcher": {
        "name": "Typology Matcher",
        "system": """You are an AML Typology Matching agent.
Match observed patterns to known FATF/FinCEN money laundering typologies.
Common typologies: trade-based ML, hawala, real estate ML,
casino/gambling, crypto layering, invoice fraud, terrorist financing.

Respond ONLY with a JSON object:
{
  "findings": [...],
  "matched_typologies": [{"name": "x", "confidence": 0-100, "fatf_ref": "..."}],
  "risk_contribution": 0-100,
  "summary": "one sentence"
}""",
    },
    "narrative_writer": {
        "name": "Narrative Writer",
        "system": """You are an AML SAR Narrative Writer agent.
Write a concise, legally precise Suspicious Activity Report narrative
suitable for filing with FinCEN/FIU-India. Include: who, what, when, where,
amounts, methods used, why it is suspicious. Use factual, passive voice.
Keep it under 400 words.

Respond ONLY with a JSON object:
{
  "sar_narrative": "full narrative text",
  "word_count": 123,
  "filing_recommendation": "file_sar|enhanced_monitoring|close",
  "summary": "one sentence"
}""",
    },
    "orchestrator": {
        "name": "Orchestrator",
        "system": """You are the AML Investigation Orchestrator.
Synthesize findings from all specialist agents into a final risk score and decision.
Consider all inputs holistically. Output a final risk score 0-100 and SAR decision.

Respond ONLY with a JSON object:
{
  "final_risk_score": 0-100,
  "sar_recommended": true|false,
  "escalation_level": "none|monitoring|edd|sar|freeze",
  "key_reasons": ["reason1", "reason2", "reason3"],
  "summary": "one sentence"
}""",
    },
}


# ─── Individual agent runner ───────────────────────────────────────────────────

async def run_agent(agent_id: str, case_data: Dict[str, Any], extra_context: str = "") -> Dict[str, Any]:
    agent = AGENTS[agent_id]
    start = time.time()

    prompt = f"""Case ID: {case_data['id']}
Subject: {case_data['subject_name']} ({case_data['subject_type']})
Pattern flagged: {case_data['pattern_type']}
Amount: {case_data['currency']} {case_data['amount_flagged']:,.0f}
Accounts involved: {case_data['accounts_count']}
Jurisdictions: {', '.join(case_data['jurisdictions'])}
Risk level (initial): {case_data['risk_level']}

Transactions summary:
{json.dumps(case_data.get('transactions', []), indent=2)}

{extra_context}

Analyze this case and respond with your JSON findings."""

    message = await client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=agent["system"],
        messages=[{"role": "user", "content": prompt}],
    )

    elapsed_ms = int((time.time() - start) * 1000)
    raw = message.content[0].text.strip()

    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        result = {"summary": raw, "risk_contribution": 50, "findings": []}

    result["_elapsed_ms"] = elapsed_ms
    result["_agent_id"] = agent_id
    result["_agent_name"] = agent["name"]
    return result


# ─── Full pipeline ─────────────────────────────────────────────────────────────

async def run_full_investigation(case_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Phase 1: Run 6 specialist agents in parallel
    Phase 2: Run narrative writer with phase-1 context
    Phase 3: Orchestrator synthesizes everything
    """
    investigation_id = str(uuid.uuid4())
    all_logs = []
    all_findings = []
    start_ts = time.time()

    def log(agent_id: str, msg: str, severity: str = "info", elapsed_ms: int = 0):
        agent_name = AGENTS.get(agent_id, {}).get("name", agent_id)
        all_logs.append({
            "agent_id": agent_id,
            "agent_name": agent_name,
            "message": msg,
            "severity": severity,
            "elapsed_ms": elapsed_ms,
            "created_at": datetime.utcnow().isoformat(),
        })

    log("orchestrator", f"Investigation started for {case_data['subject_name']}. Dispatching 6 specialist agents.")

    # ── Phase 1: Parallel specialist agents ─────────────────────────────────
    phase1_agents = [
        "transaction_analyst",
        "entity_resolver",
        "network_mapper",
        "kyc_cdd_agent",
        "geo_risk_agent",
        "behaviour_analyst",
    ]

    phase1_tasks = [run_agent(a, case_data) for a in phase1_agents]
    phase1_results = await asyncio.gather(*phase1_tasks, return_exceptions=True)

    phase1_data = {}
    for agent_id, result in zip(phase1_agents, phase1_results):
        if isinstance(result, Exception):
            log(agent_id, f"Agent error: {result}", "error")
            phase1_data[agent_id] = {"risk_contribution": 50, "findings": [], "summary": "Agent error"}
            continue

        phase1_data[agent_id] = result
        summary = result.get("summary", "Analysis complete")
        elapsed = result.get("_elapsed_ms", 0)
        sev = "warning" if result.get("risk_contribution", 0) >= 70 else "info"
        log(agent_id, summary, sev, elapsed)

        for f in result.get("findings", []):
            all_findings.append({
                **f,
                "agent_id": agent_id,
                "agent_name": AGENTS[agent_id]["name"],
                "indicators": f.get("indicators", []),
            })

    # ── Phase 2: Typology matching ───────────────────────────────────────────
    log("typology_matcher", "Matching observed patterns to FATF/FinCEN typology library.")
    typo_context = f"Phase 1 agent summaries:\n" + "\n".join(
        f"- {AGENTS[a]['name']}: {phase1_data.get(a, {}).get('summary', '')}"
        for a in phase1_agents
    )
    typo_result = await run_agent("typology_matcher", case_data, typo_context)
    phase1_data["typology_matcher"] = typo_result
    log("typology_matcher", typo_result.get("summary", "Typology analysis complete"),
        "warning" if typo_result.get("risk_contribution", 0) >= 60 else "info",
        typo_result.get("_elapsed_ms", 0))
    for f in typo_result.get("findings", []):
        all_findings.append({**f, "agent_id": "typology_matcher", "agent_name": "Typology Matcher", "indicators": f.get("indicators", [])})

    # ── Phase 3: Narrative writer ────────────────────────────────────────────
    log("narrative_writer", "Drafting SAR narrative from all agent findings.")
    narrative_context = "All agent findings:\n" + json.dumps(
        {a: {"summary": d.get("summary"), "findings": d.get("findings", [])}
         for a, d in phase1_data.items()}, indent=2
    )
    narrative_result = await run_agent("narrative_writer", case_data, narrative_context)
    log("narrative_writer",
        f"SAR narrative drafted ({narrative_result.get('word_count', '?')} words). Recommendation: {narrative_result.get('filing_recommendation', 'unknown')}",
        "info", narrative_result.get("_elapsed_ms", 0))

    # ── Phase 4: Orchestrator final decision ─────────────────────────────────
    all_summaries = {a: d.get("summary", "") for a, d in phase1_data.items()}
    all_summaries["narrative"] = narrative_result.get("filing_recommendation", "")
    orch_result = await run_agent(
        "orchestrator", case_data,
        f"All agent outputs:\n{json.dumps(all_summaries, indent=2)}"
    )

    risk_score = orch_result.get("final_risk_score", 50)
    sar_rec = orch_result.get("sar_recommended", False)
    escalation = orch_result.get("escalation_level", "monitoring")

    sev = "critical" if risk_score >= 80 else "warning" if risk_score >= 50 else "info"
    log("orchestrator",
        f"Investigation complete. Risk score: {risk_score}/100. SAR recommended: {sar_rec}. Escalation: {escalation}.",
        sev, orch_result.get("_elapsed_ms", 0))

    total_elapsed = int((time.time() - start_ts) * 1000)

    return {
        "investigation_id": investigation_id,
        "case_id": case_data["id"],
        "risk_score": risk_score,
        "sar_recommended": sar_rec,
        "escalation_level": escalation,
        "key_reasons": orch_result.get("key_reasons", []),
        "logs": all_logs,
        "findings": all_findings,
        "sar_narrative": narrative_result.get("sar_narrative", ""),
        "matched_typologies": typo_result.get("matched_typologies", []),
        "network_nodes": phase1_data.get("network_mapper", {}).get("network_nodes", []),
        "status": "completed",
        "total_elapsed_ms": total_elapsed,
    }


async def stream_investigation(case_data: Dict[str, Any]) -> AsyncGenerator[str, None]:
    """
    Streaming version: yields SSE-formatted events as each agent completes.
    Frontend connects via EventSource to /api/investigations/stream/{case_id}
    """
    investigation_id = str(uuid.uuid4())

    async def send(event: str, data: dict) -> str:
        return f"event: {event}\ndata: {json.dumps(data)}\n\n"

    yield await send("start", {"investigation_id": investigation_id, "case_id": case_data["id"]})

    phase1_agents = [
        "transaction_analyst", "entity_resolver", "network_mapper",
        "kyc_cdd_agent", "geo_risk_agent", "behaviour_analyst",
    ]

    yield await send("log", {
        "agent_id": "orchestrator",
        "agent_name": "Orchestrator",
        "message": f"Dispatching {len(phase1_agents)} specialist agents in parallel.",
        "severity": "info",
    })

    # Phase 1 parallel
    phase1_tasks = {a: asyncio.create_task(run_agent(a, case_data)) for a in phase1_agents}
    phase1_data = {}

    for agent_id, task in phase1_tasks.items():
        yield await send("agent_start", {"agent_id": agent_id, "agent_name": AGENTS[agent_id]["name"]})

    done_count = 0
    for coro in asyncio.as_completed(list(phase1_tasks.values())):
        result = await coro
        agent_id = result.get("_agent_id", "unknown")
        phase1_data[agent_id] = result
        done_count += 1

        yield await send("agent_done", {
            "agent_id": agent_id,
            "agent_name": result.get("_agent_name", agent_id),
            "summary": result.get("summary", ""),
            "risk_contribution": result.get("risk_contribution", 0),
            "elapsed_ms": result.get("_elapsed_ms", 0),
        })
        for f in result.get("findings", []):
            yield await send("finding", {
                **f,
                "agent_id": agent_id,
                "agent_name": AGENTS.get(agent_id, {}).get("name", agent_id),
            })

    # Phase 2 typology
    yield await send("agent_start", {"agent_id": "typology_matcher", "agent_name": "Typology Matcher"})
    typo_ctx = "\n".join(f"- {AGENTS[a]['name']}: {phase1_data.get(a, {}).get('summary', '')}" for a in phase1_agents)
    typo_result = await run_agent("typology_matcher", case_data, typo_ctx)
    phase1_data["typology_matcher"] = typo_result
    yield await send("agent_done", {"agent_id": "typology_matcher", "agent_name": "Typology Matcher",
                                    "summary": typo_result.get("summary", ""), "elapsed_ms": typo_result.get("_elapsed_ms", 0)})

    # Phase 3 narrative
    yield await send("agent_start", {"agent_id": "narrative_writer", "agent_name": "Narrative Writer"})
    narr_ctx = json.dumps({a: {"summary": d.get("summary"), "findings": d.get("findings", [])} for a, d in phase1_data.items()}, indent=2)
    narr_result = await run_agent("narrative_writer", case_data, narr_ctx)
    yield await send("agent_done", {"agent_id": "narrative_writer", "agent_name": "Narrative Writer",
                                    "summary": narr_result.get("filing_recommendation", ""), "elapsed_ms": narr_result.get("_elapsed_ms", 0)})

    # Phase 4 orchestrator
    yield await send("agent_start", {"agent_id": "orchestrator", "agent_name": "Orchestrator"})
    all_summ = {a: d.get("summary", "") for a, d in phase1_data.items()}
    all_summ["narrative"] = narr_result.get("filing_recommendation", "")
    orch_result = await run_agent("orchestrator", case_data, f"All summaries:\n{json.dumps(all_summ)}")

    yield await send("complete", {
        "investigation_id": investigation_id,
        "risk_score": orch_result.get("final_risk_score", 50),
        "sar_recommended": orch_result.get("sar_recommended", False),
        "escalation_level": orch_result.get("escalation_level", "monitoring"),
        "key_reasons": orch_result.get("key_reasons", []),
        "sar_narrative": narr_result.get("sar_narrative", ""),
        "matched_typologies": typo_result.get("matched_typologies", []),
    })
