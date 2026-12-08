# ESE 5700 Project 2 — Part 3: Extraction, Static Timing Analysis, Gate-Level Simulation, Power Sign-off and FOM

**Authors:** Max Malakhovets, Mohamed Abdelhamed &nbsp;|&nbsp; University of Pennsylvania &nbsp;|&nbsp; Prof. Robert M. Radway

> **Scope of this document.** This is Max Malakhovets's contribution to the team's Part 3 report: sections 3.1, 3.2(a–c), 3.6, 3.7 and 3.8, measured on the selected 70 %-utilization routed implementation delivered by Mohamed Abdelhamed in Part 2 (experiments/u70). Sections 3.3 (leaderboard correlation), 3.4 (timing closure) and 3.5 (Pegasus DRC/LVS) are Mohamed's and are **not** covered here. All results are for a **candidate** design: timing is not closed (see 3.2a) and no official sign-off result has been seen, so the FOM below is a candidate FOM, not a leaderboard score.

## Summary

**Headline results (candidate, u70 checkpoint, 2.2 ns, single slow corner)**

| Quantity | Value | Source |
|---|---|---|
| Core area A | 42,435.36 µm² (core box {15.0 15.01 221.8 220.21}; 4.2e4) | Innovus final database |
| Setup WNS / TNS / violating endpoints | 4.0 ps / 0 ns / 0 | Tempus, sta_metrics.txt |
| Hold WNS / TNS / violating endpoints | -71 ps / -0.14 ns / 2 | Tempus, sta_metrics.txt |
| max-transition / max-cap / max-fanout violations | 0 / 0 / 0 | Tempus |
| GLS at 2.2 ns (SDF), seeds 1, 2, 3 | PASS, PASS, PASS (5-cycle latency) | Xcelium |
| GLS failing period (seed 1) | passes at 2.199 ns, fails at 2.197 ns | Xcelium sweep |
| Workload power P (routed, VCD, Quantus SPEF) | 4.4 mW | Innovus vector-based |
| E_MAC = P·T/32 | 0.30 pJ | calculated |
| Candidate FOM = A·E_MAC·T | 2.8e4 µm²·pJ·ns | calculated; make fom agrees |

**Status: CANDIDATE - NOT SIGNED OFF.** The two hold violations are removal checks on the asynchronous reset pins of two flip-flops fed directly from the `rstn` port (3.2a). Innovus reports the same design as hold-clean (WNS +288 ps) because the CCOpt-written view carries a −0.36 ns source clock latency that the course SDC does not; §3.2 reproduces the discrepancy to within 13 ps (setup) and 5 ps (hold). Whether the official sign-off sees these violations depends on its undisclosed settings; Mohamed owns that correlation (3.3) and the fix (3.4).

## 0. Design identity and provenance

The selected implementation is `experiments/u70` from Mohamed's Part 2 archive (SHA-256 of the archive verified identical to the Windows copy; `gzip -t` clean). The final database was restored on PARCC in `/vast/projects/radway/ese-5700-fall/maxmalak/project2-part3` (the Part 1 directory was not touched). Evidence that the restored database is the design Part 1 produced and Part 2 routed: (i) the routed netlist has the same **2054 flip-flops, 47 clock-gating cells and 4,746 other combinational cells** as the Part 1 synthesized netlist (the physical flow only added clock/optimization buffers and inverters); (ii) re-running Innovus's own post-route timing on the restored database reproduces Part 2's numbers exactly (setup WNS +354 ps, hold WNS +288 ps, density 66.0 %); (iii) core area 4.2e4 µm² equals the 206.8 µm × 205.2 µm core. Standard-cell area (without fillers) is 2.8e4 µm²; 9,877 filler instances bring the placed-instance count to 18,403. The one database link pointing into another account (`rc_model.bin`, world-readable) was left as is.

## 3.1 Extraction: Innovus post-route estimate versus Quantus sign-off

**Method.** From the restored final database (no placement, CTS or routing repeated) the finish exports were regenerated and two extractions were run back to back with the same layer map (`scripts/qrc.layermap`) and QRC technology file: (1) Innovus's own post-route extraction (`setExtractRCMode -engine postRoute -effortLevel medium`, the mode used for Part 2 timing), written with `rcOut` *before* anything else; (2) Quantus sign-off extraction (`-effortLevel signoff`, run log: 0 errors, "completed successfully"). Both SPEFs list the same 9,920 nets. SPEF units were normalised to fF and Ω; pin capacitance is not in either file. Coupling capacitance is counted once at design level (each coupling cap appears under both nets). The parser (`part3/spef_compare.py`) also reproduces Tempus's own annotation summary for the Quantus file (122.0 kΩ, 0.95 pF coupling), which validates the counting.

**Design-level parasitics (all 9,920 nets)**

| Quantity | Innovus | Quantus | Δ (Q−I) | Δ % |
|---|---|---|---|---|
| Ground capacitance (fF) | 1.5e4 | 1.6e4 | 830 | 5.4 |
| Coupling capacitance, counted once (fF) | 530 | 480 | -57 | -11 |
| **Total net capacitance (fF)** | 1.6e4 | 1.7e4 | 770 | 4.9 |
| Total resistance, Σ segments (kΩ) | 130 | 120 | -5.8 | -4.5 |
| Resistor count | 43,406 | 52,666 | 9,260 | 21 |

Per net, Quantus/Innovus total-capacitance ratio has median 1.07 and 10th–90th percentile 0.981–1.21 over 9,920 nets, i.e. the aggregate +4.9 % hides individual nets that differ from about −2 % to +21 % (10th–90th percentile).

**Nets of the worst setup path (§3.2b): total C and driver→on-path-load-pin resistance R_eff, Innovus vs Quantus**

| Net | C Innovus (fF) | C Quantus (fF) | ΔC % | R_eff Innovus (Ω) | R_eff Quantus (Ω) | ΔR % |
|---|---|---|---|---|---|---|
| u_core/dat_actv_data[18] | 6.3 | 6.7 | 6.0 | 1.7 | 1.7 | -1.6 |
| u_core/FE_OFN230_dat_actv_data_18 | 7.2 | 7.6 | 5.5 | 42 | 40 | -3.7 |
| …/FE_OFN233_dat_actv_data_18 | 0.86 | 0.94 | 9.2 | 3.9 | 3.6 | -6.3 |
| …/n_153 | 2.2 | 2.4 | 5.0 | 13 | 13 | -5.2 |
| …/n_230 | 0.73 | 0.84 | 16 | 4.4 | 4.1 | -6.5 |
| …/n_581 | 0.39 | 0.39 | -0.064 | 3.9 | 3.4 | -12 |
| …/n_915 | 2.1 | 2.2 | 4.4 | 17 | 16 | -3.8 |
| …/n_1028 | 3.1 | 3.2 | 2.5 | 23 | 22 | -4.0 |
| …/n_1107 | 0.46 | 0.52 | 14 | 3.5 | 3.2 | -9.4 |

**Headline net `u_core/FE_OFN230_dat_actv_data_18` (largest RC delay on the worst setup path; load pin `u_core/u_mac_0/u_dot/FE_OFC232_dat_actv_data_18/A`)**

| Parameter | Innovus | Quantus | Abs. diff | Diff % | Source / method |
|---|---|---|---|---|---|
| Total capacitance (fF) | 7.2 | 7.6 | 0.40 | 5.5 | SPEF D_NET total (ground + coupling) |
|   ground (fF) | 3.7 | 4.2 | 0.47 | 13 | SPEF *CAP, 2-node entries |
|   coupling (fF) | 3.5 | 3.4 | -0.072 | -2.1 | SPEF *CAP, 3-node entries |
| Driver→load-pin resistance R_eff (Ω) | 42 | 40 | -1.5 | -3.7 | point-to-point along the RC tree |
| Sum of all segment resistances (Ω) | 46 | 45 | -1.7 | -3.6 | 7 vs 9 segments (not a path resistance) |
| Tempus net delay, Quantus SPEF (ps) | — | 0.20 | — | — | report_delay_calculation, 0.1 ps resolution |

![Figure 1. Aggregate Quantus-to-Innovus ratios.](figures/fig1.svg)

*Figure 1. Aggregate Quantus-to-Innovus ratios.*

**Which differs more, and why it matters.** In aggregate the two quantities differ by almost the same amount and in opposite directions: Quantus finds 4.9 % more total capacitance (ground +5.4 %, coupling -11 %) and -4.5 % total resistance (Σ of all segments of all nets, not a path resistance). On the nine nets of the worst setup path the mean absolute difference is 6.9 % for capacitance against 5.8 % for driver-to-load resistance, so capacitance differs slightly more, and capacitance is the quantity that matters for timing in this design: on the worst setup path the pure net-arc RC delay is 0.40 ps (0.020 % of the data path) while the same wires' capacitance slows the driving cells by 310 ps (15 %, §3.2b). A systematic ~5 % capacitance difference would therefore be expected to move setup slack by cell-delay sensitivity (not measured separately here), and a shifted coupling/ground split changes which nets are SI-sensitive. We did **not** isolate how much of the Innovus-vs-Tempus slack gap is due to extraction: re-timing the same database with Innovus's view latency applied to Tempus + Quantus gives 367 ps setup / 293 ps hold against Innovus's own 354 / 288 ps, so the extraction-plus-engine residual is 13 ps (setup) and 5.0 ps (hold) — small compared with the clock-latency effect below.

## 3.2 Static timing analysis (Tempus, single slow corner)

`scripts/tempus.tcl` initialises the design from `out/cmac_top.pnr.v` with `scripts/mmmc.tcl` (library `slow_vdd1v0_basicCells.lib`, 0.9 V, 125 °C, one view for setup and hold, the unmodified SDC at CLK_PERIOD = 2.2 ns), declares the clocks propagated (the only constraint change, applied after CTS), uses on-chip-variation analysis with CPPR, reads the Quantus SPEF, and then runs the unmodified `sta_metrics.tcl` and writes the SDF. Parasitic annotation: 9920 of 9920 real nets (100 %); Tempus reports 120 kΩ, 17 pF and 0.95 pF coupling.

### 3.2(a) Timing and design-rule checks

**Metrics in the course `sta_metrics.tcl` format (`out/reports/sta_metrics.txt`; our own `make sta`, not the course staff's official run)**

| Metric | Setup | Hold |
|---|---|---|
| WNS (ps) | 4.0 | -71 |
| TNS (ns) | 0 | -0.14 |
| Violating endpoints | 0 | 2 |

**Design-rule violations**

| Max transition | Max capacitance | Max fanout |
|---|---|---|
| 0 | 0 | 0 |

**Hold violations.** Both are *removal* checks on asynchronous-reset pins: `u_core/u_active/sd_nz_reg[14]/RN` (slack -71 ps) and its neighbour `sd_nz_reg[15]/RN`. The data side is the `rstn` port with the SDC's input delay of 0.2·T = 0.44 ns (+22 ps drive adjustment) and no logic, the capture side is the gated clock at 0.38 ns latency plus the 140 ps removal requirement and 20 ps uncertainty. The worst hold check at an ordinary data pin is `u_core/pd_d1_reg[2]/D` with +21 ps. Hold is therefore limited by input-port timing against a clock-tree latency that is larger than the SDC's I/O budget assumes, not by flop-to-flop paths. Setup passes by only 4.0 ps; with SI-aware delay calculation the supplemental run gives setup WNS −0.0000 ns in the metrics file (zero to within 0.05 ps) with 1 endpoint counted as violating (slack ≤ 0), so setup should be treated as marginal.

**`check_timing`** is not clean: 47 × *unconstrained signal arriving at end point* — all on the `SE` (scan-enable) pins of the 47 library clock-gating cells, tied to constant 0 in the netlist (`.test(1'b0)`; coverage shows 47 of 94 clock-gating setup/hold checks untested) — and 1 × *no drive assertion* on the `clk` port (the provided SDC gives only the non-clock inputs a driving cell, and constraints may not be edited). There are **no unclocked registers** and no other warnings; all 91 input/output delay checks, 2,382 setup, 2,382 hold and 52 recovery checks are covered. The 47 SE warnings are a netlist/synthesis matter (tie SE through a tie cell or use a non-scan ICG), not a timing-constraint matter; this is flagged to Mohamed, and no case analysis or exception was added to hide it.

### 3.2(b) Worst setup and worst hold paths

**Worst setup path, start `u_core/u_active/dat_actv_data_r_reg[18]/Q` → end `u_core/u_mac_0/u_dot/st3_2277_reg/D` (clk, rise-edge capture, path group clk). Cell rows show cell delay; input-pin rows show the net-arc delay (0 at 1 ps resolution).**

| Pin | Edge | Cell | Delay (ps) | Arrival (ps) | Segment |
|---|---|---|---|---|---|
| clk | ^ |  |  | 0 | launch clock |
| u_core/RC_CG_DECLONE_HIER_INST/RC_CGIC_INST/CK | ^ | TLATNTSCAX8 | 3 | 3 | launch clock |
| u_core/RC_CG_DECLONE_HIER_INST/RC_CGIC_INST/ECK | ^ | TLATNTSCAX8 | 258 | 261 | launch clock |
| u_core/u_active/CTS_ccl_a_buf_00006/A | ^ | CLKBUFX4 | 0 | 261 | launch clock |
| u_core/u_active/CTS_ccl_a_buf_00006/Y | ^ | CLKBUFX4 | 144 | 405 | launch clock |
| u_core/u_active/dat_actv_data_r_reg[18]/CK | ^ | DFFQX4 | 0 | 405 | launch clock |
| u_core/u_active/dat_actv_data_r_reg[18]/Q | v | DFFQX4 | 296 | 700 | data |
| u_core/FE_OFC229_dat_actv_data_18/A | v | INVX3 | 0 | 700 | data |
| u_core/FE_OFC229_dat_actv_data_18/Y | ^ | INVX3 | 80 | 780 | data |
| …/FE_OFC232_dat_actv_data_18/A | ^ | INVX1 | 0 | 781 | data |
| …/FE_OFC232_dat_actv_data_18/Y | v | INVX1 | 89 | 870 | data |
| …/g66463/A | v | INVX1 | 0 | 870 | data |
| …/g66463/Y | ^ | INVX1 | 96 | 965 | data |
| …/g66356/A1 | ^ | OA22X1 | 0 | 965 | data |
| …/g66356/Y | ^ | OA22X1 | 216 | 1182 | data |
| …/g66001/B | ^ | XNOR2X1 | 0 | 1182 | data |
| …/g66001/Y | v | XNOR2X1 | 142 | 1324 | data |
| …/g65660/CI | v | ADDFX2 | 0 | 1324 | data |
| …/g65660/S | ^ | ADDFX2 | 378 | 1702 | data |
| …/g65573/CI | ^ | ADDFX2 | 0 | 1702 | data |
| …/g65573/S | v | ADDFX2 | 391 | 2092 | data |
| …/g65478/B | v | ADDFX1 | 0 | 2092 | data |
| …/g65478/S | ^ | ADDFX1 | 324 | 2416 | data |
| …/st3_2277_reg/D | ^ | DFFHQX1 | 0 | 2416 | data |

**Setup budget and reconciliation (ns)**

| Item | Value |
|---|---|
| Capture clock arrival (other end) | 0.373 |
| + Phase shift (one period) | 2.20 |
| − Setup time of capture flop | 0.103 |
| − Clock uncertainty (setup) | 0.0500 |
| = Required time | 2.420 |
| Launch clock latency (to flop CK) | 0.405 |
| Clock-to-Q (DFFQX4) | 0.296 |
| Σ 8 combinational cells | 1.716 |
| Σ net-arc delays (9 nets, report_delay_calculation) | 0.0004 |
| Σ of the above = arrival | 2.417 |
| Arrival time in report | 2.416 |
| **Slack = required − arrival** | 0.00400 |

> Reconciliation: the summed increments (2.417 ns) match the reported arrival (2.416 ns) to within the 1 ps rounding of three-decimal reporting. Clock skew (launch 0.405 ns vs capture 0.373 ns) and the 50 ps uncertainty are not counted as wire or cell delay.

![Figure 2. Setup path composition (ns). Net-arc RC is too small to see.](figures/fig2.svg)

*Figure 2. Setup path composition (ns). Net-arc RC is too small to see.*

**Wire-delay fraction.** Denominator: the data path from the launching flop's clock pin to the capturing D pin, 2.011 ns (clock-to-Q + combinational cells + net arcs; clock network excluded). (i) *Pure interconnect (RC net-arc) delay*: the nine net arcs sum to 0.40 ps = **0.020 %** of the data path (largest single net 0.20 ps; the net resistances are 3–45 Ω against 0.4–7.6 fF). (ii) *Wire capacitance loading the driving cells* (a broader definition): the same path timed with zero parasitics (control run, same netlist/constraints) has a data path of 1.700 ns, so wires add 310 ps = **15 %**. The path is dominated by logic: three ripple full-adder stages (ADDF) take ~1.1 ns of it.

**Worst hold path (removal check), `rstn` → `u_core/u_active/sd_nz_reg[14]/RN`**

| Pin | Edge | Cell | Delay (ps) | Arrival (ps) | Segment |
|---|---|---|---|---|---|
| rstn | ^ |  |  | 462 | data |
| u_core/u_active/sd_nz_reg[14]/RN | ^ | DFFRX1 | 0 | 462 | data |

**Hold budget (ns)**

| Item | Value |
|---|---|
| Input delay (0.2·T) on rstn | 0.440 |
| + drive adjustment (INVX4 driver) | 0.0220 |
| = Arrival at RN pin (port-to-pin wire delay < 1 ps) | 0.462 |
| Capture clock arrival (CK of the flop, through ICG) | 0.375 |
| + removal time | 0.138 |
| + uncertainty (hold) | 0.0200 |
| = Required | 0.533 |
| **Slack = arrival − required** | -0.0710 |

The hold path has no combinational element or measurable wire delay: it is 0.44 ns of input delay against a 0.375 ns clock arrival. The worst hold check at a data pin (`u_core/pd_d1_reg[2]/D`, +21 ps) has the same structure (input delay 0.440 ns against capture clock 0.387 ns).

### Why Innovus and Tempus disagree: the CCOpt view latency

Innovus (same database, own extraction) reports setup +354 ps and hold +288 ps; Tempus reports 4.0 ps and -71 ps. Cause: the restored view `view_tt` carries `latency.sdc` (written by CCOpt) with `set_clock_latency -source … −0.3636 ns (rise) / −0.3483 ns (fall)` on port `clk`; Innovus's reports show it as "Source Insertion Delay −0.364". It is not in the course SDC. Controlled experiments, each a separate Tempus session on the same netlist and SPEF:

**Attribution experiments (supplemental; not official results)**

| Variant | Setup WNS (ps) | Setup viol. | Hold WNS (ps) | Hold viol. |
|---|---|---|---|---|
| Team run (`tempus.tcl`): propagated clock, OCV+CPPR, plain SDC | 4.0 | 0 | -71 | 2 |
| … + Innovus view latency file | 367 | 0 | 293 | 0 |
| … SI-aware delay calculation | 0 | 1 | -71 | 2 |
| … single analysis type (no OCV) | 4.0 | 0 | -70 | 2 |
| … zero parasitics (no SPEF) | 263 | 0 | 10.0 | 0 |
| Innovus postRoute (own extraction, with latency) | 354 | 0 | 288 | 0 |

Only the view latency moves the numbers by ~0.35 ns; SI awareness and OCV mode change them by ≤ 4 ps (SI) or not at all (OCV). The latency file makes Innovus believe the clock arrives 0.36 ns earlier at the capture flops of I/O paths, which would explain why Innovus's post-route hold optimization left these paths alone (we did not inspect the Innovus optimization logs to confirm). **Implication for Mohamed:** judge closure with a plain-SDC Tempus run (as here), and consider stopping CCOpt from writing the I/O latency (e.g. `set_ccopt_property update_io_latency false` — to be verified in his flow) or deleting the view's latency file before post-CTS/post-route optimization.

### 3.2(c) Fast-corner hold (library fast corner)

*Supplemental, clearly not the official corner:* the same netlist, SDC and Quantus SPEF (extracted at 125 °C, so wire RC is not re-characterised) were re-timed with `fast_vdd1v0_basicCells.lib` (VDD 1.1 V per the library's voltage map; the handout calls this corner 1.1 V, 0 °C — we did not independently verify the library's temperature). Result: setup WNS +1.5 ns, hold WNS +23 ps, 0 violating endpoints — hold is *clean* at the fast corner in this design, because the removal/D-pin checks that fail at the slow corner are I/O checks whose input delay is a fixed 0.44 ns in the SDC while the clock tree (0.375 ns slow) shrinks to ~0.1 ns at fast.

**Which paths fail hold first at the fast corner? (the 15 tightest fast-corner endpoints; slack at the same endpoint in the official slow corner)**

| Endpoint | Kind | Fast slack (ps) | Slow slack (ps) | Shrink × |
|---|---|---|---|---|
| u_active/actv_w_reg[48]/RN | async reset pin of a staging flop | 23 | 180 | 7.8 |
| u_active/actv_w_reg[37]/D | weight-staging flop D (sd_data → actv_w) | 24 | 180 | 7.3 |
| u_active/actv_w_reg[49]/D | weight-staging flop D (sd_data → actv_w) | 25 | 180 | 7.0 |
| u_active/actv_w_reg[336]/RN | async reset pin of a staging flop | 27 | 200 | 7.3 |
| u_mac_2/u_dot/st6_3114_reg/D | dot-product pipeline D (st3 → st6) | 27 | 170 | 6.3 |
| u_active/actv_w_reg[301]/D | weight-staging flop D (sd_data → actv_w) | 28 | 180 | 6.6 |
| u_active/actv_w_reg[72]/RN | async reset pin of a staging flop | 28 | 200 | 7.2 |
| u_active/actv_w_reg[289]/D | weight-staging flop D (sd_data → actv_w) | 28 | 190 | 6.8 |
| u_active/actv_w_reg[168]/RN | async reset pin of a staging flop | 29 | 210 | 7.1 |
| u_active/actv_w_reg[97]/D | weight-staging flop D (sd_data → actv_w) | 29 | 190 | 6.7 |
| u_active/actv_w_reg[73]/D | weight-staging flop D (sd_data → actv_w) | 29 | 200 | 6.8 |
| u_mac_2/u_dot/st6_3113_reg/D | dot-product pipeline D (st3 → st6) | 30 | 170 | 5.7 |
| u_mac_2/vld_q_reg[2]/D | other flop-to-flop | 30 | 170 | 5.8 |
| u_mac_2/u_dot/st6_3115_reg/D | dot-product pipeline D (st3 → st6) | 30 | 170 | 5.8 |
| u_active/actv_w_reg[60]/RN | async reset pin of a staging flop | 30 | 220 | 7.2 |

**Expectation and reasoning.** At the fast corner cell delays collapse (e.g. the DFFHQX1 clock-to-Q is 0.057 ns against 0.26–0.30 ns slow; the ICG delay 0.058 against 0.258 ns) so min-delay paths that are *flop to flop with no logic* lose the most margin: the weight-staging shift paths `u_active/sd_data_reg → actv_w_reg` (D and async-RN pins) and the dot-product stage registers `st3 → st6`. Their slack falls from +0.17…+0.22 ns (slow) to +0.023…+0.03 ns (fast), a 6–9× compression, and they are the first to fail if the fast corner is made slower or the OCV/uncertainty larger. The slow-corner violators are different (I/O removal checks) and *recover* at fast. Hold failures at the fast corner occur when data launched by a (fast) clock edge races through the minimum clk→Q plus wire to a capture flop whose clock arrives late (skew): the margin is set by the clock-to-Q + wire − (skew + hold + uncertainty), all of which scale differently with voltage and temperature, so a slow-corner-only hold check cannot bound it. **Margin I would want** before taping out at one corner: hold checked at fast and slow with ≥ 50 ps (≈ the fast clock-to-Q) positive slack at the fast corner on top of the 20 ps uncertainty, an on-chip-variation derate on the clock tree, and the I/O hold budget re-derived from the real clock latency. Limitation: this sign-off flow checks only the slow corner for both; the fast-corner numbers here are a diagnostic with a 125 °C SPEF, not a sign-off.

## 3.6 Gate-level simulation (Xcelium, routed netlist + Tempus SDF)

`make gls` annotates `out/cmac_top.sdf` (generated by our `make sta` run above; re-generation produced an identical file apart from its date header) onto the routed `out/cmac_top.pnr.v` with `-maxdelays`, using the unmodified testbench against its golden model (`+tclk` from the SDC, 400 stripes). SDF annotation (xmelab statistics): 26,083 of 26,083 path delays (100.00 %) and 9,206 of 9,310 timing checks (98.88 %); the unannotated checks are the `RECREM` (recovery/removal) checks of the asynchronous-reset flops that the Verilog cell models do not contain (benign warnings; consequently GLS cannot observe the two removal violations of 3.2a).

**GLS at the target period 2.2 ns**

| Seed | Period (ns) | Beats expected / received | Latency (cycles) | Timing-check violations | Result |
|---|---|---|---|---|---|
| 1 | 2.20 | 3342 / 3342 | 5 | 0 | PASS |
| 2 | 2.20 | 3233 / 3233 | 5 | 0 | PASS |
| 3 | 2.20 | 3286 / 3286 | 5 | 0 | PASS |

**Shortened-period experiment (seed 1; same routed netlist and SDF, simulation-only `make gls TCLK=…`)**

| TCLK (ns) | Result | First timing-check violation (in time) |
|---|---|---|
| 2.200 | PASS | — |
| 2.199 | PASS | — |
| 2.197 | FAIL (5 mismatches, 3342 of 3342 beats received) | setup @ u_mac_0.u_dot.st3_2277_reg |
| 2.195 | FAIL (5 mismatches, 3342 of 3342 beats received) | setup @ u_mac_0.u_dot.st3_2277_reg |
| 2.192 | FAIL (11 mismatches, 3342 of 3342 beats received) | setup @ u_mac_0.u_dot.st3_2277_reg |
| 2.190 | FAIL (11 mismatches, 3342 of 3342 beats received) | setup @ u_mac_0.u_dot.st3_2277_reg |
| 2.180 | FAIL (22 mismatches, 3342 of 3342 beats received) | setup @ u_mac_0.u_dot.st3_2277_reg |
| 2.170 | FAIL (58 mismatches, 3342 of 3342 beats received) | setup @ u_mac_0.u_dot.st3_2277_reg |
| 2.160 | FAIL (76 mismatches, 3342 of 3342 beats received) | setup @ u_mac_0.u_dot.st3_2277_reg |
| 2.150 | FAIL (107 mismatches, 3342 of 3342 beats received) | setup @ u_mac_0.u_dot.st3_2277_reg |
| 2.100 | FAIL (490 mismatches, 3342 of 3342 beats received) | setup @ u_mac_1.u_dot.st3_2279_reg |
| 2.050 | FAIL (2915 mismatches, 3342 of 3342 beats received) | hold @ \pd_d1_reg[2] |
| 2.000 | FAIL (3207 mismatches, 3342 of 3342 beats received) | hold @ \pd_d1_reg[2] |
| 1.900 | FAIL (3332 mismatches, 3342 of 3342 beats received) | hold @ u_active.\sd_data_reg[210] |
| 1.800 | FAIL (3342 mismatches, 3342 of 3342 beats received) | hold @ u_active.\sd_data_reg[231] |
| 1.700 | FAIL (3342 mismatches, 3342 of 3342 beats received) | setup @ u_active.\sd_data_reg[231] |
| 1.600 | FAIL (3342 mismatches, 3342 of 3342 beats received) | setup @ u_active.\sd_data_reg[231] |
| 1.500 | FAIL (3342 mismatches, 3342 of 3342 beats received) | setup @ u_active.\sd_data_reg[231] |
| 1.400 | FAIL (3342 mismatches, 3342 of 3342 beats received) | setup @ u_active.\sd_data_reg[231] |
| 1.200 | FAIL (2450 mismatches, 2450 of 3342 beats received) | setup @ u_active.RC_CG_HIER_INST3.RC_CGIC_INST |
| 1.000 | FAIL (2450 mismatches, 2450 of 3342 beats received) | setup @ u_active.RC_CG_HIER_INST41.RC_CGIC_INST |

![Figure 3. Pass (green) / fail (red). The design passes at 2.199 ns and fails from 2.197 ns down.](figures/fig3.svg)

*Figure 3. Pass (green) / fail (red). The design passes at 2.199 ns and fails from 2.197 ns down.*

**Where does it fail first, and does it match 3.2?** Passing: 2.199 ns; failing: 2.197 ns, so the simulated limit is within 2 ps of the 2.2 ns target. In the retained transcript excerpt for 2.19 ns (the first four violations; the full log stays on PARCC) every violation is a `$setuphold` *setup* check on **`u_core.u_mac_0.u_dot.st3_2277_reg`** — exactly the endpoint of the worst STA setup path — with the same 103 ps setup limit; failing data bits appear as `X`. So the first failure *does* coincide with the STA worst path and the near-zero STA slack (+4.0 ps). What does not agree is the amount of margin: STA slack is +4 ps *including* its 50 ps uncertainty (raw +54 ps), whereas GLS fails 2 ps below 2.2 ns. A waveform probe of the failing path (diagnostic simulation, 2.19 ns) explains the gap: in simulation D rises 2,060 ps after the launch clock edge versus 2,011 ps in STA; the extra 49 ps is the SDF's single max-per-output-edge delay for non-unate cells — the simulated event rises through the XNOR `g66001` (0.177 ns vs 0.142 ns in STA's worst arc) and the full adder `g65573` (0.405 ns vs 0.391 ns) — i.e. +35 ps +14 ps = 49 ps. GLS with `-maxdelays` is therefore pessimistic relative to STA's edge-specific arc delays by about the 50 ps uncertainty on this path, and stimulus-dependence (only edge combinations that occur) and the absence of I/O delays in the testbench limit what GLS can exercise. As the period shortens the first violation moves: at 2.10 ns to another stage-3 flop (`u_mac_1…st3_2279_reg`, same pipeline stage), and at 2.05 ns and below to a *hold* check at the input-capture register `pd_d1_reg[2]` — the same endpoint as STA's thinnest data-pin hold path (+21 ps), where the testbench's zero input delay no longer matches the SDC's 0.2·T budget; we verified the endpoint coincidence, not the full path. The two removal-check violations of 3.2a are invisible to GLS (no RECREM models).

## 3.7 Power sign-off (vector-based, routed netlist + SDF workload)

**Workload.** `make gls_power` runs the unmodified testbench's power workload (seed 5700, 200 dense stripes of 16 beats, no bubbles, ≈ 40 % zero activations) on the routed netlist with the SDF at 2.2 ns: 3200 output beats expected / 3200 received, latency 5..5 cycles, 54,502 non-zero MACs, **PASS**. The VCD (≈128 MB, kept on PARCC) dumps `tb_cmac.dut` over the workload window. **Analysis.** `scripts/power.tcl` restores the final database, reads the Quantus SPEF, and reads the VCD with scope `tb_cmac/dut` (`read_activity_file`, static method): 9,946 of 9,946 nets annotated (100 %; flop outputs 2,168/2,168; 10,036,005 value changes over 7.0 µs = 3200 cycles). Caveat: the header of `signoff_power.rpt` itself prints "Design annotation coverage: 0/9946 = 0 %" with a blank VCD window, which we could not explain; the tool log reports the 100 % annotation above, and a control run of the same script with the VCD removed gives 4.2 mW instead of 4.4 mW. The VCD therefore does change the result (by 5.2 %), but the header line remains unexplained and the workload effect on power is modest. View `view_tt`, VDD 0.9 V, slow corner, clock toggle rate 910 MHz.

**Routed power by category (mW; leakage in µW is included in each category total, not added again)**

| Category | Internal | Switching | Leakage (µW) | Total | % |
|---|---|---|---|---|---|
| Registers (sequential cells, excl. clock tree) | 1.7 | 0.27 | 0.26 | 2.0 | 45 |
| Combinational logic | 0.92 | 0.93 | 0.37 | 1.8 | 42 |
| Clock network — buffers/ICGs | 0.14 | 0.34 | 0.011 | 0.48 | 11 |
| Clock network — sequential (ICG latches) | 0.067 | 0.021 | 0.0072 | 0.088 | 2.0 |
| **Total** | 2.8 | 1.6 | 0.65 | **4.4** | 100 |

Reconciliation: 1.979 + 1.849 + 0.4793 + 0.08756 = 4.3949 mW against the 4.3947 mW total; the *clock network* (clock buffers, ICGs and clock-tree sequential cells) is 0.567 mW = 13 %; leakage is 0.65 µW = 0.015 % (gsclib045 slow corner has negligible leakage; Part 1's Genus reported 0.72 µW).

> The blocks listed below account for 4.31 mW of the 4.39 mW total (u_core 98 %); the remaining ≈ 0.09 mW (≈ 2 %) is not itemized in the tool's hierarchy report (top-level cells outside u_core, presumably).

**Power by submodule (mW)**

| Instance | Internal | Switching | Total | % of chip |
|---|---|---|---|---|
| u_core | 2.8 | 1.5 | 4.3 | 98 |
| RC_CG_HIER_INST43 | 0.0019 | 0.0014 | 0.0033 | 0.075 |
| RC_CG_HIER_INST44 | 0.0019 | 0.0017 | 0.0035 | 0.080 |
| RC_CG_HIER_INST45 | 0.0019 | 0.0017 | 0.0036 | 0.081 |
| RC_CG_HIER_INST46 | 0.0019 | 0.0017 | 0.0036 | 0.081 |
| u_core/u_active | 0.26 | 0.15 | 0.41 | 9.3 |
| u_core/u_mac_0 | 0.61 | 0.30 | 0.91 | 21 |
| u_core/u_mac_1 | 0.60 | 0.27 | 0.88 | 20 |
| u_core/u_mac_2 | 0.60 | 0.27 | 0.87 | 20 |
| u_core/u_mac_3 | 0.61 | 0.32 | 0.93 | 21 |
| u_core/u_mac_0/u_dot | 0.60 | 0.30 | 0.91 | 21 |
| u_core/u_mac_1/u_dot | 0.60 | 0.27 | 0.87 | 20 |
| u_core/u_mac_2/u_dot | 0.60 | 0.27 | 0.87 | 20 |
| u_core/u_mac_3/u_dot | 0.61 | 0.32 | 0.93 | 21 |

![Figure 4. Routed power breakdown (mW).](figures/fig4.svg)

*Figure 4. Routed power breakdown (mW).*

**Part 1 Genus estimate (S_t4cg, 2.2 ns, RTL-VCD workload, no clock tree, no wires) vs routed result (mW)**

| Category | Part 1 Genus | Part 3 routed | Δ % |
|---|---|---|---|
| Registers | 2.4 | 2.0 | -17 |
| Combinational logic | 3.5 | 1.8 | -47 |
| Clock network | 0.061 | 0.57 | 830 |
| Leakage (included above) | 0.72 µW | 0.65 µW | -10 |
| Internal | 2.9 | 2.8 | -1.9 |
| Switching | 3.0 | 1.6 | -48 |
| **Total** | 5.9 | 4.4 | -26 |

**Why they differ — what the evidence supports.** (1) *Clock network:* 61 µW in Genus (ideal clock, pre-CTS) versus 570 µW routed, a +0.51 mW swing from the physical clock tree and ICG outputs — directly visible in the category tables. (2) *Switching power of logic/registers fell by 1.5 mW* (3.0 → 1.6 mW) even though the routed design adds a physical clock tree and carries 17 pF of extracted wire capacitance; added capacitance would be expected to *raise* switching power, so the physical effects do not explain this decrease. The Genus log shows what can: its RTL VCD annotated only ports and flop outputs — **25 % of driver nets** (and 0 % of the 47 inferred ICGs) — and *propagated* the activity of the remaining combinational nets statistically, whereas the routed analysis uses simulated activity on 100 % of nets from the gate-level run. Statistical propagation through the Booth/adder trees is the most plausible cause of Genus's higher logic power, but we did not run an isolating experiment (e.g. Genus with gate-level VCD), so this is an inference, not a measurement. (3) Cell resizing/buffering in the physical flow changed cell area (2.8e4 µm² routed vs 29,691 µm² synthesized, with ≈ 900 buffers/inverters added), so internal power moved only -1.9 % — we did not separate the individual contributions. SDF-dependent glitching is included in the routed number; its share was not isolated. The Part 2 vectorless Innovus estimate (4.14 mW, historical, from Mohamed's report) is not used anywhere in this report's FOM.

## 3.8 Figure of merit (candidate)

FOM = A · E_MAC · T_clk with A the physical core area (µm²), T_clk = 2.2 ns, P the workload power (mW), E_MAC = P·T_clk/32 (pJ), equivalently A·P·T²/32. `make fom AREA=42435.36 POWER=<mW>` (which reads T from the SDC) and an independent Python evaluation agree.

**FOM comparison (lower is better; units µm²·pJ·ns)**

| Design | A (µm²) | T (ns) | P (mW) | E_MAC (pJ) | FOM | Basis |
|---|---|---|---|---|---|---|
| Part 1 baseline @5.2 ns | 8.9e4 | 5.2 | 5.9 | 0.96 | 4.4e5 | FOM_syn (A = cell area/0.7, Genus) |
| Part 1 best baseline FOM @6.0 ns | 6.1e4 | 6.0 | 3.1 | 0.59 | 2.2e5 | FOM_syn (A = cell area/0.7, Genus) |
| Part 1 optimized @2.2 ns (Genus) | 4.2e4 | 2.2 | 5.9 | 0.41 | 3.8e4 | FOM_syn (A = cell area/0.7, Genus) |
| **Part 3 routed candidate (u70)** | 4.2e4 | 2.2 | 4.4 | 0.30 | **2.8e4** | measured core area, routed VCD power |

![Figure 5. FOM comparison.](figures/fig5.svg)

*Figure 5. FOM comparison.*

Improvement of the routed candidate: **16×** vs the 5.2 ns baseline, **7.7×** vs the best baseline (6.0 ns), and 26 % better than the Part 1 synthesis FOM (3.8e4). **What survived layout:** the architecture-driven gains survived intact — the period (2.2 ns, 2.4× faster than the 5.2 ns baseline; the post-route data path still has 1.7 ns of logic), the area (the physical core is 42,435 µm², essentially the synthesis-based estimate of 42,416 µm²; that match is by construction, since the floorplan was sized from the synthesized cell area at 70 % utilization — the standard-cell area itself fell from 29,691 to 2.8e4 µm², i.e. 66 % post-route density), the 5-cycle latency, and the 47-ICG clock gating (all 47 present in the routed netlist). **What shrank:** the timing margin (Part 1 met 2.2 ns in Genus, shortest period met 2.0 ns; routed STA has 4.0 ps setup slack and fails hold on two I/O removal checks), and the clock network now costs 13 % of power, which the ideal-clock Genus number did not include. The power term *improved* in the routed number (-26 %), but we attribute that mainly to the activity-annotation difference (§3.7), so it should not be read as a layout benefit. We did **not** re-measure individual Part 1 optimizations after routing, so no per-optimization post-layout contribution is claimed.

> **Designation:** this FOM is a **candidate** from Max's analysis of Mohamed's u70 checkpoint. It is not an official leaderboard score: the official zero-violation timing result and the Pegasus DRC/LVS results (3.3–3.5, Mohamed) are not part of this document, and the plain-SDC STA here still shows two hold violations. The area and power inputs are exactly: A = 4.243536e4 µm², P = 4.39474 mW. If timing closure changes the design or period, rerun `run_all_part3.sh` to regenerate every number.

## Findings for timing closure (handoff to Mohamed)

- Plain-SDC Tempus STA (provided SDC, one slow corner, Quantus SPEF — what the handout says the official run starts from; its extraction/analysis settings are undisclosed) shows hold WNS -71 ps on two `sd_nz_reg[14/15]/RN` removal checks and setup WNS +4.0 ps (SI-aware: ≈ 0).
- The Innovus post-route numbers (+354/+288 ps) include a CCOpt-written source latency of −0.364 ns that is not in the SDC; remove or disable it before hold optimization, then re-run `optDesign -postRoute -hold`.
- The hold failures are I/O-timing structure (rstn input delay 0.44 ns vs ≈ 0.38 ns capture clock latency + 0.14 ns removal): fixing needs delay on the rstn → RN branch or a lower clock latency at those flops, or an architecturally synchronous reset.
- The worst setup path is dot-product stage st3 (ADDF chain), +4 ps; any period reduction below ≈ 2.2 ns fails in GLS (2.197 ns).
- `check_timing`: 47 SE pins unconstrained (constant-0 scan enables on library ICGs) and `clk` without drive — decide whether the official sign-off tolerates these.
## Reproducibility

`./run_all_part3.sh --run-id <id>` regenerates every number here from a database on PARCC (stages: sync, export, info, sta, gls, gls_sweep, gls_power, power, diag, fetch, collect), skipping stages whose input fingerprints are unchanged; see `RERUN_GUIDE.md`. Raw values are in `PART3_RESULTS.json`; evidence (reports, SPEF excerpts, transcripts, hashes) is in `evidence/`. Large artifacts (GDS, DEF, SPEF, VCD) stay on PARCC under `/vast/projects/radway/ese-5700-fall/maxmalak/project2-part3/out/`.

## Team contributions and AI-use disclosure

**Max Malakhovets:** Part 3 sections 3.1, 3.2, 3.6, 3.7, 3.8 — extraction/export, STA, GLS, power, FOM and the rerun workflow. **Mohamed Abdelhamed:** Part 2 physical design (the u70 implementation analysed here) and Part 3 sections 3.3, 3.4, 3.5 (leaderboard correlation, timing closure, Pegasus DRC/LVS), which are not part of this document.

> **AI-use disclosure.** The execution of this part (writing the Tcl/Python/shell scripts, running the Cadence tools on PARCC through Slurm, parsing reports, running the diagnostic experiments, and drafting this text) was performed by **Claude Code (Anthropic, Sonnet 5.5)** acting on instructions from Max Malakhovets, who supplied the task, the project handout and the Part 1/Part 2 materials. Every measured number in the tables is parsed from tool output by the scripts listed above. A few narrative figures are typed from the Part 1 / Part 2 records rather than parsed: the 4,746 other combinational cells and ≈ 900 added buffers/inverters (Part 1 netlist vs routed netlist, counted once), the 2.0 ns shortest Part 1 period (PART1_STATUS.md), the 4.14 mW Part 2 vectorless power and the 206.8 µm × 205.2 µm core dimensions (Part 2 report). Max Malakhovets is responsible for reviewing the content before it is submitted, and should edit this disclosure to match the course's AI-use policy and the work they actually did themselves.
