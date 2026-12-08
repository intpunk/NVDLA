# SUPPLEMENTAL control for 3.2(b): same netlist/constraints/analysis as the
# official run but NO parasitics (zero wire R and C), to separate wire effects
# (RC delay + wire-capacitance loading of drivers) from cell intrinsic delay.
source scripts/setup.tcl
source scripts/sta_metrics.tcl
set D $OUT/diag_nospef
file mkdir $D
set_multi_cpu_usage -localCpu 8
set init_verilog   $OUT/$DESIGN.pnr.v
set init_top_cell  $DESIGN
set init_lef_file  $LEF_FILES
set init_mmmc_file scripts/mmmc.tcl
set init_pwr_net   $PWR_NET
set init_gnd_net   $GND_NET
init_design
set_interactive_constraint_modes [all_constraint_modes -active]
set_propagated_clock [all_clocks]
set_interactive_constraint_modes {}
set_analysis_mode -analysisType onChipVariation -cppr both
update_timing -full
p2_write_metrics $D/sta_metrics_nospef.txt
set ep [lindex $::env(DIAG_ENDPOINT) 0]
set ed [lindex $::env(DIAG_ENDPOINT) 1]
report_timing -late -to $ep -$ed -max_paths 1 -path_type full_clock -net > $D/setup_to_endpoint_nospef.rpt
report_timing -late  -max_paths 1 -path_type full_clock -net > $D/setup_worst_nospef.rpt
exit
