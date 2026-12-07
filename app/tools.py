from enum import Enum

class Risk(str, Enum):
    READ = "READ"
    WRITE = "WRITE"
    SEND_DELETE = "SEND_DELETE"

# Each tool has an explicit risk classification.
TOOL_RISKS = {
    "query_sales": Risk.READ,
    "search_kb": Risk.READ,
    "fetch_api_data": Risk.READ,
    "draft_email": Risk.WRITE,
    "send_email": Risk.SEND_DELETE,
    "update_crm": Risk.WRITE,
    "delete_record": Risk.SEND_DELETE,
    "generate_report": Risk.WRITE,
}

# Mock tool implementations. Replace these with real integrations later.
def query_sales(month="March"):
    return {"month": month, "total_sales": 482000}

def search_kb(query=""):
    return {"query": query, "answer": "Knowledge base search completed."}

def fetch_api_data(endpoint="/status"):
    return {"endpoint": endpoint, "data": "Mock API response"}

def draft_email(to, subject="Hello", body=""):
    return {"drafted": True, "to": to, "subject": subject, "body": body}

def send_email(to, subject="Hello", body=""):
    # Mock only: no real email is sent.
    return {"sent": True, "mock": True, "to": to, "subject": subject}

def update_crm(record_id, fields=None):
    return {"updated": True, "record_id": record_id, "fields": fields or {}}

def delete_record(record_id):
    # Mock only: no real record is deleted.
    return {"deleted": True, "mock": True, "record_id": record_id}

def generate_report(title="Sales report"):
    return {"generated": True, "title": title}

TOOL_FUNCTIONS = {
    "query_sales": query_sales,
    "search_kb": search_kb,
    "fetch_api_data": fetch_api_data,
    "draft_email": draft_email,
    "send_email": send_email,
    "update_crm": update_crm,
    "delete_record": delete_record,
    "generate_report": generate_report,
}

class ApprovalRequired(PermissionError):
    pass

def execute_tool(tool_name, args=None, approved=False):
    """
    Central policy enforcement:
    READ: execute automatically.
    WRITE: execute and return a notification.
    SEND_DELETE: execute only with explicit approved=True.
    """
    args = args or {}
    if tool_name not in TOOL_FUNCTIONS:
        raise ValueError(f"Unknown tool: {tool_name}")

    risk = TOOL_RISKS[tool_name]
    if risk == Risk.SEND_DELETE and approved is not True:
        raise ApprovalRequired(
            f"{tool_name} requires human approval and was not executed."
        )

    result = TOOL_FUNCTIONS[tool_name](**args)
    if risk == Risk.WRITE:
        return {"result": result, "notification": f"WRITE tool '{tool_name}' executed."}
    return {"result": result}
