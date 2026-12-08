# ESE 5700 Project 2 -- logic synthesis of cmac_top in Cadence Genus.
#   make syn
# Complete the TODO sections. The rest of the kit reads the outputs at the
# bottom, so keep their names: out/cmac_top.syn.v (make gls0, make pnr),
# out/cmac_top.syn.sdc and out/lec.do (make lec).
source scripts/setup.tcl
file mkdir $OUT/reports

# ---- libraries
set_db init_lib_search_path $LIB_DIR
set_db library $LIB_FILES
set_db lef_library $LEF_FILES

# ---- 1.4d clock gating: Genus infers library ICGs for enable registers
set_db lp_insert_clock_gating true

# ---- read and elaborate the RTL named in rtl/filelist.f
set rtl_files {}
foreach line [split [read [open $RTL_FILELIST]] "\n"] {
  set line [string trim $line]
  if {$line ne "" && ![string match "//*" $line]} { lappend rtl_files $line }
}
set_db hdl_language sv
read_hdl -define SYNTHESIS $rtl_files
elaborate $DESIGN
read_sdc $SDC_FILE

# ---- keep the hierarchy so area and power can be reported per submodule (1.2a, 1.2b)
set_db auto_ungroup none

# ---- 1.2: synthesize the design to the library (generic -> map -> optimize)
syn_generic
syn_map
syn_opt

# ---- TODO(1.4): your synthesis-side optimizations. Record every setting
# you change in the ablation table.
# (none in the baseline run)

# ---- outputs first (so a failing report cannot lose the netlist)
write_hdl > $OUT/$DESIGN.syn.v
write_sdc > $OUT/$DESIGN.syn.sdc
write_do_lec -golden_design rtl -revised_design $OUT/$DESIGN.syn.v \
             -logfile $OUT/reports/lec.log > $OUT/lec.do

# ---- reports for 1.2 to 1.4, written to $OUT/reports/syn_*.rpt.
set R $OUT/reports
report_area > $R/syn_area.rpt
report_area -depth 4 > $R/syn_area_hier.rpt
report_gates > $R/syn_gates.rpt
report_timing -max_paths 1 > $R/syn_timing.rpt
report_timing -max_paths 10 -nworst 1 > $R/syn_timing10.rpt
report_qor > $R/syn_qor.rpt
# per-pipeline-stage worst path (generated dot trees name their registers st<level>_*, stcpa)
foreach st {st0 st1 st2 st3 st4 st5 st6 st7 st8 stcpa} {
  catch {report_timing -to [get_db pins -if ".name == *u_dot/${st}_*reg*/D"] -max_paths 1 > $R/syn_timing_$st.rpt}
}
# I/O path timing (1.4e): worst input-to-register and register-to-output paths
catch {report_timing -from [all_inputs] -max_paths 1 > $R/syn_timing_in2reg.rpt}
catch {report_timing -to [all_outputs] -max_paths 1 > $R/syn_timing_reg2out.rpt}
catch {report_clock_gates > $R/syn_clock_gates.rpt}

# Power with activity: the RTL power workload (make vcd writes $OUT/cmac_rtl.vcd;
# the design instance in the testbench is tb_cmac/dut).
set VCD $OUT/cmac_rtl.vcd
if {[file exists $VCD]} {
  puts "VCD-READ: $VCD (mtime [file mtime $VCD])"
  read_vcd -vcd_scope tb_cmac/dut $VCD
} else {
  puts "VCD-MISSING: power below is NOT workload-based"
}
report_power > $R/syn_power.rpt
report_power -depth 3 > $R/syn_power_hier.rpt
catch {report_power -by_hierarchy > $R/syn_power_hier_alt.rpt}
exit
