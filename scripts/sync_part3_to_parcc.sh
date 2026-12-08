#!/usr/bin/env bash
# Safe (non-destructive, no --delete) sync of the Part 3 workspace to PARCC.
# Destination is hard-wired to the Part 3 directory and verified before use.
set -euo pipefail
HOST=parcc5700
RDIR=/vast/projects/radway/ese-5700-fall/maxmalak/project2-part3
case "$RDIR" in */project2-part3) ;; *) echo "refusing: bad destination $RDIR"; exit 1;; esac
cd "$(dirname "$0")"
[ -d rtl ] && [ -d scripts ] || { echo "run from the Part 3 workspace"; exit 1; }
rr() { rsync -av --itemize-changes "$@"; }
# source + flow files (small)
for d in rtl scripts constraints tb ref tools tools_part3 part3; do
  [ -d "$d" ] && rr "$d/" "$HOST:$RDIR/$d/"
done
rr Makefile README.md run_part3.sh "$HOST:$RDIR/"
# Mohamed's selected 70% checkpoint (read-only provenance copy of the archive contents)
U70=incoming/part2_verified/experiments/u70/out
if [ "${1:-}" = "--with-db" ]; then
  ssh "$HOST" "mkdir -p $RDIR/out/db $RDIR/out/reports_part2_u70"
  rr "$U70/db/" "$HOST:$RDIR/out/db/"
  rr "$U70/reports/" "$HOST:$RDIR/out/reports_part2_u70/"
fi
echo "Part 3 sources synchronized to $HOST:$RDIR"
