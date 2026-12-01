#!/usr/bin/env bash
# Plays every tests/play/*.steps file headless against the pinned engine.
#   tests/play.sh [path/to/sindri] [shots dir]
# A steps file is play steps separated by whitespace; `#` starts a comment.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
sindri="${1:-sindri}"
shots="${2:-$here/target/shots}"
mkdir -p "$shots"
failed=0
for file in "$here"/tests/play/*.steps; do
  name="$(basename "$file" .steps)"
  steps="$(sed 's/#.*//' "$file" | tr '\n' ' ')"
  scene=(--scene classic.scene)
  if [[ "$name" == regions ]]; then scene=(); fi
  if "$sindri" play run "$here" "${scene[@]}" --steps "$steps" --track camera --size 1280x720 \
       --shots "$shots/$name" --format json >"$shots/$name.json"; then
    echo "pass $name"
  else
    echo "FAIL $name"
    python3 - "$shots/$name.json" <<'PY' || cat "$shots/$name.json"
import json, sys
report = json.load(open(sys.argv[1]))
for e in report.get("expectations", []):
    if not e["passed"]:
        print(f"  frame {e['frame']}: {e['step']} (was {e['actual']})")
for kind in ("failures", "problems"):
    events = report.get(kind, [])
    for e in events[:5]:
        print(f"  {kind} frame {e['frame']}: {e['message']}")
    if len(events) > 5:
        print(f"  ... and {len(events) - 5} more {kind}")
if report.get("stopped"):
    print(f"  stopped: {report['stopped']}")
PY
    failed=1
  fi
done
if ! python3 "$here/tests/dense_reload.py" "$sindri" "$shots"; then
  failed=1
fi
exit "$failed"
