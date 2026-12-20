#!/usr/bin/env bash
# Run every check, then write the files for JLCPCB to fabrication/. Stops at the first check that fails.
set -uo pipefail
cd "$(dirname "$0")/.."; export PYTHONDONTWRITEBYTECODE=1
export PATH=/usr/bin:$PATH  # the system Python: an active virtual environment may lack Pillow
K=tools/kicad.sh; T=.fab; rm -rf $T; mkdir -p $T/g fabrication
trap 'rm -rf .fab' EXIT

echo "== checks"
declare -A pid
check() { n=$1; shift; "$@" > $T/$n.txt 2>&1 & pid[$n]=$!; }
check netlist    python3 tools/check_nets.py
check parts      python3 tools/check_bom.py
check electrical $K cli sch erc --severity-all --exit-code-violations -o $T/erc.rpt WindPCB.kicad_sch
check design     $K cli pcb drc --schematic-parity --severity-all --exit-code-violations -o $T/drc.rpt WindPCB.kicad_pcb
check board      $K py "$PWD/tools/check_board.py" routed
failed=0
for n in netlist parts electrical design board; do
  if wait "${pid[$n]}"; then echo "ok    $n"; else failed=1; echo "FAIL  $n"; tail -20 $T/$n.txt; cat $T/${n:0:1}rc.rpt 2>/dev/null; fi
done
[ $failed = 0 ] || { echo "Nothing exported."; exit 1; }

echo "== export"
set -e
$K cli pcb export gerbers --layers "F.Cu,GND.Cu,PWR.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts" --subtract-soldermask -o $T/g/ WindPCB.kicad_pcb > $T/gerbers.txt
$K cli pcb export drill --format excellon --excellon-separate-th -o $T/g/ WindPCB.kicad_pcb > $T/drill.txt
rm -f $T/g/*.gbrjob; Z=fabrication/WindPCB_gerbers.zip; mkdir $T/old
# A new gerber file means a new JLCPCB quote, so replace it only if more than the dates changed.
if [ -f $Z ] && unzip -q $Z -d $T/old && diff -rq -I 'CreationDate' -I 'date 20[0-9][0-9]-' $T/old $T/g > /dev/null; then
  echo "gerbers unchanged: file kept"
else
  rm -f $Z; (cd $T/g && zip -qX ../../$Z *); echo "gerbers CHANGED: new file, JLCPCB needs a new quote"
fi
$K cli pcb export pos --format csv --units mm --side both -o $T/pos.csv WindPCB.kicad_pcb > $T/pos.txt
python3 tools/jlc_files.py $T/pos.csv
$K cli sch export pdf -o fabrication/WindPCB_schematic.pdf WindPCB.kicad_sch > $T/pdf.txt &
$K cli pcb export pdf --mode-single --layers "F.Fab,F.Mask,Edge.Cuts" --black-and-white -o fabrication/WindPCB_assembly.pdf WindPCB.kicad_pcb > $T/pdf2.txt &
for s in top bottom; do $K cli pcb render --side $s --width 1800 --height 1400 -o fabrication/WindPCB_$s.png WindPCB.kicad_pcb > $T/$s.txt & done
$K cli pcb render --side top --width 2700 --height 2100 -o $T/large.png WindPCB.kicad_pcb > $T/large.txt &
wait
python3 tools/orientation.py $T/large.png
python3 tools/check_fab.py
