import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone, timedelta

DB_PATH = Path(__file__).resolve().parent.parent / "agent.db"

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_runs (
                id TEXT PRIMARY KEY,
                goal TEXT NOT NULL,
                status TEXT NOT NULL,
                result TEXT,
                state_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS pending_actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                tool TEXT NOT NULL,
                args TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'PENDING',
                created_at TEXT NOT NULL,
                FOREIGN KEY(run_id) REFERENCES agent_runs(id)
            )
        """)

def utc_now():
    return datetime.now(timezone.utc)

def create_run(run_id, goal, state):
    now = utc_now().isoformat()
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO agent_runs
               (id, goal, status, result, state_json, created_at, updated_at)
               VALUES (?, ?, 'RUNNING', NULL, ?, ?, ?)""",
            (run_id, goal, json.dumps(state), now, now)
        )

def update_run(run_id, status, result, state):
    now = utc_now().isoformat()
    with get_connection() as conn:
        conn.execute(
            """UPDATE agent_runs
               SET status=?, result=?, state_json=?, updated_at=?
               WHERE id=?""",
            (status, result, json.dumps(state), now, run_id)
        )

def get_run(run_id):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM agent_runs WHERE id=?", (run_id,)).fetchone()
    return dict(row) if row else None

def create_pending_action(run_id, tool, args):
    now = utc_now().isoformat()
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO pending_actions (run_id, tool, args, status, created_at)
               VALUES (?, ?, ?, 'PENDING', ?)""",
            (run_id, tool, json.dumps(args), now)
        )
        return cur.lastrowid

def get_pending_action(action_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM pending_actions WHERE id=?", (action_id,)
        ).fetchone()
    return dict(row) if row else None

def list_pending_actions():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM pending_actions WHERE status='PENDING' ORDER BY id"
        ).fetchall()
    return [dict(row) for row in rows]

def set_action_status(action_id, status):
    with get_connection() as conn:
        conn.execute(
            "UPDATE pending_actions SET status=? WHERE id=?",
            (status, action_id)
        )

def expire_old_actions():
    """Expire PENDING actions older than one hour."""
    cutoff = (utc_now() - timedelta(hours=1)).isoformat()
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT id, run_id FROM pending_actions
               WHERE status='PENDING' AND created_at < ?""",
            (cutoff,)
        ).fetchall()
        for row in rows:
            conn.execute(
                "UPDATE pending_actions SET status='EXPIRED' WHERE id=?",
                (row["id"],)
            )
            run = conn.execute(
                "SELECT state_json FROM agent_runs WHERE id=?",
                (row["run_id"],)
            ).fetchone()
            if run:
                state = json.loads(run["state_json"])
                state["approval_message"] = "Action expired: approval was not received within 1 hour."
                conn.execute(
                    """UPDATE agent_runs
                       SET status='COMPLETED', result=?, state_json=?, updated_at=?
                       WHERE id=?""",
                    (state["approval_message"], json.dumps(state),
                     utc_now().isoformat(), row["run_id"])
                )
        return len(rows)
