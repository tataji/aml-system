from fastapi import APIRouter
from agents.orchestrator import AGENTS

router = APIRouter()


@router.get("/")
async def list_agents():
    return [
        {
            "id": agent_id,
            "name": info["name"],
            "description": info["system"].split("\n")[1].strip(),
        }
        for agent_id, info in AGENTS.items()
    ]
