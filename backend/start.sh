#!/bin/sh
set -eu
alembic -c backend/alembic.ini upgrade head
escuta init-storage
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
