# SUPPLEMENTAL fast-corner diagnostic for 3.2(c); outputs in out/diag_fast/.
source scripts/setup.tcl
source scripts/sta_metrics.tcl
set D $OUT/diag_fast
file mkdir $D
set_multi_cpu_usage -localCpu 8
set init_verilog   $OUT/$DESIGN.pnr.v
set init_top_cell  $DESIGN
set init_lef_file  $LEF_FILES
set init_mmmc_file part3/mmmc_fast.tcl
set init_pwr_net   $PWR_NET
set init_gnd_net   $GND_NET
init_design
set_interactive_constraint_modes [all_constraint_modes -active]
set_propagated_clock [all_clocks]
set_interactive_constraint_modes {}
set_analysis_mode -analysisType onChipVariation -cppr both
read_spef -rc_corner rc_typ $OUT/$DESIGN.spef
update_timing -full
p2_write_metrics $D/sta_metrics_fast.txt
report_timing -early -max_paths 20 -path_type summary > $D/hold_top20_fast.rpt
report_timing -early -max_paths 1 -path_type full_clock -net > $D/hold_worst_fast.rpt
report_timing -late  -max_paths 1 -path_type full_clock -net > $D/setup_worst_fast.rpt
report_timing -early -max_paths 400 -nworst 1 -path_type end -max_slack 0.10 > $D/hold_endpoints_fast.rpt
exit
