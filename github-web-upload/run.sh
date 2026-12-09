#!/usr/bin/env bash
# Run the built-in demo, or any external Python case with the library importable.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
"$PYTHON" -c 'import sys; sys.exit("Python 3.10+ required") if sys.version_info < (3, 10) else None'
if [[ $# -gt 0 && "$1" == *.py ]]; then
    exec "$PYTHON" "$@"
fi
exec "$PYTHON" -m graphlib_course "$@"
