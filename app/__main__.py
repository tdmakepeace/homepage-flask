"""Entry point for running the Flask app locally."""

import os

# Lets the office-temperature collector skip the debug-reloader parent process.
os.environ.setdefault("HOMEPAGE_DEBUG", "1")

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True, threaded=True)
