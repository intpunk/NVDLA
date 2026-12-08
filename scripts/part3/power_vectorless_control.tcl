# CONTROL (not a result): same design/SPEF/mode as scripts/power.tcl but NO VCD,
# to prove the workload VCD changes the power number.
source scripts/setup.tcl
file mkdir $OUT/reports/control
restoreDesign $OUT/db/final.enc.dat $DESIGN
spefIn -rc_corner rc_typ $OUT/$DESIGN.spef
set_power_analysis_mode -reset
set_power_analysis_mode -method static -report_missing_nets true
set_power_output_dir $OUT/reports/control/power_work
report_power -view view_tt -outfile $OUT/reports/control/vectorless_power.rpt
exit
