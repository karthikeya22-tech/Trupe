
"""
TRUPE V3 - Approval Manager

Manages user approval requests for sensitive tasks.
This module does not execute tasks.
"""

import uuid
from datetime import datetime, timedelta, timezone


# Pending approvals are stored in memory for now.
_pending_approvals = {}

APPROVAL_EXPIRY_MINUTES = 10


def create_approval_request(task: dict) -> dict:
    """
    Create a new approval request.
    """

    if not isinstance(task, dict):
        raise ValueError("Task must be a dictionary.")

    action = task.get("action")
    description = task.get("description")

    if not isinstance(action, str) or not action.strip():
        raise ValueError("Task action is required.")

    if not isinstance(description, str) or not description.strip():
        raise ValueError("Task description is required.")

    approval_id = str(uuid.uuid4())

    created_at = datetime.now(timezone.utc)
    expires_at = created_at + timedelta(
        minutes=APPROVAL_EXPIRY_MINUTES
    )

    approval = {
        "approval_id": approval_id,
        "task": dict(task),
        "status": "pending",
        "created_at": created_at.isoformat(),
        "expires_at": expires_at.isoformat()
    }

    _pending_approvals[approval_id] = approval

    return dict(approval)


def get_approval_request(approval_id: str) -> dict | None:
    """
    Retrieve an approval request.
    """

    if not isinstance(approval_id, str):
        return None

    approval = _pending_approvals.get(approval_id)

    if approval is None:
        return None

    _expire_approval(approval)

    result = dict(approval)
    result["task"] = dict(approval["task"])

    return result


def _expire_approval(approval: dict) -> None:
    """
    Mark an expired pending request as expired.
    """

    if approval["status"] != "pending":
        return

    expires_at = datetime.fromisoformat(
        approval["expires_at"]
    )

    if datetime.now(timezone.utc) >= expires_at:
        approval["status"] = "expired"


def decide_approval(
    approval_id: str,
    decision: str
) -> dict:
    """
    Approve or reject a pending request.
    """

    if not isinstance(approval_id, str):
        raise ValueError("Invalid approval ID.")

    if not isinstance(decision, str):
        raise ValueError("Decision must be a string.")

    decision = decision.strip().lower()

    if decision not in {"approved", "rejected"}:
        raise ValueError(
            "Decision must be approved or rejected."
        )

    approval = _pending_approvals.get(approval_id)

    if approval is None:
        raise ValueError("Approval request not found.")

    _expire_approval(approval)

    if approval["status"] == "expired":
        raise ValueError("Approval request has expired.")

    if approval["status"] != "pending":
        raise ValueError(
            f"Request already decided: {approval['status']}"
        )

    approval["status"] = decision
    approval["decided_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    result = dict(approval)
    result["task"] = dict(approval["task"])

    return result


def clear_approval_requests() -> None:
    """
    Clear all approval requests.

    Intended for testing and development.
    """

    _pending_approvals.clear()
