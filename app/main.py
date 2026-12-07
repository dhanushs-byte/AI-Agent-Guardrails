from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from .database import (
    init_db, list_pending_actions, get_pending_action,
    expire_old_actions, get_run
)
from .agent import start_agent, resolve_approval
from .tools import TOOL_RISKS

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(
    title="Week 8 Day 3 - AI Agent Guardrails",
    description="Risk classification and human-in-the-loop approval API",
    version="1.0.0",
    lifespan=lifespan
)

class RunRequest(BaseModel):
    goal: str = Field(min_length=1)
    tool: str
    args: dict = Field(default_factory=dict)

@app.get("/")
def home():
    return {"message": "Week 8 Day 3 AI Agent API is running."}

@app.get("/tools")
def list_tools():
    return {name: risk.value for name, risk in TOOL_RISKS.items()}

@app.post("/run")
def run_agent(request: RunRequest):
    if request.tool not in TOOL_RISKS:
        raise HTTPException(status_code=400, detail="Unknown tool.")
    try:
        return start_agent(request.goal, request.tool, request.args)
    except TypeError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

@app.get("/pending-actions")
def pending_actions():
    expire_old_actions()
    return {"pending_actions": list_pending_actions()}

@app.post("/pending-actions/{action_id}/approve")
def approve_action(action_id: int):
    expire_old_actions()
    action = get_pending_action(action_id)
    if not action:
        raise HTTPException(status_code=404, detail="Pending action not found.")
    try:
        return resolve_approval(action_id, "approve")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

@app.post("/pending-actions/{action_id}/reject")
def reject_action(action_id: int):
    expire_old_actions()
    action = get_pending_action(action_id)
    if not action:
        raise HTTPException(status_code=404, detail="Pending action not found.")
    try:
        return resolve_approval(action_id, "reject")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

@app.get("/runs/{run_id}")
def run_status(run_id: str):
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found.")
    return run

@app.post("/maintenance/expire-actions")
def expire_actions():
    count = expire_old_actions()
    return {"expired_count": count}
