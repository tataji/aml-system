from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
import json, uuid
from datetime import datetime

from models.database import get_db
from models.schemas import InvestigationCreate
from agents.orchestrator import run_full_investigation, stream_investigation

router = APIRouter()


async def _load_case(case_id: str, db) -> dict:
    cursor = await db.execute("SELECT * FROM cases WHERE id = ?", (case_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(404, "Case not found")
    case = dict(row)
    case["jurisdictions"] = json.loads(case["jurisdictions"])

    # Attach recent transactions
    tcursor = await db.execute(
        "SELECT * FROM transactions WHERE case_id = ? ORDER BY tx_date DESC LIMIT 30",
        (case_id,)
    )
    txns = await tcursor.fetchall()
    case["transactions"] = [
        {k: v for k, v in dict(t).items() if k != "case_id"}
        for t in txns
    ]
    return case


@router.post("/", status_code=202)
async def start_investigation(body: InvestigationCreate, db=Depends(get_db)):
    """
    Trigger a full multi-agent investigation (non-streaming).
    Returns complete results when all agents finish.
    """
    case = await _load_case(body.case_id, db)
    now = datetime.utcnow().isoformat()
    inv_id = str(uuid.uuid4())

    await db.execute(
        "INSERT INTO investigations (id, case_id, status, started_at, created_at) VALUES (?,?,?,?,?)",
        (inv_id, body.case_id, "running", now, now)
    )
    await db.commit()

    try:
        result = await run_full_investigation(case)

        # Persist results
        await db.execute(
            "UPDATE investigations SET status=?, risk_score=?, sar_recommended=?, completed_at=? WHERE id=?",
            ("completed", result["risk_score"], int(result["sar_recommended"]),
             datetime.utcnow().isoformat(), inv_id)
        )
        for log in result["logs"]:
            await db.execute(
                """INSERT INTO agent_logs
                   (investigation_id, agent_id, agent_name, message, severity, elapsed_ms, created_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (inv_id, log["agent_id"], log["agent_name"], log["message"],
                 log["severity"], log["elapsed_ms"], log["created_at"])
            )
        for finding in result["findings"]:
            await db.execute(
                """INSERT INTO findings
                   (investigation_id, severity, title, detail, agent_id, indicators, created_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (inv_id, finding["severity"], finding["title"], finding["detail"],
                 finding["agent_id"], json.dumps(finding.get("indicators", [])),
                 datetime.utcnow().isoformat())
            )
        # Update case risk level
        risk = result["risk_score"]
        new_risk = "critical" if risk >= 80 else "high" if risk >= 60 else "medium" if risk >= 40 else "low"
        await db.execute("UPDATE cases SET risk_level=?, updated_at=? WHERE id=?",
                         (new_risk, datetime.utcnow().isoformat(), body.case_id))
        await db.commit()

        result["investigation_id"] = inv_id
        return result

    except Exception as e:
        await db.execute("UPDATE investigations SET status=? WHERE id=?", ("failed", inv_id))
        await db.commit()
        raise HTTPException(500, f"Investigation failed: {e}")


@router.get("/stream/{case_id}")
async def stream_investigation_sse(case_id: str, db=Depends(get_db)):
    """
    Server-Sent Events endpoint.
    Frontend: const es = new EventSource('/api/investigations/stream/AML-2024-0847')
    """
    case = await _load_case(case_id, db)

    return StreamingResponse(
        stream_investigation(case),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/{investigation_id}")
async def get_investigation(investigation_id: str, db=Depends(get_db)):
    cursor = await db.execute("SELECT * FROM investigations WHERE id = ?", (investigation_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(404, "Investigation not found")
    inv = dict(row)

    lcursor = await db.execute(
        "SELECT * FROM agent_logs WHERE investigation_id = ? ORDER BY id", (investigation_id,)
    )
    inv["logs"] = [dict(r) for r in await lcursor.fetchall()]

    fcursor = await db.execute(
        "SELECT * FROM findings WHERE investigation_id = ? ORDER BY id", (investigation_id,)
    )
    findings = []
    for r in await fcursor.fetchall():
        f = dict(r)
        f["indicators"] = json.loads(f["indicators"])
        findings.append(f)
    inv["findings"] = findings
    return inv


@router.get("/case/{case_id}")
async def list_case_investigations(case_id: str, db=Depends(get_db)):
    cursor = await db.execute(
        "SELECT * FROM investigations WHERE case_id = ? ORDER BY created_at DESC", (case_id,)
    )
    return [dict(r) for r in await cursor.fetchall()]
