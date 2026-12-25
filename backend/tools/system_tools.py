
import subprocess
import platform


def open_application(app_name: str) -> str:
    system = platform.system()

    applications = {
        "notepad": {
            "Windows": ["notepad.exe"]
        },
        "calculator": {
            "Windows": ["calc.exe"]
        },
        "chrome": {
            "Windows": ["cmd", "/c", "start", "", "chrome"]
        },
        "file explorer": {
            "Windows": ["explorer.exe"]
        },
        "command prompt": {
            "Windows": ["cmd.exe"]
        }
    }

    app_name = app_name.lower().strip()

    if app_name not in applications:
        return f"Application '{app_name}' is not supported."

    if system not in applications[app_name]:
        return f"'{app_name}' is not supported on {system}."

    try:
        subprocess.Popen(
            applications[app_name][system]
        )

        return f"Successfully launched {app_name}."

    except FileNotFoundError:
        return f"Could not find {app_name} on this computer."

    except Exception as e:
        return f"Unable to launch {app_name}: {e}"
