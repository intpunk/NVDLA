# RERUN_GUIDE — regenerating the Part 3 measurements on a new design

Everything runs from the Part 3 workspace on the local machine; Cadence jobs go through Slurm via `run_part3_remote.sh`
(no login-node tool runs). Remote directory (hard-wired and checked): `/vast/projects/radway/ese-5700-fall/maxmalak/project2-part3`.

## One command
```bash
./run_all_part3.sh --run-id final                       # all stages, resume-aware
./run_all_part3.sh --run-id final --stages "sta gls gls_power power fetch collect"   # analysis only (design unchanged, settings changed)
./run_all_part3.sh --run-id final --force --stages sta  # force one stage
./run_all_part3.sh --run-id final --seeds "1 2 3" --tclk-sweep "2.15 2.10 2.05 2.0"
```
Stages: `sync export info sta gls gls_sweep gls_power power diag fetch collect`.

## New design from Mohamed
1. Put the saved database where the flow expects it: `out/db/final.enc.dat` (+ `final.enc`) on PARCC. Either copy it there yourself, or place it locally and run `./run_all_part3.sh --db-src <dir containing db/ and reports/> --stages sync` (the sync script never uses `--delete`; edit `U70` in `sync_part3_to_parcc.sh` or copy to `incoming/part2_verified/experiments/u70/out`).
   If you only have a *route* database (no finish stage), run Mohamed's finish first: `make pnr STAGES=finish` (it now includes the Quantus extraction + exports, `TODO(3.1)`).
2. If the period changed edit ONLY `set CLK_PERIOD` in `constraints/cmac_top.sdc`. The driver reads the period from the SDC (`make` does the same for `TCLK`).
3. `./run_all_part3.sh --run-id final`.
4. Results: `part3_runs/final/PART3_RESULTS.json` (copied to `PART3_RESULTS.json`), evidence in `part3_runs/final/evidence/`. Build the report: `python3 part3/build_report.py part3_runs/final deliverables_build` and `python3 part3/build_docs.py part3_runs/final <dir>`.

## What invalidates what (fingerprints in `.part3_state/<run-id>/`)
| Changed input | Stages re-run |
|---|---|
| `out/db/final.enc.dat`, `scripts/innovus.tcl`, setup/mmmc/layermap/SDC | export, info, then everything below |
| `out/cmac_top.pnr.v` or `.spef` (i.e. any new export), `scripts/tempus.tcl`, `sta_metrics.tcl` (never edit) | sta, gls*, power, diag, fetch, collect |
| `out/cmac_top.sdf` or testbench, TCLK, seeds | gls, gls_sweep, gls_power, power |
| `scripts/power.tcl`, VCD | power |
| analysis settings only (`tempus.tcl`) | sta → gls → gls_power → power → collect (design stages skipped) |
Preliminary and final results are separate because every `--run-id` has its own state, evidence and results directories (the remote `out/` holds the latest run; `fetch` snapshots it).

## Quick manual sequence (no driver)
```bash
./run_part3_remote.sh make pnr STAGES=export     # exports + Quantus SPEF  (Innovus)
./run_part3_remote.sh make sta                   # Tempus -> out/reports/sta_metrics.txt, out/cmac_top.sdf
./run_part3_remote.sh make gls SEED=1            # SDF GLS ; also SEED=2, and TCLK=<ns> for the failing-period sweep
./run_part3_remote.sh make gls_power             # out/cmac_gls.vcd (~130 MB, stays on PARCC)
./run_part3_remote.sh make power                 # out/reports/signoff_power*.rpt
python3 tools/fom.py --tclk <T> --area <core um2> --power <mW>     # or: make fom AREA=... POWER=...
```
Core area: `part3/design_info.tcl` (read-only, writes `out/reports/extract/design_info.txt`).

## Rules the scripts obey
`scripts/sta_metrics.tcl`, the testbench, the reference model, `mmmc.tcl`, `setup.tcl` and the SDC (except `CLK_PERIOD`) are never modified; no false paths, multicycle paths, case analysis or relaxed uncertainty; propagated clock after CTS is the only constraint change. Diagnostics (`part3/tempus_diag.tcl`, `tempus_nospef.tcl`, `tempus_fast_diag.tcl`) are supplemental and write to separate `out/diag*` directories.

## Note on the report text
`part3/build_report.py` fills every table and number from `PART3_RESULTS.json`/evidence, but some sentences are design-specific narrative (endpoint names such as `st3_2277_reg`, cell counts such as 4,746, the GLS first-failure discussion, the CCOpt-latency explanation). Re-read the narrative before reusing the report for a different design.
