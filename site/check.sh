#!/usr/bin/env bash
# Builds the site strictly and checks the content rules from the design.
set -euo pipefail
export NO_MKDOCS_2_WARNING=1
cd "$(dirname "$0")/.."
fail() { echo "CHECK FAILED: $*" >&2; exit 1; }

[ -d site/.venv ] || python3 -m venv site/.venv
site/.venv/bin/pip install -q -r site/requirements.txt
# no -q: quiet mode stops mkdocs counting warnings, so --strict would never fail
site/.venv/bin/mkdocs build --strict -f site/mkdocs.yml 2>&1 | { grep -vE '^INFO' || true; }
! find site/site -path '*superpowers*' | grep -q . || fail "internal docs/superpowers published"
# hardware pages (Task 2)
grep -q '!!! danger' site/docs/build-board.md || fail "build-board: no danger box"
grep -qi 'terminat' site/docs/build-board.md || fail "build-board: termination not covered"
grep -qi 'swap' site/docs/wiring.md && grep -qi 'green' site/docs/wiring.md || fail "wiring: green/blue swap test missing"
# firmware pages (Task 3)
grep -q 'esp32-c3-seeed_1_0' site/docs/flash.md || fail "flash: v1.0 env missing"
! grep -q 'seeed_2_0' site/docs/flash.md || fail "flash: mentions the v2.0 env"
grep -q 130306 site/docs/reference.md && grep -q 128259 site/docs/reference.md || fail "reference: PGNs missing"
grep -qi apache site/docs/reference.md || fail "reference: licence missing"
# app page (Task 4)
for n in wind calibration adjust correction settings; do
  [ -s "site/docs/img/app/$n.png" ] || fail "missing screenshot $n.png"
  grep -q "img/app/$n.png" site/docs/app.md || fail "app.md does not show $n.png"
done
grep -qi 'sample data' site/docs/app.md || fail "app.md: screenshots not captioned as sample data"
echo "ALL CHECKS PASSED"
