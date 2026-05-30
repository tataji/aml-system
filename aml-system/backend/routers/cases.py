from fastapi import APIRouter, HTTPException, Depends
from typing import List
import uuid, json
from datetime import datetime

from models.database import get_db
from models.schemas import Case, CaseCreate

router = APIRouter()


@router.get("/", response_model=List[dict])
async def list_cases(status: str = None, risk_level: str = None, db=Depends(get_db)):
    query = "SELECT * FROM cases WHERE 1=1"
    params = []
    if status:
        query += " AND status = ?"
        params.append(status)
    if risk_level:
        query += " AND risk_level = ?"
        params.append(risk_level)
    query += " ORDER BY created_at DESC"
    cursor = await db.execute(query, params)
    rows = await cursor.fetchall()
    result = []
    for row in rows:
        d = dict(row)
        d["jurisdictions"] = json.loads(d["jurisdictions"])
        result.append(d)
    return result


@router.get("/{case_id}", response_model=dict)
async def get_case(case_id: str, db=Depends(get_db)):
    cursor = await db.execute("SELECT * FROM cases WHERE id = ?", (case_id,))
    row = await cursor.fetchone()
    if not row:
        raise HTTPException(404, "Case not found")
    d = dict(row)
    d["jurisdictions"] = json.loads(d["jurisdictions"])
    return d


@router.post("/", response_model=dict, status_code=201)
async def create_case(body: CaseCreate, db=Depends(get_db)):
    now = datetime.utcnow().isoformat()
    case_id = f"AML-{datetime.utcnow().year}-{str(uuid.uuid4())[:4].upper()}"
    await db.execute(
        """INSERT INTO cases
           (id, subject_name, subject_type, risk_level, amount_flagged,
            currency, pattern_type, accounts_count, jurisdictions, status,
            created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (case_id, body.subject_name, body.subject_type, body.risk_level,
         body.amount_flagged, body.currency, body.pattern_type,
         body.accounts_count, json.dumps(body.jurisdictions),
         "open", now, now)
    )
    await db.commit()
    cursor = await db.execute("SELECT * FROM cases WHERE id = ?", (case_id,))
    d = dict(await cursor.fetchone())
    d["jurisdictions"] = json.loads(d["jurisdictions"])
    return d


@router.patch("/{case_id}/status")
async def update_case_status(case_id: str, status: str, db=Depends(get_db)):
    now = datetime.utcnow().isoformat()
    await db.execute("UPDATE cases SET status=?, updated_at=? WHERE id=?", (status, now, case_id))
    await db.commit()
    return {"case_id": case_id, "status": status}


@router.get("/{case_id}/transactions")
async def get_case_transactions(case_id: str, db=Depends(get_db)):
    cursor = await db.execute(
        "SELECT * FROM transactions WHERE case_id = ? ORDER BY tx_date DESC", (case_id,)
    )
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]
