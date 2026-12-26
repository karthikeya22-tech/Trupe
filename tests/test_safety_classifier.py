
from backend.brain.safety_classifier import classify_task


def test_low_risk():
    result = classify_task({
        "action": "open_application",
        "description": "Open Notepad"
    })

    assert result["risk_level"] == "low"
    assert result["requires_confirmation"] is False
    print("PASS: Low-risk classification")


def test_medium_risk():
    result = classify_task({
        "action": "file_operation",
        "description": "Download a document"
    })

    assert result["risk_level"] == "medium"
    assert result["requires_confirmation"] is True
    print("PASS: Medium-risk classification")


def test_high_risk():
    result = classify_task({
        "action": "file_operation",
        "description": "Delete an important folder"
    })

    assert result["risk_level"] == "high"
    assert result["requires_confirmation"] is True
    print("PASS: High-risk classification")


def test_unknown_action():
    result = classify_task({
        "action": "execute_script",
        "description": "Run a script"
    })

    assert result["requires_confirmation"] is True
    print("PASS: Unknown-action rejection")


def test_invalid_task():
    try:
        classify_task("Open Chrome")
        assert False, "Invalid task was accepted."
    except ValueError:
        print("PASS: Invalid task rejection")


if __name__ == "__main__":
    print("\nTRUPE Safety Classifier Tests")
    print("-----------------------------")

    test_low_risk()
    test_medium_risk()
    test_high_risk()
    test_unknown_action()
    test_invalid_task()

    print("\nAll Safety Classifier Tests: PASS")
