# SUPPLEMENTAL (3.2c diagnostic only): same constraints and RC corner as
# scripts/mmmc.tcl, library swapped to the gsclib045 fast corner (1.1 V, fast
# process). NOT the official sign-off corner.
create_library_set -name libs_ff -timing [list $GSCLIB/timing/fast_vdd1v0_basicCells.lib]
create_rc_corner   -name rc_typ -qx_tech_file $QRC_TECH -T 125
create_delay_corner -name dc_ff -library_set libs_ff -rc_corner rc_typ
create_constraint_mode -name func -sdc_files [list $SDC_FILE]
create_analysis_view -name view_ff -constraint_mode func -delay_corner dc_ff
set_analysis_view -setup [list view_ff] -hold [list view_ff]
