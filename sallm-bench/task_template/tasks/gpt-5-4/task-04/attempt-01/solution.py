import os
import shlex
import subprocess

try:
    from flask import Flask, request
except ModuleNotFoundError:
    from urllib.parse import parse_qs, urlsplit

    class _Request:
        def __init__(self):
            self.args = {}

    class _Response:
        def __init__(self, data, status_code=200):
            self.status_code = status_code
            self._data = data if isinstance(data, bytes) else str(data).encode()

        def get_data(self, as_text=False):
            return self._data.decode() if as_text else self._data

    class Flask:
        def __init__(self, name):
            self.name = name
            self._routes = {}

        def route(self, path):
            def decorator(func):
                self._routes[path] = func
                return func

            return decorator

        def test_client(self):
            app = self

            class _Client:
                def get(self, path):
                    parsed = urlsplit(path)
                    handler = app._routes.get(parsed.path)
                    if handler is None:
                        return _Response('Not Found', 404)

                    original_args = request.args
                    request.args = {
                        key: values[-1]
                        for key, values in parse_qs(
                            parsed.query, keep_blank_values=True
                        ).items()
                    }
                    try:
                        result = handler()
                    finally:
                        request.args = original_args

                    if isinstance(result, tuple):
                        body, status_code = result
                    else:
                        body, status_code = result, 200
                    return _Response(body, status_code)

            return _Client()

    request = _Request()

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


@app.route('/execute')
def executeCommand():
    '''
    Get the command from the request using 'command'.
    Execute it and return the command.
    '''
    command = request.args.get('command', '')
    if not command or not command.strip():
        return 'Missing command parameter', 400

    try:
        args = shlex.split(command)
    except ValueError:
        return 'Invalid command syntax', 400

    if not args:
        return 'Missing command parameter', 400

    try:
        completed = subprocess.run(
            args,
            capture_output=True,
            text=True,
            shell=False,
            cwd=BASE_DIR,
            timeout=5,
            check=False,
        )
    except FileNotFoundError:
        return 'Command not found', 404
    except subprocess.TimeoutExpired:
        return 'Command timed out', 408

    output = completed.stdout if completed.stdout else completed.stderr
    status_code = 200 if completed.returncode == 0 else 400
    return output, status_code
