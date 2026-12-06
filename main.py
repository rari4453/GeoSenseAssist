import os
import socket

from dotenv import load_dotenv

load_dotenv()

from website import create_app  # noqa: E402

app = create_app()  # gunicorn entry point: gunicorn main:app


def _local_ip():
    try:
        return socket.gethostbyname(socket.gethostname())
    except OSError:
        return "127.0.0.1"


if __name__ == "__main__":
    deployment = os.getenv("FLASK_ENV") == "deployment"
    port = int(os.getenv("PORT", 5000))
    if deployment:
        # Use gunicorn in production (see Procfile); this is only a fallback.
        app.run(host="0.0.0.0", port=port, debug=False)
    else:
        # Debug mode exposes a code-execution console, so only bind to localhost
        # unless HOST is set explicitly (e.g. HOST=0.0.0.0 to test from a phone).
        host = os.getenv("HOST", "127.0.0.1")
        shown = _local_ip() if host == "0.0.0.0" else host
        print(f"Access the app at: http://{shown}:{port}")
        app.run(host=host, port=port, debug=True)
