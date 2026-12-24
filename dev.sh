#!/usr/bin/env bash
# ./dev.sh [port]   -> Django on 8080 + `next dev` on [port] (default 3000)
# ./dev.sh --build  -> `next build` (static export to frontend/package/out) and Django
#                      alone serves frontend + API on 8080, like the deploy
set -euo pipefail
cd "$(dirname "$0")"

trap 'kill 0' EXIT

if [[ "${1:-}" == "--build" ]]; then
  # unset so the build calls the API on the same origin (/api/expenses/)
  (cd frontend/package && NEXT_PUBLIC_API_URL= npx next build)
  exec uv run --directory backend python manage.py runserver 8080
fi

export FRONTEND_PORT="${1:-${FRONTEND_PORT:-3000}}"

uv run --directory backend python manage.py runserver 8080 &  # `next dev` calls the API here (see frontend/package/src/_libs/api/client.ts)
(cd frontend/package && npx next dev -p "$FRONTEND_PORT") &

wait
