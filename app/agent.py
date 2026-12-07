import json
import uuid
from .database import (
    create_run, create_pending_action, get_run, update_run,
    get_pending_action, set_action_status
)
from .tools import execute_tool, TOOL_RISKS, Risk

def start_agent(goal, tool, args):
    """
    Small deterministic agent workflow for the assignment.
    It stores enough state to resume after human approval.
    """
    run_id = str(uuid.uuid4())
    state = {
        "tool": tool,
        "args": args,
        "step": "WAITING_FOR_APPROVAL" if TOOL_RISKS[tool] == Risk.SEND_DELETE else "EXECUTING",
        "approval_message": None,
        "tool_output": None
    }
    create_run(run_id, goal, state)

    if TOOL_RISKS[tool] == Risk.SEND_DELETE:
        action_id = create_pending_action(run_id, tool, args)
        update_run(run_id, "PAUSED", None, state)
        return {
            "run_id": run_id,
            "status": "PENDING",
            "pending_action_id": action_id,
            "message": f"Agent wants to execute {tool}. Human approval required."
        }

    output = execute_tool(tool, args)
    state["tool_output"] = output
    state["step"] = "COMPLETED"
    result = json.dumps(output)
    update_run(run_id, "COMPLETED", result, state)
    return {"run_id": run_id, "status": "COMPLETED", "result": output}

def resolve_approval(action_id, decision):
    action = get_pending_action(action_id)
    if not action:
        raise ValueError("Pending action not found.")
    if action["status"] != "PENDING":
        raise ValueError(f"Action is already {action['status']}.")

    run = get_run(action["run_id"])
    if not run:
        raise ValueError("Associated agent run not found.")

    state = json.loads(run["state_json"])
    args = json.loads(action["args"])

    if decision == "approve":
        output = execute_tool(action["tool"], args, approved=True)
        set_action_status(action_id, "APPROVED")
        state["tool_output"] = output
        state["step"] = "COMPLETED"
        state["approval_message"] = f"{action['tool']} approved and executed."
        update_run(action["run_id"], "COMPLETED", json.dumps(output), state)
        return {
            "action_id": action_id,
            "status": "APPROVED",
            "run_status": "COMPLETED",
            "result": output
        }

    if decision == "reject":
        set_action_status(action_id, "REJECTED")
        state["step"] = "COMPLETED"
        state["approval_message"] = f"{action['tool']} was not executed (rejected)."
        update_run(action["run_id"], "COMPLETED", state["approval_message"], state)
        return {
            "action_id": action_id,
            "status": "REJECTED",
            "run_status": "COMPLETED",
            "message": state["approval_message"]
        }

    raise ValueError("Decision must be 'approve' or 'reject'.")
