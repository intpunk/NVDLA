# ESE 5700 Project 2 -- sign-off static timing analysis in Cadence Tempus.
#   make sta
# Times the routed design (out/cmac_top.pnr.v, out/cmac_top.spef) at the
# single corner in scripts/setup.tcl, for both setup and hold. This run is
# your estimate of the official sign-off (handout 3.3).
# Complete the TODO sections. Keep the two outputs at the bottom: make gls
# reads the SDF, and make submit reads the metrics file.
source scripts/setup.tcl
file mkdir $OUT/reports
set R $OUT/reports

# ---- 3.2: load the libraries, the routed netlist, the constraints and the
# parasitics (one slow corner, one view for setup and hold; scripts/mmmc.tcl).
set_multi_cpu_usage -localCpu 8
set init_verilog   $OUT/$DESIGN.pnr.v
set init_top_cell  $DESIGN
set init_lef_file  $LEF_FILES
set init_mmmc_file scripts/mmmc.tcl
set init_pwr_net   $PWR_NET
set init_gnd_net   $GND_NET
init_design
# The clock tree exists after CTS: time it as a propagated clock. This is the
# only change to the constraints; uncertainty, I/O delays, drive, load and DRV
# limits come unchanged from the SDC.
set_interactive_constraint_modes [all_constraint_modes -active]
set_propagated_clock [all_clocks]
set_interactive_constraint_modes {}
set_analysis_mode -analysisType onChipVariation -cppr both
# Quantus sign-off parasitics (detailed RC + coupling), one SPEF for the one corner.
read_spef -rc_corner rc_typ $OUT/$DESIGN.spef
update_timing -full

# ---- 3.2: reports, written to $R/sta_*.rpt.
report_annotated_parasitics -list_not_annotated  > $R/sta_annotation.rpt
check_timing -verbose                           > $R/sta_check_timing.rpt
report_clocks                                   > $R/sta_clocks.rpt
report_analysis_coverage                        > $R/sta_coverage.rpt
report_constraint -all_violators -drv_violation_type max_transition  > $R/sta_drv_max_transition.rpt
report_constraint -all_violators -drv_violation_type max_capacitance > $R/sta_drv_max_capacitance.rpt
report_constraint -all_violators -drv_violation_type max_fanout      > $R/sta_drv_max_fanout.rpt
report_constraint -all_violators                > $R/sta_violators_all.rpt
# worst setup path / worst hold path, with the full clock paths, nets and
# per-arc rise/fall, slew and load
# default format: pin / edge / net / cell / delay / arrival / required
report_timing -late  -max_paths 1 -path_type full_clock -net > $R/sta_setup_worst.rpt
report_timing -early -max_paths 1 -path_type full_clock -net > $R/sta_hold_worst.rpt
# worst hold check at a data (D) pin; the global worst above is an async removal check
report_timing -early -path_group clk -max_paths 1 -path_type full_clock -net > $R/sta_hold_worst_datapin.rpt
# same paths with fanout / load / slew columns
set FMT {hpin cell arc fanout load slew delay arrival required}
report_timing -late  -max_paths 1 -path_type full_clock -net -format $FMT > $R/sta_setup_worst_slewload.rpt
report_timing -early -max_paths 1 -path_type full_clock -net -format $FMT > $R/sta_hold_worst_slewload.rpt
report_timing -late  -max_paths 20 -path_type summary > $R/sta_setup_top20.rpt
report_timing -early -max_paths 20 -path_type summary > $R/sta_hold_top20.rpt
# every endpoint with slack <= 0, worst path each (what sta_metrics.tcl counts)
report_timing -late  -max_paths 100000 -nworst 1 -max_slack 0 -path_type end > $R/sta_setup_violating_endpoints.rpt
report_timing -early -max_paths 100000 -nworst 1 -max_slack 0 -path_type end > $R/sta_hold_violating_endpoints.rpt

# ---- outputs
source scripts/sta_metrics.tcl
p2_write_metrics $R/sta_metrics.txt
write_sdf -version 3.0 -edges noedge -recompute_delay_calc $OUT/$DESIGN.sdf
exit
