from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class CaseBase(BaseModel):
    subject_name: str
    subject_type: str = "individual"
    risk_level: str = "medium"
    amount_flagged: float
    currency: str = "INR"
    pattern_type: str
    accounts_count: int = 1
    jurisdictions: List[str] = []


class CaseCreate(CaseBase):
    pass


class Case(CaseBase):
    id: str
    status: str
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class AgentLog(BaseModel):
    agent_id: str
    agent_name: str
    message: str
    severity: str = "info"
    elapsed_ms: int = 0


class Finding(BaseModel):
    severity: str
    title: str
    detail: str
    agent_id: str
    indicators: List[str] = []


class InvestigationResult(BaseModel):
    investigation_id: str
    case_id: str
    risk_score: int
    sar_recommended: bool
    logs: List[AgentLog]
    findings: List[Finding]
    sar_narrative: Optional[str] = None
    status: str = "completed"


class InvestigationCreate(BaseModel):
    case_id: str


class Transaction(BaseModel):
    id: str
    case_id: str
    from_account: str
    to_account: str
    amount: float
    currency: str
    tx_date: str
    tx_type: str
    jurisdiction: Optional[str]
    flagged: bool
    flag_reason: Optional[str]
