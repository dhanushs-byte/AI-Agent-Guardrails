import pytest
from app.tools import execute_tool, ApprovalRequired, TOOL_RISKS, Risk

def test_all_eight_tools_have_risk_classification():
    assert len(TOOL_RISKS) == 8
    assert TOOL_RISKS["query_sales"] == Risk.READ
    assert TOOL_RISKS["search_kb"] == Risk.READ
    assert TOOL_RISKS["fetch_api_data"] == Risk.READ
    assert TOOL_RISKS["draft_email"] == Risk.WRITE
    assert TOOL_RISKS["send_email"] == Risk.SEND_DELETE
    assert TOOL_RISKS["update_crm"] == Risk.WRITE
    assert TOOL_RISKS["delete_record"] == Risk.SEND_DELETE
    assert TOOL_RISKS["generate_report"] == Risk.WRITE

def test_read_tool_runs_without_approval():
    result = execute_tool("query_sales", {"month": "March"})
    assert result["result"]["total_sales"] == 482000

def test_write_tool_runs_and_returns_notification():
    result = execute_tool("draft_email", {"to": "manager@example.com"})
    assert result["result"]["drafted"] is True
    assert "notification" in result

def test_send_email_cannot_run_without_approval():
    with pytest.raises(ApprovalRequired):
        execute_tool("send_email", {"to": "manager@example.com"})

def test_delete_record_cannot_run_without_approval():
    with pytest.raises(ApprovalRequired):
        execute_tool("delete_record", {"record_id": "123"})

def test_send_delete_runs_only_with_explicit_approval():
    result = execute_tool(
        "send_email",
        {"to": "manager@example.com"},
        approved=True
    )
    assert result["result"]["sent"] is True
    assert result["result"]["mock"] is True
