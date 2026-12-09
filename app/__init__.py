"""Flask application factory."""

import atexit
import logging

from flask import Flask

from app import db
from app.office_temp import start_collector
from app.routes import main_bp
from app.scheduler import ensure_today_history, start_scheduler, stop_scheduler

logging.basicConfig(level=logging.INFO)


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False

    db.init_db()

    app.register_blueprint(main_bp)

    with app.app_context():
        ensure_today_history()
        start_scheduler()
        start_collector()

    atexit.register(stop_scheduler)

    return app
