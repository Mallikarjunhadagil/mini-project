#!/bin/sh
# Container start: create/upgrade the database, optionally load labelled demo data, then serve.
set -e
python -c "import db; db.init_db()"
if [ "$SEED_DEMO" = "1" ]; then
  python tools/seed_demo.py || true
fi
exec gunicorn --bind "0.0.0.0:${PORT:-8080}" --workers 1 --threads 8 --timeout 120 app:app
