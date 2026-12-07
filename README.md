# Week 8 - Day 3: AI Agents + Capstone

## Concepts
- Risk classification: READ, WRITE, SEND_DELETE
- Centralized policy enforcement in `execute_tool`
- Human-in-the-loop approval
- Pending actions stored in SQLite
- Agent pause and resume using persisted run state
- One-hour approval timeout

## Tool risk policy

| Tool | Risk | Policy |
|---|---|---|
| query_sales | READ | Auto-approve |
| search_kb | READ | Auto-approve |
| fetch_api_data | READ | Auto-approve |
| draft_email | WRITE | Execute and notify |
| send_email | SEND_DELETE | Human approval |
| update_crm | WRITE | Execute and notify |
| delete_record | SEND_DELETE | Human approval |
| generate_report | WRITE | Execute and notify |

## Setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run the API

```powershell
uvicorn app.main:app --reload
```

Open Swagger UI: http://127.0.0.1:8000/docs

## Test

```powershell
pytest -v
```

## Example: start an approval-required action

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/run `
  -ContentType "application/json" `
  -Body '{"goal":"Send manager an email","tool":"send_email","args":{"to":"manager@example.com","subject":"Update","body":"Hello"}}'
```

The response contains `run_id` and `pending_action_id`. The agent is paused and the email tool has not run.

## List pending actions

```powershell
Invoke-RestMethod http://127.0.0.1:8000/pending-actions
```

## Approve

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/pending-actions/1/approve
```

Approval executes the mock send-email tool and marks the run completed.

## Reject

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/pending-actions/1/reject
```

Rejection does not execute the tool and completes the run with a rejection message.

## Bonus: timeout

Before listing or resolving actions, the API expires pending actions older than one hour. You can also run the maintenance endpoint:

`POST /maintenance/expire-actions`

## Project structure

```text
Week8_Day3_Complete/
├── app/
│   ├── __init__.py
│   ├── database.py
│   ├── tools.py
│   ├── agent.py
│   └── main.py
├── tests/
│   ├── conftest.py
│   ├── test_guardrails.py
│   └── test_approval_flow.py
├── requirements.txt
└── README.md
```

**Safety note:** `send_email` and `delete_record` are mock implementations. They do not send real emails or delete real records.
