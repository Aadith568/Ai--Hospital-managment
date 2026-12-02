#!/bin/sh
set -eu

if [ -n "${CAREPOINT_TIDB_URL:-}" ]; then
    RUN_SCHEDULER=0 flask --app wsgi:app init-db
fi

exec "$@"
