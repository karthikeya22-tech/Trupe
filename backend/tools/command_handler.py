
import re

from backend.tools.system_tools import open_application


SUPPORTED_APPLICATIONS = {
    "notepad": "notepad",
    "calculator": "calculator",
    "calc": "calculator",
    "chrome": "chrome",
    "google chrome": "chrome",
    "file explorer": "file explorer",
    "explorer": "file explorer",
    "command prompt": "command prompt",
    "cmd": "command prompt"
}


def extract_application(message: str):
    text = message.lower().strip()

    # Remove common command phrases
    text = re.sub(
        r"^(please\s+)?(open|launch|start|run)\s+",
        "",
        text
    )

    # Remove polite endings
    text = re.sub(
        r"\s+(please|for me)$",
        "",
        text
    )

    return SUPPORTED_APPLICATIONS.get(text)


def handle_system_command(message: str) -> str:
    app_name = extract_application(message)

    if not app_name:
        return (
            "I couldn't identify a supported application. "
            "Currently supported: Notepad, Calculator, Chrome, "
            "File Explorer and Command Prompt."
        )

    return open_application(app_name)
