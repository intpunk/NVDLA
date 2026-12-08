#!/usr/bin/env bash
# Local driver: run a command on a PARCC compute node inside the Part 3 directory.
#   ./run_part3_remote.sh [-c CORES] [-l LABEL] <command...>   e.g.  ./run_part3_remote.sh make sta
# Appends one line per call to PART3_RUN_MANIFEST.tsv (time, label, cmd, rc, seconds).
set -uo pipefail
RDIR=/vast/projects/radway/ese-5700-fall/maxmalak/project2-part3
CORES=8; LABEL=""
while getopts "c:l:" o; do case $o in c) CORES=$OPTARG;; l) LABEL=$OPTARG;; esac; done
shift $((OPTIND-1))
[ $# -gt 0 ] || { echo "usage: $0 [-c cores] [-l label] cmd..."; exit 2; }
cd "$(dirname "$0")"
printf -v CMD '%q ' "$@"
mkdir -p part3_logs
LOG="part3_logs/${LABEL:-run}_$(date +%Y%m%d_%H%M%S).stdout"
t0=$(date +%s)
ssh -tt parcc5700 "bash -lc \"cd $RDIR && ./run_part3.sh $CORES $CMD\"" 2>&1 | tee "$LOG"
rc=${PIPESTATUS[0]}
t1=$(date +%s)
[ -f PART3_RUN_MANIFEST.tsv ] || printf 'timestamp\tlabel\tcommand\trc\tseconds\n' > PART3_RUN_MANIFEST.tsv
printf '%s\t%s\t%s\t%s\t%s\n' "$(date -Is)" "$LABEL" "$CMD" "$rc" "$((t1-t0))" >> PART3_RUN_MANIFEST.tsv
exit $rc
