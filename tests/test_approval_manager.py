
from datetime import datetime, timedelta, timezone

from backend.brain.approval_manager import (
    create_approval_request,
    get_approval_request,
    decide_approval,
    clear_approval_requests
)


def test_create_approval():
    clear_approval_requests()

    task = {
        "action": "delete_file",
        "description": "Delete an old document"
    }

    approval = create_approval_request(task)

    assert approval["status"] == "pending"
    assert approval["approval_id"]
    assert approval["task"] == task

    print("PASS: Approval request creation")


def test_approve_request():
    clear_approval_requests()

    approval = create_approval_request({
        "action": "send_email",
        "description": "Send an email"
    })

    result = decide_approval(
        approval["approval_id"],
        "approved"
    )

    assert result["status"] == "approved"
    assert result["decided_at"]

    print("PASS: Approval decision")


def test_reject_request():
    clear_approval_requests()

    approval = create_approval_request({
        "action": "delete_file",
        "description": "Delete a file"
    })

    result = decide_approval(
        approval["approval_id"],
        "rejected"
    )

    assert result["status"] == "rejected"

    print("PASS: Rejection decision")


def test_duplicate_decision():
    clear_approval_requests()

    approval = create_approval_request({
        "action": "send_email",
        "description": "Send an email"
    })

    decide_approval(
        approval["approval_id"],
        "approved"
    )

    try:
        decide_approval(
            approval["approval_id"],
            "rejected"
        )
        assert False, "Duplicate decision was accepted."

    except ValueError as error:
        assert "already decided" in str(error)

    print("PASS: Duplicate decision prevention")


def test_expired_request():
    clear_approval_requests()

    approval = create_approval_request({
        "action": "delete_file",
        "description": "Delete a file"
    })

    # Import the approval manager module.
    from backend.brain import approval_manager

    # Force the expiry timestamp into the past.
    approval_manager._pending_approvals[
        approval["approval_id"]
    ]["expires_at"] = (
        datetime.now(timezone.utc) - timedelta(minutes=1)
    ).isoformat()

    result = get_approval_request(
        approval["approval_id"]
    )

    assert result["status"] == "expired"

    print("PASS: Approval expiration")


def test_invalid_approval():
    try:
        decide_approval("invalid-id", "approved")
        assert False, "Invalid approval was accepted."

    except ValueError as error:
        assert "not found" in str(error)

    print("PASS: Invalid approval rejection")


if __name__ == "__main__":
    print("\nTRUPE Approval Manager Tests")
    print("----------------------------")

    test_create_approval()
    test_approve_request()
    test_reject_request()
    test_duplicate_decision()
    test_expired_request()
    test_invalid_approval()

    print("\nAll Approval Manager Tests: PASS")
