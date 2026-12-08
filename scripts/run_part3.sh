#!/usr/bin/env bash
# Runs on the PARCC login node: wraps one command in srun + the Cadence container.
# usage: ./run_part3.sh <cores> <command...>      (cwd forced to the Part 3 dir)
set -euo pipefail
export PATH="/cm/local/apps/slurm/current/bin:/vast/parcc/sw/bin:$PATH"
RDIR=/vast/projects/radway/ese-5700-fall/maxmalak/project2-part3
cd "$RDIR"
CORES="$1"; shift
srun -A radway-ese-5700-fall -p genoa-std-mem -c "$CORES" --time=04:00:00 \
  --job-name="p3_${1##*/}" \
  --container-image=/vast/projects/radway/cad-tools/cad-container-image-slurm-latest.sqsh \
  --container-mounts=/vast/projects/radway:/vast/projects/radway \
  --container-workdir="$RDIR" \
  bash -lc '
    source /vast/projects/radway/cad-tools/etc/cad-container-shell-init.sh
    module load xcelium conformal tempus genus innovus quantus pegasus
    exec "$@"
  ' bash "$@"
