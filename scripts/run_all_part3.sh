#!/usr/bin/env bash
# ESE 5700 Project 2 Part 3 - reproducible sign-off driver (sections 3.1, 3.2, 3.6, 3.7, 3.8).
#
#   ./run_all_part3.sh [--run-id ID] [--stages "s1 s2 ..."] [--db-src DIR] [--force] [--tclk-sweep "..."] [--seeds "1 2 3"]
#
# Stages (default = all, in order):
#   sync       push sources (and, with --db-src, the physical database) to PARCC (never --delete)
#   export     restore out/db/final.enc.dat; Innovus + Quantus extraction -> pnr.v, lvs.v, def, gds, spef
#   info       core box / area / cell inventory from the database
#   sta        make sta  (Tempus on pnr.v + Quantus SPEF) -> sta_metrics.txt, reports, SDF
#   gls        make gls at the SDC period for each seed in --seeds
#   gls_sweep  SDF GLS at shortened periods (--tclk-sweep) to find the failing period
#   gls_power  make gls_power -> out/cmac_gls.vcd
#   power      make power (vector-based) + no-VCD control
#   diag       supplemental diagnostics (SI, view latency, no-OCV, no-parasitics, fast corner, net delays)
#   fetch      copy reports/transcripts back to part3_runs/<run-id>/evidence
#   collect    parse everything -> part3_runs/<run-id>/PART3_RESULTS.json (+ FOM)
# A stage is skipped when the fingerprint of ITS INPUTS (file hashes on PARCC + script hashes)
# equals the one stored from the last successful run. Changing the design invalidates every
# downstream stage automatically because downstream fingerprints include upstream output hashes.
set -uo pipefail
cd "$(dirname "$0")"
RDIR=/vast/projects/radway/ese-5700-fall/maxmalak/project2-part3
HOST=parcc5700
RUN_ID=cand_u70; FORCE=0; DB_SRC=""
STAGES="sync export info sta gls gls_sweep gls_power power diag fetch collect"
SEEDS="1 2"; SWEEP="2.15 2.10 2.05 2.00 1.90 1.80"
while [ $# -gt 0 ]; do case $1 in
  --run-id) RUN_ID=$2; shift 2;; --stages) STAGES=$2; shift 2;; --db-src) DB_SRC=$2; shift 2;;
  --force) FORCE=1; shift;; --tclk-sweep) SWEEP=$2; shift 2;; --seeds) SEEDS=$2; shift 2;;
  *) echo "unknown arg $1"; exit 2;; esac; done
case "$RDIR" in */project2-part3) ;; *) echo "bad remote dir"; exit 1;; esac
STATE=.part3_state/$RUN_ID; mkdir -p $STATE
EVID=part3_runs/$RUN_ID/evidence; mkdir -p $EVID
TCLK=$(awk '/^set CLK_PERIOD/ {print $3}' constraints/cmac_top.sdc)
log() { printf '[%s] %s\n' "$(date +%H:%M:%S)" "$*"; }
rsh() { ssh $HOST "cd $RDIR && $*"; }
rrun() { ./run_part3_remote.sh -l "$RUN_ID:$1" "${@:2}" >/dev/null 2>&1; }       # stage-labelled remote run
lh() { cat "$@" 2>/dev/null | sha256sum | cut -c1-16; }                         # local files hash
rh() { rsh "cat $* 2>/dev/null | sha256sum | cut -c1-16"; }                      # remote files hash
dbh() { rsh "find out/db/final.enc.dat -type f ! -name '*.log' | sort | xargs sha256sum 2>/dev/null | sha256sum | cut -c1-16"; }
SCR_COMMON="$(lh scripts/setup.tcl scripts/mmmc.tcl scripts/qrc.layermap constraints/cmac_top.sdc)"

fp_of() {  # fingerprint of the inputs of stage $1
  case $1 in
    export)    echo "$(dbh) $SCR_COMMON $(lh scripts/innovus.tcl)";;
    info)      echo "$(dbh) $(lh part3/design_info.tcl)";;
    sta)       echo "$(rh out/cmac_top.pnr.v out/cmac_top.spef) $SCR_COMMON $(lh scripts/tempus.tcl scripts/sta_metrics.tcl)";;
    gls)       echo "$(rh out/cmac_top.sdf out/cmac_top.pnr.v) $(lh tb/tb_cmac.sv) $TCLK [$SEEDS]";;
    gls_sweep) echo "$(rh out/cmac_top.sdf out/cmac_top.pnr.v) $(lh tb/tb_cmac.sv part3/gls_sweep.sh) $TCLK [$SWEEP]";;
    gls_power) echo "$(rh out/cmac_top.sdf out/cmac_top.pnr.v) $(lh tb/tb_cmac.sv) $TCLK";;
    power)     echo "$(rh out/cmac_gls.vcd out/cmac_top.spef) $(dbh) $(lh scripts/power.tcl)";;
    diag)      echo "$(rh out/cmac_top.pnr.v out/cmac_top.spef out/reports/sta_setup_worst.rpt) $(lh part3/tempus_diag.tcl part3/tempus_nospef.tcl part3/tempus_fast_diag.tcl part3/mmmc_fast.tcl part3/prep_diag.py)";;
    fetch|collect) echo "$(rh out/reports/sta_metrics.txt out/reports/signoff_power.rpt out/reports/extract/design_info.txt) $(rsh 'ls out/gls_sweep | sha256sum' | cut -c1-16) $(lh part3/collect_results.py part3/path_tables.py part3/spef_compare.py)";;
    *) echo none;; esac; }

run_stage() {
  local s=$1 fp; fp=$(fp_of $s)
  if [ $FORCE = 0 ] && [ -f $STATE/$s.fp ] && [ "$(cat $STATE/$s.fp)" = "$fp" ]; then log "SKIP  $s (inputs unchanged)"; return 0; fi
  log "RUN   $s"
  case $s in
    sync)      ./sync_part3_to_parcc.sh ${DB_SRC:+--with-db} >/dev/null 2>&1 ;;
    export)    rrun export -c 8 make pnr STAGES=export ;;
    info)      rrun info innovus -no_gui -batch -files part3/design_info.tcl -log out/design_info ;;
    sta)       rrun sta make sta ;;
    gls)       for sd in $SEEDS; do rrun gls_s$sd part3/gls_sweep.sh $sd $TCLK; done ;;
    gls_sweep) rrun gls_sweep part3/gls_sweep.sh 1 $SWEEP ;;
    gls_power) rrun gls_power part3/run_stage.sh gls_power.log make gls_power ;;
    power)     rrun power make power
               rrun power_ctrl innovus -no_gui -batch -files part3/power_vectorless_control.tcl -log out/power_control ;;
    diag)      diag_stage ;;
    fetch)     fetch_stage ;;
    collect)   collect_stage ;;
  esac
  local rc=$?
  if [ $rc = 0 ]; then echo "$fp" > $STATE/$s.fp; else log "FAILED $s rc=$rc"; return $rc; fi
}

diag_stage() {
  mkdir -p $EVID/prep
  rsync -a $HOST:$RDIR/out/reports/sta_setup_worst.rpt $EVID/prep/ || return 1
  python3 -I part3/prep_diag.py $EVID/prep/sta_setup_worst.rpt $EVID/prep || return 1
  rsync -a $EVID/prep/path_pairs.txt $EVID/prep/endpoint.txt $HOST:$RDIR/part3/ || return 1
  LAT=out/db/final.enc.dat/mmmc/views/view_tt/latency.sdc
  EP="$(cat $EVID/prep/endpoint.txt)"
  for v in latency si noocv; do
    [ $v = latency ] && ! rsh "test -f $LAT" && continue
    rrun diag_$v env DIAG_VARIANTS=$v DIAG_LATENCY_FILE=$LAT tempus -no_gui -batch -files part3/tempus_diag.tcl -log out/diag_$v
    rsh "mkdir -p out/diag_keep && rm -rf out/diag_keep/$v && mv out/diag/$v out/diag_keep/$v"
  done
  rrun diag_fast tempus -no_gui -batch -files part3/tempus_fast_diag.tcl -log out/diag_fast_tempus
  rsync -a $HOST:$RDIR/out/diag_fast/hold_endpoints_fast.rpt $EVID/prep/ || return 1
  python3 -I part3/hold_corner_compare.py --list $EVID/prep/hold_endpoints_fast.rpt $EVID/prep/ep_top20.txt || return 1
  rsync -a $EVID/prep/ep_top20.txt $HOST:$RDIR/part3/ || return 1
  rrun diag_free env DIAG_VARIANTS="pathnets endpoint holdlist hold_ep" DIAG_LATENCY_FILE=none DIAG_PAIRS_FILE=part3/path_pairs.txt DIAG_ENDPOINT="$EP" DIAG_EP_FILE=part3/ep_top20.txt tempus -no_gui -batch -files part3/tempus_diag.tcl -log out/diag_free
  rsh "for v in pathnets endpoint holdlist hold_ep; do rm -rf out/diag_keep/\$v; mv out/diag/\$v out/diag_keep/\$v; done; rm -rf out/diag; mv out/diag_keep out/diag"
  rrun diag_nospef env DIAG_ENDPOINT="$EP" tempus -no_gui -batch -files part3/tempus_nospef.tcl -log out/diag_nospef
}

fetch_stage() {
  local R=$HOST:$RDIR/out
  mkdir -p $EVID/{sta,extract,spef,gls,power,logs,netlist,sdf}
  rsync -a $R/reports/sta_* $EVID/sta/
  rsync -a --exclude '*.spef' $R/reports/extract/ $EVID/extract/
  rsync -a $R/cmac_top.spef $EVID/spef/cmac_top.quantus.spef
  rsync -a $R/reports/extract/cmac_top.innovus.spef $EVID/spef/
  rsync -a $R/cmac_top.pnr.v $EVID/netlist/; rsync -a $R/cmac_top.sdf $EVID/sdf/
  rsync -a $R/reports/signoff_power*.rpt $R/reports/control $EVID/power/ --exclude signoff_power_cells.rpt
  rsync -a $R/power.log1 $R/power.log $R/innovus.log $R/tempus.log* $EVID/logs/ 2>/dev/null
  rsync -a $R/diag $R/diag_nospef $R/diag_fast $EVID/ 2>/dev/null
  rsh "cd out && mkdir -p gls_sweep_excerpt && for f in gls_sweep/*.log; do b=\$(basename \$f); { echo \"### EXCERPT of \$f (\$(stat -c %s \$f) bytes, sha256 \$(sha256sum \$f | cut -c1-16))\"; grep -a -v RECREM \$f | head -25; grep -a -m3 -A5 'Timing violation' \$f; grep -a -m5 'ERROR @' \$f; grep -a 'RECREM' \$f | wc -l | sed 's/^/(RECREM annotation warnings suppressed: /;s/\$/)/'; grep -a 'tb_cmac:\|SDF statistics\|Annotated' \$f; } > gls_sweep_excerpt/\$b; done"
  rsync -a $R/gls_sweep_excerpt/ $EVID/gls/
  rsync -a $R/gls_power.log $EVID/gls/gls_power_stdout.txt 2>/dev/null
  python3 -I part3/hold_corner_compare.py $EVID/diag_fast/hold_endpoints_fast.rpt $EVID/diag/hold_ep/slow_slack_of_fast_critical.txt $EVID/extract/hold_corner_compare.json
  python3 -I part3/spef_compare.py --a $EVID/spef/cmac_top.innovus.spef --b $EVID/spef/cmac_top.quantus.spef --nets $EVID/prep/path_nets.txt --out $EVID/extract/spef_compare.json >/dev/null
}

collect_stage() {
  python3 -I part3/collect_results.py --evid $EVID --part1 part1_evidence --sdc constraints/cmac_top.sdc --out part3_runs/$RUN_ID/PART3_RESULTS.json \
     --label "$RUN_ID" && cp part3_runs/$RUN_ID/PART3_RESULTS.json PART3_RESULTS.json
}

log "run-id=$RUN_ID  period=${TCLK} ns  stages: $STAGES"
for s in $STAGES; do run_stage $s || exit 1; done
log "done. results: part3_runs/$RUN_ID/PART3_RESULTS.json"
