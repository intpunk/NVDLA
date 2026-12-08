# Handoff to Mohamed — Part 3 sections 3.1, 3.2, 3.6, 3.7, 3.8 (Max)

**Status: CANDIDATE, not signed off.** Analysis of YOUR `experiments/u70` checkpoint (`final.enc.dat`). Nothing here is an official sign-off or leaderboard result.

## 1. Sections completed (Max)
3.1 Extraction · 3.2(a)(b)(c) STA · 3.6 GLS · 3.7 Power · 3.8 FOM (candidate). Yours: 3.3 correlation, 3.4 closure, 3.5 Pegasus DRC/LVS (not done by me).

## 2–3. Design revision / period
`experiments/u70/out/db/final.enc.dat` from `ESE5700_Part2.tar.gz` (sha256 `0d4235e3…c3ae`, identical to the Windows copy), restored unchanged. CLK_PERIOD = 2.2 ns (SDC untouched except what the course allows). Netlist: 2054 FFs, 47 ICGs, identical cell inventory to the Part 1 synthesized netlist. Innovus on the restored DB reproduces your +0.354/+0.288 ns.

## 4–5. Measured area and power
- Core area **A = 42435.36 µm²** (box {15.0 15.01 221.8 220.21}); std-cell area 28010.5 µm² (no fillers).
- Workload power **P = 4.39474 mW** (Innovus vector-based, SDF-GLS VCD, Quantus SPEF, 100 % net annotation). Clock network 0.57 mW, leakage 0.65 µW.
- `make submit` inputs: `AREA=42435.36 POWER=4.39474` (only after timing/DRC/LVS are clean).

## 6. Timing results (plain SDC, propagated clocks, slow corner, Quantus SPEF)
| | setup | hold |
|---|---|---|
| WNS (ps) | 4.0 | **-71** |
| TNS (ns) | 0 | -0.14 |
| violating endpoints | 0 | **2** |
DRV: max-tran 0, max-cap 0, max-fanout 0. `check_timing`: {'no_drive': 1, 'uncons_endpoint': 47} (47 ICG `SE` pins tied 0; `clk` no drive).

## 7. Candidate FOM
FOM = 28000 µm²·pJ·ns (E_MAC = 0.30 pJ). Baseline 4.4e5 (5.2 ns), best baseline 2.2e5 (6.0 ns), Part 1 synthesis 3.8e4.

## 8. GLS
Seeds [1, 2, 3] PASS at 2.2 ns (SDF annotated 100 % path delays / 98.9 % checks). Shortened period: passes 2.199 ns, fails 2.197 ns; first failures = setup check at `u_mac_0/u_dot/st3_2277_reg` = STA worst endpoint. GLS cannot see removal checks (no RECREM models).

## 9. Real problems you need to know about
1. **Hold fails in plain-SDC Tempus**: 2 removal checks `u_core/u_active/sd_nz_reg[14]/RN` and `[15]/RN`, WNS -71 ps (rstn input delay 0.44 ns vs capture clock 0.375 ns + 0.138 removal).
2. **Why Innovus says +288 ps:** the view `view_tt` has a CCOpt-written `latency.sdc` (`set_clock_latency -source -0.3636` on `clk`) that is not in the SDC. Applying it to Tempus approximately reproduces Innovus (setup 367 / hold 293 ps vs Innovus 354 / 288). Disable it (e.g. try `set_ccopt_property update_io_latency false` — unverified) or delete the view latency file before post-CTS/post-route optimization.
3. **Setup is marginal**: +4.0 ps (≈ 0 with SI-aware delay calc), worst path dot-product stage st3 (8 cells, ADDF chain).
4. `check_timing` not clean: 47 unconstrained ICG `SE` pins (const-0 `.test`), `no_drive` on `clk`.
5. Official-vs-mine correlation is yours (3.3): the official settings are unknown; my settings are in `scripts/tempus.tcl`, variants (SI, OCV, latency, no-SPEF, fast corner) in `evidence/diag*`.

## 10. Files you need for leaderboard correlation / closure
On PARCC `/vast/projects/radway/ese-5700-fall/maxmalak/project2-part3/out/` (group-readable; ask Max to `chmod g+rX` if needed): `cmac_top.pnr.v`, `cmac_top.pnr.lvs.v`, `cmac_top.spef` (Quantus), `reports/extract/cmac_top.innovus.spef`, `cmac_top.def`, `cmac_top.gds`, `cmac_top.sdf`, `db/final.enc.dat`. Scripts: `scripts/innovus.tcl` (your script + TODO(3.1) filled; new `STAGES=export`), `scripts/tempus.tcl`, `scripts/power.tcl`. Small evidence in this zip: `evidence/`. **Pending:** SHA-256 of `cmac_top.gds/.def/.pnr.lvs.v/cmac_gls.vcd` and the database tree could not be recorded (PARCC login expired at 11:00 on 12/06 while packaging); the exact command is at the bottom of `evidence/INPUT_AND_ARTIFACT_HASHES.txt`. Also, after the Kerberos ticket expires, `ssh parcc5700` needs a fresh `kinit`.

## 11. What must be regenerated if timing closure changes anything
Any new `final.enc.dat`/netlist → export (SPEF, netlists, GDS) → STA (+SDF) → GLS → gls_power → power → FOM. A period change → all of STA onward. `./run_all_part3.sh` does this and skips what did not change.

## 12. How to rerun
See `RERUN_GUIDE.md`. Minimum: put the new database in `out/db/` on PARCC (`--db-src` to sync from local), then `./run_all_part3.sh --run-id final`.
