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
grep -q 130306 site/docs/reference.md && grep -q 130900 site/docs/reference.md || fail "reference: PGNs missing"
! grep -rqE '128259|boat speed|TWS' site/docs/*.md || fail "correction table still described as true wind"
grep -q 'half the difference' site/docs/calibrate.md || fail "calibrate: tack tuning rule missing"
grep -qi apache site/docs/reference.md || fail "reference: licence missing"
# app page (Task 4)
for n in wind calibration adjust correction settings devices; do
  [ -s "site/docs/img/app/$n.png" ] || fail "missing screenshot $n.png"
  grep -q "img/app/$n.png" site/docs/app.md || fail "app.md does not show $n.png"
done
for n in Wind Correction; do
  grep -q "<figcaption>$n page (sample data)</figcaption>" site/docs/app.md || fail "app.md: $n is sample data and must say so"
done
[ "$(grep -c 'page (sample data)' site/docs/app.md)" = 2 ] || fail "app.md: a real screenshot is captioned as sample data"
# final review fixes
grep -q 'U1 is wired backwards' site/docs/build-board.md || fail "C1: U1 reversed power pins not warned"
grep -q 'TODO (owner): publish the app' site/docs/app.md || fail "I2: missing app release TODO"
! grep -q '0.1.0' site/docs/app.md || fail "I2: app.md cites a release that does not exist"
grep -q 'positive dA moves the angle away from the bow' site/docs/calibrate.md || fail "I3: sign rule missing"
grep -qE '^ *10\.0, 40, -6\.0' site/docs/calibrate.md || fail "I3: example row not negative"
grep -q 'without the XIAO' site/docs/build-board.md || fail "I4: trimpot safe-setup step missing"
! grep -qi 'factory reset' site/docs/calibrate.md || fail "I5: calibrate.md points to X"
grep -q 'not available in the app' site/docs/reference.md || fail "I5: X scope not described"
! grep -q 'Remove it to run the board from USB' site/docs/build-board.md || fail "I6: unverified JP4 claim"
grep -qi 'no reverse-polarity protection' site/docs/wiring.md || fail "I7: J6 polarity warning missing"
! grep -q 'WindSensor' site/docs/app.md || fail "default BLE name is Wind"
grep -q 'N2KWind' site/docs/app.md || fail "launcher name N2KWind missing"
! grep -q 'stays quiet' site/docs/flash.md || fail "tracing is on at boot"
! grep -q 'Commit\*\* applies it right away' site/docs/calibrate.md || fail "Commit described wrongly"
! grep -q 'unless the board is at a backbone end' site/docs/reference.md || fail "termination advice inconsistent"
! grep -q 'delete that line' site/docs/flash.md || fail "deleting upload_port breaks monitor_port"
echo "ALL CHECKS PASSED"
