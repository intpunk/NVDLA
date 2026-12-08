#!/usr/bin/env bash
# usage: part3/gls_sweep.sh <seed> <tclk> [<tclk> ...]
# Runs `make gls SEED=<seed> TCLK=<t>` for each period (same routed netlist and
# SDF), keeps the full transcript of each run in out/gls_sweep/ and prints a
# one-line verdict per run.  Runs inside the container (called by run_part3.sh).
set -u
seed=$1; shift
mkdir -p out/gls_sweep
for t in "$@"; do
  log=out/gls_sweep/gls_seed${seed}_tclk${t}.log
  make gls SEED=$seed TCLK=$t > $log 2>&1
  verdict=$(grep -a -E "tb_cmac: (PASS|FAIL)" $log | tail -1)
  nerr=$(grep -a -c "ERROR @" $log)
  nviol=$(grep -a -c -i "timing violation\|\*W,TCHKVIO\|\$setuphold\|\$setup\|\$hold\|\$recovery\|\$removal\|\$width" $log)
  echo "RESULT seed=$seed tclk=$t verdict=[$verdict] tb_errors=$nerr timing_check_msgs=$nviol"
done
