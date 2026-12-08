# ESE 5700 Project 2 -- power of the routed design in Innovus.
#   make power   (after make pnr and make gls_power)
# The activity is out/cmac_gls.vcd: the power workload simulated on the
# routed netlist with SDF; the design instance is tb_cmac/dut.
# Complete the TODO section.
source scripts/setup.tcl
file mkdir $OUT/reports
restoreDesign $OUT/db/final.enc.dat $DESIGN

# ---- 3.7: vector-based power of the +power workload.
# Parasitics: the same Quantus sign-off SPEF that Tempus and the SDF used.
spefIn -rc_corner rc_typ $OUT/$DESIGN.spef
set_power_analysis_mode -reset
set_power_analysis_mode -method static -report_missing_nets true
set_power_output_dir $OUT/reports/power_work
# Activity: the routed-netlist + SDF workload VCD, scope tb_cmac.dut
read_activity_file -reset
read_activity_file -format VCD -scope tb_cmac/dut $OUT/cmac_gls.vcd
report_power -view view_tt -outfile $OUT/reports/signoff_power.rpt
# breakdowns for 3.7
report_power -view view_tt -clock_network all  -outfile $OUT/reports/signoff_power_clock_network.rpt
report_power -view view_tt -cell_type all -sort total -outfile $OUT/reports/signoff_power_cells.rpt
report_power -view view_tt -hierarchy all -outfile $OUT/reports/signoff_power_hier.rpt
report_power -view view_tt -clock_gating_efficiency -outfile $OUT/reports/signoff_power_cge.rpt
report_power -view view_tt -leakage -outfile $OUT/reports/signoff_power_leakage.rpt
report_power -view view_tt -comb_seq_power -instances $DESIGN -outfile $OUT/reports/signoff_power_comb_seq.rpt

exit
