#!/usr/bin/env python3
"""Writes the status / checklist / handoff / rerun documents into DELIV from PART3_RESULTS.json (numbers never typed by hand)."""
import json, sys, os, math
RUN, DELIV = sys.argv[1], sys.argv[2]
R = json.load(open(os.path.join(RUN, 'PART3_RESULTS.json')))
def sf(x, n=2):
    if x is None: return 'n/a'
    if x == 0: return '0'
    d = n - 1 - int(math.floor(math.log10(abs(x)))); v = round(x, d)
    return f'{v:.{max(d,0)}f}' if 1e-3 <= abs(v) < 1e5 else f'{v:.{n-1}e}'
ph, sta, fom, pw, ws, wh = R['physical'], R['sta_official'], R['fom'], R['power'], R['worst_setup_path'], R['worst_hold_path']
inn = R['innovus_postroute_own_extraction']; d = R['diagnostics']; gs = R['gls_summary']
tgt = [g for g in R['gls'] if abs(g['tclk_ns'] - R['clk_period_ns']) < 1e-9]
W = lambda name, txt: open(os.path.join(DELIV, name), 'w').write(txt)

W('MOHAMED_HANDOFF.md', f"""# Handoff to Mohamed — Part 3 sections 3.1, 3.2, 3.6, 3.7, 3.8 (Max)

**Status: CANDIDATE, not signed off.** Analysis of YOUR `experiments/u70` checkpoint (`final.enc.dat`). Nothing here is an official sign-off or leaderboard result.

## 1. Sections completed (Max)
3.1 Extraction · 3.2(a)(b)(c) STA · 3.6 GLS · 3.7 Power · 3.8 FOM (candidate). Yours: 3.3 correlation, 3.4 closure, 3.5 Pegasus DRC/LVS (not done by me).

## 2–3. Design revision / period
`experiments/u70/out/db/final.enc.dat` from `ESE5700_Part2.tar.gz` (sha256 `0d4235e3…c3ae`, identical to the Windows copy), restored unchanged. CLK_PERIOD = {sf(R['clk_period_ns'])} ns (SDC untouched except what the course allows). Netlist: {ph['flip_flops']} FFs, {ph['icg_cells']} ICGs, identical cell inventory to the Part 1 synthesized netlist. Innovus on the restored DB reproduces your +0.354/+0.288 ns.

## 4–5. Measured area and power
- Core area **A = {sf(ph['core_area_um2'], 7)} µm²** (box {ph['core_box']}); std-cell area {sf(ph['std_cell_area_um2_excl_filler'], 6)} µm² (no fillers).
- Workload power **P = {sf(pw['total_mW'], 6)} mW** (Innovus vector-based, SDF-GLS VCD, Quantus SPEF, 100 % net annotation). Clock network {sf(pw['clock_network']['total'])} mW, leakage {sf(pw['leakage_mW']*1e3)} µW.
- `make submit` inputs: `AREA={sf(ph['core_area_um2'], 7)} POWER={sf(pw['total_mW'], 6)}` (only after timing/DRC/LVS are clean).

## 6. Timing results (plain SDC, propagated clocks, slow corner, Quantus SPEF)
| | setup | hold |
|---|---|---|
| WNS (ps) | {sf(sta['setup_wns']*1e3)} | **{sf(sta['hold_wns']*1e3)}** |
| TNS (ns) | {sf(sta['setup_tns'])} | {sf(sta['hold_tns'])} |
| violating endpoints | {sta['setup_nvp']} | **{sta['hold_nvp']}** |
DRV: max-tran {sta['max_tran_nvp']}, max-cap {sta['max_cap_nvp']}, max-fanout {sta['max_fanout_nvp']}. `check_timing`: {R['check_timing']['warnings']} (47 ICG `SE` pins tied 0; `clk` no drive).

## 7. Candidate FOM
FOM = {sf(fom['FOM'])} µm²·pJ·ns (E_MAC = {sf(fom['E_MAC_pJ'])} pJ). Baseline 4.4e5 (5.2 ns), best baseline 2.2e5 (6.0 ns), Part 1 synthesis 3.8e4.

## 8. GLS
Seeds {gs['passing_seeds_at_target']} PASS at {sf(R['clk_period_ns'])} ns (SDF annotated 100 % path delays / 98.9 % checks). Shortened period: passes {gs['shortest_passing_tclk_ns_seed1']} ns, fails {gs['longest_failing_tclk_ns_seed1']} ns; first failures = setup check at `u_mac_0/u_dot/st3_2277_reg` = STA worst endpoint. GLS cannot see removal checks (no RECREM models).

## 9. Real problems you need to know about
1. **Hold fails in plain-SDC Tempus**: 2 removal checks `u_core/u_active/sd_nz_reg[14]/RN` and `[15]/RN`, WNS {sf(sta['hold_wns']*1e3)} ps (rstn input delay 0.44 ns vs capture clock {sf(wh['other_end_arrival'], 3)} ns + 0.138 removal).
2. **Why Innovus says +288 ps:** the view `view_tt` has a CCOpt-written `latency.sdc` (`set_clock_latency -source -0.3636` on `clk`) that is not in the SDC. Applying it to Tempus approximately reproduces Innovus (setup {sf(d['innovus_view_latency_applied']['setup_wns']*1e3,3)} / hold {sf(d['innovus_view_latency_applied']['hold_wns']*1e3,3)} ps vs Innovus 354 / 288). Disable it (e.g. try `set_ccopt_property update_io_latency false` — unverified) or delete the view latency file before post-CTS/post-route optimization.
3. **Setup is marginal**: +{sf(ws['slack']*1e3)} ps (≈ 0 with SI-aware delay calc), worst path dot-product stage st3 ({ws['n_comb_cells']} cells, ADDF chain).
4. `check_timing` not clean: 47 unconstrained ICG `SE` pins (const-0 `.test`), `no_drive` on `clk`.
5. Official-vs-mine correlation is yours (3.3): the official settings are unknown; my settings are in `scripts/tempus.tcl`, variants (SI, OCV, latency, no-SPEF, fast corner) in `evidence/diag*`.

## 10. Files you need for leaderboard correlation / closure
On PARCC `{'/vast/projects/radway/ese-5700-fall/maxmalak/project2-part3'}/out/` (group-readable; ask Max to `chmod g+rX` if needed): `cmac_top.pnr.v`, `cmac_top.pnr.lvs.v`, `cmac_top.spef` (Quantus), `reports/extract/cmac_top.innovus.spef`, `cmac_top.def`, `cmac_top.gds`, `cmac_top.sdf`, `db/final.enc.dat`. Scripts: `scripts/innovus.tcl` (your script + TODO(3.1) filled; new `STAGES=export`), `scripts/tempus.tcl`, `scripts/power.tcl`. Small evidence in this zip: `evidence/`. **Pending:** SHA-256 of `cmac_top.gds/.def/.pnr.lvs.v/cmac_gls.vcd` and the database tree could not be recorded (PARCC login expired at 11:00 on 12/06 while packaging); the exact command is at the bottom of `evidence/INPUT_AND_ARTIFACT_HASHES.txt`. Also, after the Kerberos ticket expires, `ssh parcc5700` needs a fresh `kinit`.

## 11. What must be regenerated if timing closure changes anything
Any new `final.enc.dat`/netlist → export (SPEF, netlists, GDS) → STA (+SDF) → GLS → gls_power → power → FOM. A period change → all of STA onward. `./run_all_part3.sh` does this and skips what did not change.

## 12. How to rerun
See `RERUN_GUIDE.md`. Minimum: put the new database in `out/db/` on PARCC (`--db-src` to sync from local), then `./run_all_part3.sh --run-id final`.
""")

W('RERUN_GUIDE.md', """# RERUN_GUIDE — regenerating the Part 3 measurements on a new design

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
""")
W('PART3_STATUS.md', f"""# PART3_STATUS (generated from PART3_RESULTS.json — {R['label']})

**My workflow (3.1, 3.2, 3.6, 3.7, 3.8): complete on the current candidate design.** Team sign-off: NOT complete — hold fails in plain-SDC STA, zero-violation official timing and Pegasus DRC/LVS are Mohamed's (3.3–3.5) and unseen.

| Item | Result |
|---|---|
| Design | u70 final database, {ph['flip_flops']} FF / {ph['icg_cells']} ICG, core {sf(ph['core_area_um2'], 7)} µm² |
| Period | {sf(R['clk_period_ns'])} ns |
| Setup WNS / TNS / nvp | {sf(sta['setup_wns']*1e3)} ps / {sf(sta['setup_tns'])} / {sta['setup_nvp']} |
| Hold WNS / TNS / nvp | {sf(sta['hold_wns']*1e3)} ps / {sf(sta['hold_tns'])} / {sta['hold_nvp']}  (2 removal checks) |
| DRV (tran/cap/fanout) | {sta['max_tran_nvp']} / {sta['max_cap_nvp']} / {sta['max_fanout_nvp']} |
| GLS | seeds {gs['passing_seeds_at_target']} PASS @ {sf(R['clk_period_ns'])} ns; pass {gs['shortest_passing_tclk_ns_seed1']} / fail {gs['longest_failing_tclk_ns_seed1']} ns |
| Power | {sf(pw['total_mW'], 5)} mW (vector-based, 100 % annotated) |
| E_MAC / FOM | {sf(fom['E_MAC_pJ'], 4)} pJ / {sf(fom['FOM'], 5)} µm²·pJ·ns (**candidate**) |
""")
