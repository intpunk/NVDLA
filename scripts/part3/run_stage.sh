#!/usr/bin/env bash
# runs inside the PARCC container: run_stage.sh <logname> <command...>  (stdout+stderr -> out/<logname>)
set -u
log=out/$1; shift
mkdir -p out
"$@" > "$log" 2>&1
rc=$?
tail -3 "$log"
exit $rc
