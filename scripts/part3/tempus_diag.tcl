# SUPPLEMENTAL diagnostics (never the official result). One session reloads the same
# routed netlist + Quantus SPEF as scripts/tempus.tcl, then applies the variants in
# DIAG_VARIANTS cumulatively (run state-changing variants in separate sessions).
#   state-changing : latency | si | noocv
#   state-free     : pathnets | endpoint | holdlist | hold_ep
# Inputs by environment (all derived from the official reports by part3/prep_diag.py):
#   DIAG_VARIANTS  DIAG_LATENCY_FILE  DIAG_PAIRS_FILE  DIAG_ENDPOINT ("pin rise|fall")  DIAG_EP_FILE
source scripts/setup.tcl
source scripts/sta_metrics.tcl
set D $OUT/diag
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
read_spef -rc_corner rc_typ $OUT/$DESIGN.spef
update_timing -full

proc snap {name} {
  global D
  file mkdir $D/$name
  p2_write_metrics $D/$name/sta_metrics.txt
  report_timing -late  -max_paths 1 -path_type full_clock -net > $D/$name/setup_worst.rpt
  report_timing -early -max_paths 1 -path_type full_clock -net > $D/$name/hold_worst.rpt
  report_timing -late  -max_paths 5 -path_type summary > $D/$name/setup_top5.rpt
  report_timing -early -max_paths 5 -path_type summary > $D/$name/hold_top5.rpt
}
foreach v $::env(DIAG_VARIANTS) {
  if {$v eq "latency"} {
    # the CCOpt-written view latency file inside the final database
    set_interactive_constraint_modes [all_constraint_modes -active]
    source $::env(DIAG_LATENCY_FILE)
    set_interactive_constraint_modes {}
    update_timing -full
    snap latency
  }
  if {$v eq "si"} { set_delay_cal_mode -siAware true; update_timing -full; snap si }
  if {$v eq "noocv"} { set_analysis_mode -analysisType single; update_timing -full; snap noocv }
  if {$v eq "pathnets"} {
    file mkdir $D/pathnets
    set i 0
    set fh [open $::env(DIAG_PAIRS_FILE)]
    foreach line [split [string trim [read $fh]] "\n"] {
      incr i
      catch {report_delay_calculation -from [lindex $line 0] -to [lindex $line 1] -max -outfile $D/pathnets/net_$i.rpt}
    }
    close $fh
  }
  if {$v eq "endpoint"} {
    file mkdir $D/endpoint
    set ep [lindex $::env(DIAG_ENDPOINT) 0]
    foreach e {rise fall} {
      report_timing -late -to $ep -$e -max_paths 1 -path_type full_clock -net > $D/endpoint/setup_to_endpoint_$e.rpt
    }
  }
  if {$v eq "holdlist"} {
    file mkdir $D/holdlist
    report_timing -early -max_paths 400 -nworst 1 -path_type end -max_slack 0.10 > $D/holdlist/hold_endpoints_slow.rpt
    report_timing -late  -max_paths 400 -nworst 1 -path_type end -max_slack 0.30 > $D/holdlist/setup_endpoints_slow.rpt
  }
  if {$v eq "hold_ep"} {
    file mkdir $D/hold_ep
    set fh [open $D/hold_ep/slow_slack_of_fast_critical.txt w]
    set in [open $::env(DIAG_EP_FILE)]
    foreach ep [split [string trim [read $in]] "\n"] {
      set c [report_timing -early -to $ep -max_paths 1 -collection]
      puts $fh "$ep [get_property $c slack]"
    }
    close $in; close $fh
  }
}
exit
