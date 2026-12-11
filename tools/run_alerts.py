"""Check all price alerts once (for Windows Task Scheduler / cron).  Run:  python tools/run_alerts.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as app_module  # noqa: E402
import db  # noqa: E402
import farmtools  # noqa: E402

with app_module.app.app_context():
    print("Checked alerts of", farmtools.run_all_alerts(db.get_db()), "farmers")
