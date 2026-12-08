# PART3_REQUIREMENTS_CHECKLIST (Max's sections) — audit against the professor's Part 3 text

Legend: COMPLETE = supported by tool output in `evidence/`; PARTIAL; BLOCKED; PENDING FINAL DESIGN = done on the current candidate (u70), must be regenerated after Mohamed's closure changes; OUT OF SCOPE = Mohamed.
Every result below is for the **candidate** u70 design; "PENDING FINAL DESIGN" therefore applies to all numeric results and is not repeated per line.

## 3.1 Extraction
| Requirement | Status | Evidence |
|---|---|---|
| Innovus total net capacitance (own post-route extraction) | COMPLETE | `evidence/spef/cmac_top.innovus.spef`, `extract/spef_compare.json` |
| Quantus total net capacitance | COMPLETE | `evidence/spef/cmac_top.quantus.spef`; Quantus log in `logs/innovus.log` (0 errors) |
| R and C of a net on the worst setup path, Innovus | COMPLETE | `extract/spef_compare.json` → `nets`, report Table 3.1b |
| Same net, Quantus | COMPLETE | same |
| Which differs more and why it matters | COMPLETE | report §3.1 (C +4.9 % vs R −4.5 %; wire-load 15 % vs RC 0.02 %) |
## 3.2 STA
| Requirement | Status | Evidence |
|---|---|---|
| (a) setup/hold WNS, TNS, violating endpoints | COMPLETE (hold has 2 violations — reported, not hidden) | `evidence/sta/sta_metrics.txt` (unmodified `sta_metrics.tcl`) |
| (a) max transition / capacitance / fanout | COMPLETE (0/0/0) | `sta/sta_drv_max_*.rpt` |
| (a) clean `check_timing` | PARTIAL — measured, NOT clean: 47 unconstrained `SE` pins on ICGs (tied 0), `no_drive` on `clk`; no unclocked registers. Cause is netlist/SDC-given, no exception added | `sta/sta_check_timing.rpt`, `sta_coverage.rpt` |
| (a) parasitic annotation coverage | COMPLETE (9920/9920 real nets) | `sta/sta_annotation.rpt` |
| (b) worst setup path, element by element | COMPLETE | `sta/sta_setup_worst*.rpt`, report table |
| (b) worst hold path, element by element | COMPLETE (removal check; plus worst D-pin hold path) | `sta/sta_hold_worst*.rpt` |
| (b) fraction of setup path that is wire delay + reconciliation | COMPLETE (0.02 % RC; 15 % wire-capacitance loading; sums reconcile to 1 ps) | `evidence/diag/pathnets/`, `diag_nospef/` |
| (c) fast-corner hold: which paths, why, margin, limitations | COMPLETE (measured supplemental fast-corner run, labelled non-official) | `evidence/diag_fast/`, `extract/hold_corner_compare.json` |
## 3.6 GLS
| Requirement | Status | Evidence |
|---|---|---|
| Routed netlist + Tempus SDF from the same revision | COMPLETE (SDF re-generated bit-identically) | `evidence/sdf/`, `INPUT_AND_ARTIFACT_HASHES.txt` |
| SDF annotation verified | COMPLETE (100 % path delays, 98.9 % checks; unannotated = RECREM) | `evidence/gls/*seed*_tclk2.2*.log` |
| ≥ 2 passing seeds at target | COMPLETE (seeds 1, 2, 3) | `evidence/gls/` |
| Shortened-period sweep to failure | COMPLETE (pass 2.199, fail 2.197 ns) | `evidence/gls/gls_seed1_tclk*.log` (excerpts; full logs on PARCC, sha in header) |
| Where it fails first; match to STA | COMPLETE (same endpoint/limit; 49 ps SDF-pessimism explained by waveform probe) | report §3.6, `evidence/probe/` (probe_gls.vcd + transitions), `scripts/part3/probe_gls.*` |
## 3.7 Power
| Requirement | Status | Evidence |
|---|---|---|
| Prescribed workload run, checked, VCD valid | COMPLETE (3200/3200 beats PASS, 3199 cycles, scope tb_cmac.dut) | `evidence/gls/gls_power_*` |
| Annotation coverage / same netlist | COMPLETE (9946/9946 nets) | `evidence/logs/power.log1` |
| Total, clock, register, combinational, leakage | COMPLETE | `evidence/power/signoff_power*.rpt` |
| By submodule | COMPLETE | `signoff_power_hier.rpt` |
| Compared with Part 1 and explained | COMPLETE for measurable items; Genus-vs-routed switching difference attributed to activity annotation as an *inference* (no isolating experiment) | report §3.7 |
## 3.8 FOM
| Requirement | Status | Evidence |
|---|---|---|
| A, T, P, E_MAC, FOM; `make fom` + independent calc | COMPLETE (candidate) | `PART3_RESULTS.json` → `fom` |
| Baseline / Part 1 comparison; what survived layout | COMPLETE | report §3.8 |
| Candidate vs final designation | COMPLETE (labelled candidate; no leaderboard claim) | report |
## Out of scope (Mohamed)
3.3 leaderboard correlation · 3.4 timing closure · 3.5 Pegasus DRC/LVS (`make drc`, `make lvs`): OUT OF SCOPE. The GDS/DEF/LVS netlist needed for 3.5 were regenerated (`out/cmac_top.gds`, `.pnr.lvs.v` on PARCC).
## Deliverables
Hashes of PARCC-only artifacts (GDS, DEF, LVS netlist, VCD, DB tree): PENDING (credential expired while packaging; command in `evidence/INPUT_AND_ARTIFACT_HASHES.txt`). See `PART3_STATUS.md`; final verification of PDF/ZIP/Windows copies is recorded at the end of the session summary.
