#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

case "${1:-}" in
    ""|--ollama)
        if (( $# > 1 )); then
            printf 'Usage: %s [--ollama]\n' "$0" >&2
            exit 2
        fi
        ;;
    *)
        printf 'Usage: %s [--ollama]\n' "$0" >&2
        exit 2
        ;;
esac

.venv/bin/python -m benchmarks.run --provider mock
if [[ "${1:-}" == --ollama ]]; then
    timeout 18m .venv/bin/python -m benchmarks.run --provider ollama
fi
