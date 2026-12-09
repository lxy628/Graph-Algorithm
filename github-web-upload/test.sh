#!/usr/bin/env bash
# No dependencies, installation, or interactive input required.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
"$PYTHON" -c 'import sys; sys.exit("Python 3.10+ required") if sys.version_info < (3, 10) else None'
exec "$PYTHON" "$ROOT/tests/runner.py" "$@"
