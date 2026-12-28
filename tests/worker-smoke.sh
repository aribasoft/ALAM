#!/bin/sh
# Use only with the isolated development broker.
set -eu
cd "$(dirname "$0")/../backend"
export DJANGO_SETTINGS_MODULE=config.settings.dev
queue="smoke-$$"
.venv/bin/celery -A config worker -Q "$queue" -P solo --without-gossip --without-mingle --without-heartbeat &
worker=$!
trap 'kill "$worker" 2>/dev/null || true; wait "$worker" || true' EXIT
.venv/bin/python manage.py shell -c "from api.tasks import smoke; assert smoke.apply_async(queue='$queue').get(timeout=15)=='ok'"
