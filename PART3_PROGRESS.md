# PART3_PROGRESS (session log, condensed; raw command log = PART3_RUN_MANIFEST.tsv, stdout = part3_logs/)

1. Preflight: archive `gzip -t` OK, sha256 equals Windows copy; Part 1 RTL/SDC identical to Part 3 workspace; PARCC `project2-part3` created empty by user; Kerberos ticket valid to 11:00 on 12/06; Slurm+container verified with an Innovus probe.
2. Restore: u70 `final.enc.dat` synced to `project2-part3/out/db`; restore works (rc_model.bin link into another account is world-readable). Identity: 2054 FF / 47 ICG; Innovus reproduces +0.354/+0.288 ns.
3. Export: `scripts/innovus.tcl` got `p3_extract_and_export` (TODO 3.1) and an `export` stage; ran `make pnr STAGES=export` (2 min): pnr.v, lvs.v, def, gds, Innovus-estimate SPEF (before), Quantus SPEF (signoff effort, 0 errors).
4. STA: `scripts/tempus.tcl` completed (`init_design` with mmmc.tcl, propagated clock, OCV+CPPR, Quantus SPEF). First error `read_mmmc` unknown → used init_design; `set_propagated_clock` needs `set_interactive_constraint_modes`; `report_timing -fields` unsupported → `-format`. Result: setup +4 ps, hold −71 ps (2 removal checks).
5. Discrepancy vs Innovus (+354/+288): root cause = CCOpt `latency.sdc` (−0.3636 ns source latency); approximately reproduced by applying it in Tempus (+367/+293 vs Innovus +354/+288). SI/OCV variants measured.
6. GLS: seeds 1,2,3 PASS; sweep → pass 2.199 / fail 2.197; failing endpoint = STA worst endpoint; 49 ps SDF max-per-edge pessimism explained with a waveform probe.
7. Power: first `report_power` ran, VCD annotated 100 %, control run without VCD differs (4.18 vs 4.39 mW). `-comb_seq_power` needed `-instances`.
8. FOM, results collector, driver (`run_all_part3.sh`), report builder, handoff; driver validated by re-running `sync sta diag fetch collect`.
Tool/environment notes: no pip/pdftotext/LaTeX locally (a `get-pip.py` download was denied by the sandbox and not retried) → pure-python PDF text extractor, SVG figures, headless Edge for PDF rendering.
