"""
AML Investigation System — FastAPI Backend
Multi-agent pipeline using Anthropic Claude API
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import uvicorn

from routers import cases, investigations, agents, reports
from models.database import init_db

app = FastAPI(
    title="AML Investigation System",
    description="Multi-Agent Anti-Money Laundering Investigation Platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(cases.router,          prefix="/api/cases",         tags=["Cases"])
app.include_router(investigations.router, prefix="/api/investigations", tags=["Investigations"])
app.include_router(agents.router,         prefix="/api/agents",         tags=["Agents"])
app.include_router(reports.router,        prefix="/api/reports",        tags=["Reports"])


@app.on_event("startup")
async def startup():
    await init_db()


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
