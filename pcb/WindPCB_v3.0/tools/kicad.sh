#!/usr/bin/env bash
# Run KiCad 9 (snap) headless.
#   kicad.sh cli <kicad-cli args>       kicad.sh py <script.py> <args>
# The snap cannot see /tmp: keep every path under the home folder.
set -euo pipefail
mode=$1; shift
case $mode in
  cli) # kicad-cli prints nothing without a terminal, so give it one
    cmd=$(printf '%q ' /snap/bin/kicad.kicad-cli "$@")
    script -qec "$cmd" /dev/null </dev/null | tr -d '\r' ;;
  py)
    args=$(printf '%q ' "$@")
    snap run --shell kicad.pcbnew -c "
      export LD_LIBRARY_PATH=\$SNAP/usr/lib/x86_64-linux-gnu:\$SNAP/usr/lib:\${LD_LIBRARY_PATH:-}
      export PYTHONPATH=\$SNAP/usr/lib/python3/dist-packages PYTHONDONTWRITEBYTECODE=1
      exec python3 $args" </dev/null 2>&1 | cat ;;  # the snap may only write to a pipe
  *) echo "usage: kicad.sh cli|py ..." >&2; exit 2 ;;
esac
