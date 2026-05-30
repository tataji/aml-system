"""
Database models and initialization — SQLite via aiosqlite for dev,
swap DATABASE_URL for Postgres in production.
"""

import aiosqlite
import json
from pathlib import Path
from typing import Optional
from datetime import datetime

DB_PATH = Path(__file__).parent.parent / "aml.db"


async def get_db():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        yield db


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
        CREATE TABLE IF NOT EXISTS cases (
            id            TEXT PRIMARY KEY,
            subject_name  TEXT NOT NULL,
            subject_type  TEXT NOT NULL DEFAULT 'individual',
            risk_level    TEXT NOT NULL DEFAULT 'medium',
            amount_flagged REAL NOT NULL DEFAULT 0,
            currency      TEXT NOT NULL DEFAULT 'INR',
            pattern_type  TEXT NOT NULL,
            accounts_count INTEGER NOT NULL DEFAULT 1,
            jurisdictions TEXT NOT NULL DEFAULT '[]',
            status        TEXT NOT NULL DEFAULT 'open',
            created_at    TEXT NOT NULL,
            updated_at    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS investigations (
            id            TEXT PRIMARY KEY,
            case_id       TEXT NOT NULL REFERENCES cases(id),
            status        TEXT NOT NULL DEFAULT 'pending',
            risk_score    INTEGER,
            sar_recommended INTEGER DEFAULT 0,
            started_at    TEXT,
            completed_at  TEXT,
            created_at    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS agent_logs (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            investigation_id TEXT NOT NULL REFERENCES investigations(id),
            agent_id      TEXT NOT NULL,
            agent_name    TEXT NOT NULL,
            message       TEXT NOT NULL,
            severity      TEXT NOT NULL DEFAULT 'info',
            elapsed_ms    INTEGER DEFAULT 0,
            created_at    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS findings (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            investigation_id TEXT NOT NULL REFERENCES investigations(id),
            severity      TEXT NOT NULL,
            title         TEXT NOT NULL,
            detail        TEXT NOT NULL,
            agent_id      TEXT NOT NULL,
            indicators    TEXT NOT NULL DEFAULT '[]',
            created_at    TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS transactions (
            id            TEXT PRIMARY KEY,
            case_id       TEXT NOT NULL REFERENCES cases(id),
            from_account  TEXT NOT NULL,
            to_account    TEXT NOT NULL,
            amount        REAL NOT NULL,
            currency      TEXT NOT NULL DEFAULT 'INR',
            tx_date       TEXT NOT NULL,
            tx_type       TEXT NOT NULL,
            jurisdiction  TEXT,
            flagged       INTEGER DEFAULT 0,
            flag_reason   TEXT
        );
        """)
        await db.commit()

        # Seed demo cases if empty
        cursor = await db.execute("SELECT COUNT(*) FROM cases")
        count = (await cursor.fetchone())[0]
        if count == 0:
            await _seed_demo_data(db)


async def _seed_demo_data(db):
    now = datetime.utcnow().isoformat()

    cases = [
        ("AML-2024-0847", "Priya Mehta", "individual", "critical",
         24000000, "INR", "Layering / Structuring", 7,
         json.dumps(["India", "UAE", "BVI", "Singapore"]), "open"),
        ("AML-2024-0712", "TechTrade Pvt Ltd", "corporate", "high",
         7800000, "INR", "Trade-Based ML", 3,
         json.dumps(["India", "UAE"]), "open"),
        ("AML-2024-0659", "Rajan Exports", "corporate", "medium",
         1800000, "INR", "Suspicious Velocity", 2,
         json.dumps(["India"]), "open"),
        ("AML-2024-0601", "Arjun Sharma", "individual", "high",
         5500000, "INR", "Terrorist Financing Indicator", 4,
         json.dumps(["India", "Pakistan"]), "escalated"),
        ("AML-2024-0588", "GlobalFX Pvt Ltd", "corporate", "medium",
         3200000, "INR", "Hawala Network", 5,
         json.dumps(["India", "UAE", "UK"]), "open"),
    ]

    for c in cases:
        await db.execute(
            """INSERT OR IGNORE INTO cases
               (id, subject_name, subject_type, risk_level, amount_flagged,
                currency, pattern_type, accounts_count, jurisdictions, status,
                created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (*c, now, now)
        )

    # Seed transactions for AML-2024-0847
    import uuid
    txns = [
        (str(uuid.uuid4()), "AML-2024-0847", "PRIYA-SBI-4421", "SHELL-UAE-001", 4500000, "INR", "2024-11-01", "WIRE", "UAE", 1, "Large outward remittance to shell company"),
        (str(uuid.uuid4()), "AML-2024-0847", "PRIYA-SBI-4421", "SHELL-BVI-002", 3800000, "INR", "2024-11-03", "WIRE", "BVI", 1, "Outward remittance to BVI shell"),
        (str(uuid.uuid4()), "AML-2024-0847", "PRIYA-SBI-4421", "SHELL-SGP-003", 2200000, "INR", "2024-11-05", "WIRE", "Singapore", 1, "Outward remittance to SGP entity"),
        (str(uuid.uuid4()), "AML-2024-0847", "CASH-DEPOSIT",   "PRIYA-SBI-4421", 49000, "INR", "2024-10-28", "CASH", "India", 1, "Structuring - just below CTR threshold"),
        (str(uuid.uuid4()), "AML-2024-0847", "CASH-DEPOSIT",   "PRIYA-SBI-4421", 48500, "INR", "2024-10-29", "CASH", "India", 1, "Structuring - just below CTR threshold"),
        (str(uuid.uuid4()), "AML-2024-0847", "CASH-DEPOSIT",   "PRIYA-SBI-4421", 49500, "INR", "2024-10-30", "CASH", "India", 1, "Structuring - just below CTR threshold"),
        (str(uuid.uuid4()), "AML-2024-0847", "UAE-BANK-0091",  "PRIYA-HDFC-8812", 8420000, "INR", "2024-11-07", "WIRE", "UAE", 1, "Round-trip funds return"),
    ]
    for t in txns:
        await db.execute(
            """INSERT OR IGNORE INTO transactions
               (id, case_id, from_account, to_account, amount, currency,
                tx_date, tx_type, jurisdiction, flagged, flag_reason)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""", t
        )

    await db.commit()
