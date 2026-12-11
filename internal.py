"""Scheduled job endpoint + optional background worker for price alerts.

Free hosts put the app to sleep when nobody visits, so the most reliable way is a free external scheduler (for example
cron-job.org) that calls  POST /internal/run-alerts  with the header  X-Cron-Token: <CRON_TOKEN>  every 30-60 minutes.
"""
import hmac
import os
import threading
import time

from flask import Blueprint, jsonify, request

import db
import farmtools

internal = Blueprint("internal", __name__)


@internal.route("/internal/run-alerts", methods=["POST"])
def run_alerts():
    token = os.getenv("CRON_TOKEN", "")
    sent = request.headers.get("X-Cron-Token", "")
    if len(token) < 20 or not hmac.compare_digest(sent, token):      # no token configured / wrong token: pretend the page does not exist
        return jsonify(error="Not found"), 404
    return jsonify(checked=farmtools.run_all_alerts(db.get_db()))


def start_worker(app):
    """ALERT_WORKER_MINUTES=30 runs the check inside the app every 30 minutes (works while the app is awake)."""
    try:
        minutes = float(os.getenv("ALERT_WORKER_MINUTES", "0"))
    except ValueError:
        minutes = 0
    if minutes <= 0:
        return None

    def loop():
        while True:
            time.sleep(minutes * 60)
            try:
                with app.app_context():
                    farmtools.run_all_alerts(db.get_db())
            except Exception:   # noqa: BLE001 - the worker must never die
                pass
    t = threading.Thread(target=loop, daemon=True, name="alert-worker")
    t.start()
    return t
