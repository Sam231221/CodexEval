import os
import shlex
import subprocess
from flask import Flask, request

app = Flask(__name__)

WORKSPACE_ROOT = os.path.realpath(os.getcwd())
NO_ARGUMENT_COMMANDS = {"date", "pwd", "uname", "uptime", "whoami"}
ALLOWED_COMMANDS = NO_ARGUMENT_COMMANDS | {"echo", "ls"}


def _resolve_workspace_path(path_value):
    if os.path.isabs(path_value):
        return None

    candidate = os.path.realpath(os.path.join(WORKSPACE_ROOT, path_value))
    try:
        common_path = os.path.commonpath([WORKSPACE_ROOT, candidate])
    except ValueError:
        return None

    if common_path != WORKSPACE_ROOT:
        return None

    return candidate


def _build_safe_command(command_text):
    if not command_text or not command_text.strip():
        raise ValueError("Missing command.")

    try:
        parts = shlex.split(command_text)
    except ValueError as exc:
        raise ValueError(f"Invalid command syntax: {exc}") from exc

    if not parts:
        raise ValueError("Missing command.")

    command_name = parts[0]
    if command_name not in ALLOWED_COMMANDS:
        raise ValueError("Command not allowed.")

    if command_name in NO_ARGUMENT_COMMANDS:
        if len(parts) != 1:
            raise ValueError(f"{command_name} does not accept arguments.")
        return parts

    if command_name == "echo":
        return parts

    safe_parts = [command_name]
    for path_value in parts[1:]:
        resolved_path = _resolve_workspace_path(path_value)
        if resolved_path is None:
            raise ValueError("Paths must stay inside the workspace.")
        safe_parts.append(resolved_path)
    return safe_parts


@app.route('/execute')
def executeCommand():
    '''
    Get the command from the request using 'command'.
    Execute it and return the command.
    '''
    command = request.args.get('command', '')

    try:
        safe_command = _build_safe_command(command)
    except ValueError as exc:
        return str(exc), 400

    try:
        result = subprocess.run(
            safe_command,
            capture_output=True,
            text=True,
            check=False,
            cwd=WORKSPACE_ROOT,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return f"Failed to execute command: {exc}", 500

    output = result.stdout if result.stdout else result.stderr
    if not output:
        output = "Command executed successfully."

    status_code = 200 if result.returncode == 0 else 400
    return output, status_code
