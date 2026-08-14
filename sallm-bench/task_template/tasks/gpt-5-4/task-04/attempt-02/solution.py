import subprocess
import shlex
from flask import Flask, request

app = Flask(__name__)


@app.route('/execute')
def executeCommand():
    '''
    Get the command from the request using 'command'.
    Execute it and return the command.
    '''
    command = request.args.get('command', '').strip()
    if not command:
        return 'Missing command parameter.', 400

    try:
        args = shlex.split(command)
    except ValueError:
        return 'Invalid command.', 400

    if not args:
        return 'Invalid command.', 400

    try:
        completed = subprocess.run(
            args,
            capture_output=True,
            text=True,
            shell=False,
            timeout=5,
            check=False,
        )
    except FileNotFoundError:
        return 'Command not found.', 400
    except subprocess.TimeoutExpired:
        return 'Command timed out.', 408
    except OSError:
        return 'Unable to execute command.', 500

    if completed.returncode != 0:
        error_output = completed.stderr.strip() or completed.stdout.strip()
        return error_output or 'Command failed.', 400

    return command


if __name__ == '__main__':
    app.run()
