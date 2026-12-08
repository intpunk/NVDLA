# Read-only: restores the final database and records the physical facts used by
# the results collector (core box/area, density, instance counts). No design change.
source scripts/setup.tcl
file mkdir $OUT/reports/extract
restoreDesign $OUT/db/final.enc.dat $DESIGN
set fh [open $OUT/reports/extract/design_info.txt w]
set cb [lindex [dbGet top.fPlan.coreBox] 0]
puts $fh "core_box [dbGet top.fPlan.coreBox]"
puts $fh "core_area_um2 [dbGet top.fPlan.coreBox_area]"
puts $fh "die_box [dbGet top.fPlan.box]"
set tot 0; set fill 0; set ff 0; set icg 0
foreach i [dbGet top.insts] {
  incr tot
  set cn [dbGet $i.cell.name]
  if {[string match FILL* $cn]} { incr fill } elseif {[string match *DFF* $cn]} { incr ff } elseif {[string match TLAT* $cn]} { incr icg }
}
puts $fh "instances_total $tot"
puts $fh "instances_filler $fill"
puts $fh "instances_logic_incl_ff [expr {$tot-$fill}]"
puts $fh "flip_flops $ff"
puts $fh "icg_cells $icg"
puts $fh "clk_period [get_property [get_clocks clk] period]"
close $fh
report_area > $OUT/reports/extract/area.rpt
exit
