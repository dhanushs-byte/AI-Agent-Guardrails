def test_approve_path_executes_tool_and_completes_run(client):
    response = client.post("/run", json={
        "goal": "Send the manager an email",
        "tool": "send_email",
        "args": {
            "to": "manager@example.com",
            "subject": "Week 8 update",
            "body": "The task is complete."
        }
    })
    assert response.status_code == 200
    started = response.json()
    assert started["status"] == "PENDING"
    action_id = started["pending_action_id"]
    run_id = started["run_id"]

    pending = client.get("/pending-actions").json()["pending_actions"]
    assert any(item["id"] == action_id for item in pending)

    approved = client.post(f"/pending-actions/{action_id}/approve")
    assert approved.status_code == 200
    assert approved.json()["status"] == "APPROVED"
    assert approved.json()["run_status"] == "COMPLETED"
    assert approved.json()["result"]["result"]["sent"] is True

    run = client.get(f"/runs/{run_id}").json()
    assert run["status"] == "COMPLETED"

def test_reject_path_does_not_execute_tool_and_completes_run(client):
    response = client.post("/run", json={
        "goal": "Send an email",
        "tool": "send_email",
        "args": {"to": "manager@example.com"}
    })
    started = response.json()
    action_id = started["pending_action_id"]
    run_id = started["run_id"]

    rejected = client.post(f"/pending-actions/{action_id}/reject")
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "REJECTED"
    assert "not executed" in rejected.json()["message"]

    run = client.get(f"/runs/{run_id}").json()
    assert run["status"] == "COMPLETED"
    assert "rejected" in run["result"]

def test_read_tool_completes_without_pending_approval(client):
    response = client.post("/run", json={
        "goal": "Check March sales",
        "tool": "query_sales",
        "args": {"month": "March"}
    })
    assert response.status_code == 200
    assert response.json()["status"] == "COMPLETED"
    assert response.json()["result"]["result"]["total_sales"] == 482000

def test_write_tool_completes_without_pending_approval(client):
    response = client.post("/run", json={
        "goal": "Draft an email",
        "tool": "draft_email",
        "args": {"to": "manager@example.com"}
    })
    assert response.status_code == 200
    assert response.json()["status"] == "COMPLETED"

def test_unknown_tool_is_rejected(client):
    response = client.post("/run", json={
        "goal": "Do something",
        "tool": "unknown_tool",
        "args": {}
    })
    assert response.status_code == 400
