#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
root=$PWD
mkdir -p data

export EVOTUNE_HOST=127.0.0.1
export EVOTUNE_PORT=8000
export EVOTUNE_DB_URL="sqlite:///$root/data/evotune.db"
export EVOTUNE_CORS_ORIGINS="http://localhost:3000,http://127.0.0.1:3000"
export NEXT_PUBLIC_EVOTUNE_API="http://127.0.0.1:8000"
export NEXT_TELEMETRY_DISABLED=1

if [[ ! -x dashboard/node_modules/.bin/next ]]; then
    npm --prefix dashboard ci
fi

# Give each server a process group so shutdown includes the Next.js worker.
set -m
pids=()
cleanup() {
    for pid in "${pids[@]}"; do
        kill -TERM -- "-$pid" 2>/dev/null || true
    done
    for pid in "${pids[@]}"; do
        wait "$pid" 2>/dev/null || true
    done
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

.venv/bin/python -m evotune.api &
pids+=("$!")
npm --prefix dashboard run dev -- --hostname 127.0.0.1 &
pids+=("$!")
wait -n "${pids[@]}"
