# ESE 5700 Project 2 -- place and route of cmac_top in Cadence Innovus.
#   make pnr                       all stages
#   make pnr STAGES="floorplan"    one stage at a time (each saves a database
#                                  in out/db/ and the next one restores it)
# Complete the TODO sections. Keep the database names and the outputs of
# the finish stage: make sta, make gls, make power and make submit read them.
source scripts/setup.tcl
file mkdir $OUT/reports $OUT/db

set STAGES [expr {[info exists env(STAGES)] && $env(STAGES) ne "" ?
                  $env(STAGES) : "floorplan place cts route finish"}]

proc save_db {stage} {
  global OUT
  # saveDesign cannot replace an existing database on PARCC's file system
  # (Tcl's recursive delete fails there), so remove the old one first
  exec rm -rf $OUT/db/$stage.enc $OUT/db/$stage.enc.dat $OUT/db/$stage.enc.dat.tmp
  saveDesign $OUT/db/$stage.enc
}

proc restore_after {stage} {
  global OUT DESIGN
  restoreDesign $OUT/db/$stage.enc.dat $DESIGN
}


# ---- Part 3 (3.1): sign-off extraction and exports, shared by the finish and
# export stages. Expects a routed, filled design to be loaded.
#   1. Innovus's own post-route estimate (engine postRoute, effort medium,
#      the mode timeDesign -postRoute used in Part 2)  -> reports/extract/
#   2. netlists, DEF and GDS
#   3. Quantus sign-off extraction (effort signoff) -> $OUT/$DESIGN.spef
proc p3_extract_and_export {} {
  global OUT DESIGN GDS_MAP CELL_GDS QRC_LAYERMAP
  file mkdir $OUT/reports/extract
  # 1. Innovus estimate, written before the Quantus run replaces it
  setExtractRCMode -engine postRoute -effortLevel medium -coupled true
  extractRC
  rcOut -spef $OUT/reports/extract/$DESIGN.innovus.spef -rc_corner rc_typ
  timeDesign -postRoute -outDir $OUT/reports/extract/innovus_est_setup
  timeDesign -postRoute -hold -outDir $OUT/reports/extract/innovus_est_hold
  # 2. exports
  saveNetlist $OUT/$DESIGN.pnr.v
  saveNetlist $OUT/$DESIGN.pnr.lvs.v -includePowerGround -excludeLeafCell
  defOut -floorplan -netlist -routing $OUT/$DESIGN.def
  streamOut $OUT/$DESIGN.gds -mapFile $GDS_MAP -merge $CELL_GDS -units 2000 -mode ALL
  # 3. Quantus sign-off extraction (runs qrc under Innovus; layer map from the course)
  setExtractRCMode -engine postRoute -effortLevel signoff -coupled true \
      -lefTechFileMap $QRC_LAYERMAP
  extractRC
  rcOut -spef $OUT/$DESIGN.spef -rc_corner rc_typ
}

# ======================================================== 1. floorplan
if {[lsearch $STAGES floorplan] >= 0} {
  set init_verilog   $OUT/$DESIGN.syn.v
  set init_top_cell  $DESIGN
  set init_lef_file  $LEF_FILES
  set init_mmmc_file scripts/mmmc.tcl
  set init_pwr_net   $PWR_NET
  set init_gnd_net   $GND_NET
  init_design

  # ---- TODO(2.1): core size and shape.
  floorPlan -coreMarginsBy die -site CoreSite -r 1.0 0.70 15 15 15 15
  
  puts "INFO: Core box = [dbGet top.fplan.coreBox]"
  puts "INFO: Die box = [dbGet top.fplan.boxes]"
  # ---- TODO(2.1): pin placement.

  # Create bus-bit names such as dat_data[0]
  proc make_bus_pins {base width} {
      set pins {}
      for {set i 0} {$i < $width} {incr i} {
          lappend pins [format {%s[%d]} $base $i]
      }
      return $pins
  }

  # Activation inputs - LEFT
  set dat_pins [concat \
      [make_bus_pins dat_data 64] \
      [make_bus_pins dat_mask 8] \
      [make_bus_pins dat_pd 9] \
      {dat_pvld}]

  # Weight inputs - BOTTOM
  set wt_pins [concat \
      [make_bus_pins wt_data 64] \
      [make_bus_pins wt_mask 8] \
      [make_bus_pins wt_sel 4] \
      {wt_pvld}]

  # Output signals - RIGHT
  set out_pins [concat \
      [make_bus_pins out_data 76] \
      [make_bus_pins out_mask 4] \
      [make_bus_pins out_pd 9] \
      {out_pvld done}]

  # Clock and reset - TOP
  set control_pins {clk rstn}

  # Confirm that every intended port exists
  set all_pins [concat \
      $dat_pins $wt_pins $out_pins $control_pins]

  set existing_ports [dbGet top.terms.name]

  foreach pin $all_pins {
      if {[lsearch -exact $existing_ports $pin] < 0} {
          error "Port not found in imported netlist: $pin"
      }
  }

  if {[llength $all_pins] != 252} {
      error "Unexpected pin count: [llength $all_pins]"
  }

  # Place signal pins on the die boundary
  setPinAssignMode -pinEditInBatch true

  # Left: activation inputs, horizontal layer
  editPin -pin $dat_pins \
      -side LEFT -layer Metal3 \
      -spreadType CENTER -spacing 2.0 \
      -fixOverlap 1 -unit MICRON

  # Bottom: weight inputs, vertical layer
  editPin -pin $wt_pins \
      -side BOTTOM -layer Metal4 \
      -spreadType CENTER -spacing 2.0 \
      -fixOverlap 1 -unit MICRON

  # Right: output signals, horizontal layer
  editPin -pin $out_pins \
      -side RIGHT -layer Metal3 \
      -spreadType CENTER -spacing 2.0 \
      -fixOverlap 1 -unit MICRON

  # Top: clock and reset, vertical layer
  editPin -pin $control_pins \
      -side TOP -layer Metal4 \
      -spreadType CENTER -spacing 20.0 \
      -fixOverlap 1 -unit MICRON

  setPinAssignMode -pinEditInBatch false

  # Verify pin assignment
  file mkdir out/reports
  checkPinAssignment -outFile out/reports/pin_assignment.rpt

  puts "INFO: Activation pins = [llength $dat_pins]"
  puts "INFO: Weight pins = [llength $wt_pins]"
  puts "INFO: Output pins = [llength $out_pins]"
  puts "INFO: Control pins = [llength $control_pins]"
  puts "INFO: Pin assignment check completed"
  # ---- TODO(2.2): power and ground connections and the power grid.
  # Connect the standard-cell power and ground pins
  globalNetConnect $PWR_NET -type pgpin \
      -pin $PWR_PIN -inst * -verbose

  globalNetConnect $GND_NET -type pgpin \
      -pin $GND_PIN -inst * -verbose

  # Connect logical constant nets
  globalNetConnect $PWR_NET -type tiehi
  globalNetConnect $GND_NET -type tielo

  # Initial power-grid parameters (um)
  set PG_RING_WIDTH    4.0
  set PG_RING_SPACING  2.0
  set PG_RING_OFFSET   2.0

  set PG_STRIPE_WIDTH   3.0
  set PG_STRIPE_SPACING 2.0
  set PG_STRIPE_PITCH  40.0

  # VDD/VSS rings around the core
  # Metal9: horizontal
  # Metal8: vertical

  addRing -nets {VDD VSS} \
      -type core_rings -follow core \
      -layer {top Metal9 bottom Metal9 \
              left Metal8 right Metal8} \
      -width $PG_RING_WIDTH \
      -spacing $PG_RING_SPACING \
      -offset $PG_RING_OFFSET

  # Vertical stripes
  addStripe -nets {VDD VSS} \
      -layer Metal8 \
      -direction vertical \
      -width $PG_STRIPE_WIDTH \
      -spacing $PG_STRIPE_SPACING \
      -set_to_set_distance $PG_STRIPE_PITCH \
      -start_from left

  # Horizontal stripes
  addStripe -nets {VDD VSS} \
      -layer Metal9 \
      -direction horizontal \
      -width $PG_STRIPE_WIDTH \
      -spacing $PG_STRIPE_SPACING \
      -set_to_set_distance $PG_STRIPE_PITCH \
      -start_from bottom

  # Connect local standard-cell PG rails to the grid
  sroute -nets {VDD VSS} -connect {corePin}
  
  puts "PG DEBUG: Checking power grid geometry"

  foreach netname {VDD VSS} {

      set net_obj [dbGet -p top.nets.name $netname]

      if {$net_obj eq "0x0" || [llength $net_obj] == 0} {
          puts "PG CHECK: $netname net NOT FOUND"
          continue
      }

      set wires [dbGet $net_obj.sWires]

      if {$wires eq "0x0" || [llength $wires] == 0} {
          puts "PG CHECK: $netname has NO special wires"
      } else {
          puts "PG CHECK: $netname has [llength $wires] special wire objects"
      }
  }  


  # 2.2 - Verify power-grid connectivity
  file mkdir out/reports

  verifyConnectivity \
      -type special \
      -net {VDD VSS} \
      -noAntenna \
      -report out/reports/pg_connectivity.rpt

  puts "INFO: Power-grid connectivity check completed."
  save_db floorplan
}

# ======================================================== 2. placement
if {[lsearch $STAGES place] >= 0} {
  if {[lsearch $STAGES floorplan] < 0} { restore_after floorplan }

  # ---- TODO(2.3): placement and pre-CTS optimization; reports.
  file mkdir $OUT/reports

  # Scan-aware placement configuration
  # No DFT scan chains are defined in this flow.
  # Keep the synthesized netlist unchanged.

  setPlaceMode -place_global_ignore_scan true
  setPlaceMode -place_global_reorder_scan false
  setPlaceMode -place_global_exp_allow_missing_scan_chain true

  # Global placement
  placeDesign

  # Pre-CTS timing optimization
  optDesign -preCTS

  # Final legalization
  refinePlace

  # Check placement legality
  checkPlace $OUT/reports/place_legality.rpt

  # Report pre-CTS setup timing
  timeDesign -preCTS -outDir $OUT/reports/preCTS

  puts "INFO: Placement and pre-CTS optimization completed."
  save_db place
}

# ======================================================== 3. clock tree
if {[lsearch $STAGES cts] >= 0} {
  if {[lsearch $STAGES place] < 0} { restore_after place }

  # ---- TODO(2.4): clock-tree synthesis and post-CTS optimization; reports.
  
  file mkdir $OUT/reports/postCTS

  # Clock tree targets, in ns
  set_ccopt_property target_skew 0.05
  set_ccopt_property target_max_trans 0.10

  # Generate CTS specification
  create_ccopt_clock_tree_spec

  # Build the clock tree
  clock_opt_design -cts

  # Measure initial post-CTS timing before fixes
  timeDesign -postCTS \
      -outDir $OUT/reports/postCTS/before_fix

  timeDesign -postCTS -hold \
      -outDir $OUT/reports/postCTS/hold_before_fix

  # Post-CTS setup optimization
  optDesign -postCTS

  # Post-CTS hold optimization
  optDesign -postCTS -hold

  # Final timing reports
  timeDesign -postCTS \
      -outDir $OUT/reports/postCTS/setup

  timeDesign -postCTS -hold \
      -outDir $OUT/reports/postCTS/hold

  # Clock tree reports
  report_ccopt_clock_trees \
      -file $OUT/reports/postCTS/clock_trees.rpt

  report_ccopt_skew_groups \
      -file $OUT/reports/postCTS/skew_groups.rpt

  puts "INFO: CTS and post-CTS optimization completed."  

  save_db cts
}

# ======================================================== 4. routing
if {[lsearch $STAGES route] >= 0} {
  if {[lsearch $STAGES cts] < 0} { restore_after cts }

  # ---- TODO(2.5): routing and post-route optimization; reports.
  file mkdir $OUT/reports/postRoute

  # ------------------------------------------
  # Antenna protection
  # ------------------------------------------

  setNanoRouteMode -drouteFixAntenna true

  setNanoRouteMode -routeInsertAntennaDiode true

  setNanoRouteMode -routeAntennaCellName ANTENNA

  # ------------------------------------------
  # Via optimization
  # ------------------------------------------

  setNanoRouteMode \
      -routeConcurrentMinimizeViaCountEffort high

  setNanoRouteMode \
      -drouteUseMultiCutViaEffort high

  # ------------------------------------------
  # Timing and signal integrity
  # ------------------------------------------

  setNanoRouteMode -routeWithTimingDriven true

  setNanoRouteMode -routeWithSiDriven true

  # ------------------------------------------
  # Signal routing layers
  # ------------------------------------------

  setDesignMode -topRoutingLayer 8
  setDesignMode -bottomRoutingLayer 1

  setAnalysisMode \
      -analysisType onChipVariation \
      -cppr both

  # ------------------------------------------
  # Global and detailed routing
  # ------------------------------------------

  routeDesign -globalDetail

  # Initial post-route timing reports
  timeDesign -postRoute \
      -outDir $OUT/reports/postRoute/before_opt

  timeDesign -postRoute -hold \
      -outDir $OUT/reports/postRoute/hold_before_opt

  # ------------------------------------------
  # Post-route timing optimization
  # ------------------------------------------

  optDesign -postRoute

  optDesign -postRoute -hold

  # ------------------------------------------
  # Final timing reports
  timeDesign -postRoute \
      -outDir $OUT/reports/postRoute/setup

  timeDesign -postRoute -hold \
      -outDir $OUT/reports/postRoute/hold

  puts "INFO: Routing and post-route optimization completed."
  save_db route
}

# ======================================================== 5. finish + export
if {[lsearch $STAGES finish] >= 0} {
  if {[lsearch $STAGES route] < 0} { restore_after route }

  # ---- TODO(2.5): finish the layout and run the physical checks.
  file mkdir $OUT/reports/finish

  # Insert filler cells
  addFiller -cell $FILLER_CELLS -prefix FILL

  # Check placement legality
  checkPlace $OUT/reports/finish/place_check.rpt

  # Check design-rule violations
  verify_drc -limit 0 \
    -report $OUT/reports/finish/drc.rpt

  # Check regular signal-net connectivity
  verifyConnectivity -type regular \
    -report $OUT/reports/finish/connectivity_regular.rpt

  # Check special-net connectivity (VDD/VSS)
  verifyConnectivity -type special \
    -report $OUT/reports/finish/connectivity_special.rpt

  # Check process-antenna violations
  verifyProcessAntenna \
    -report $OUT/reports/finish/antenna.rpt

  puts "INFO: Layout finishing and verification completed."
  # ---- TODO(3.1): parasitic extraction for sign-off, written as SPEF.
  #   -> $OUT/$DESIGN.spef   (done in p3_extract_and_export, defined above)
  p3_extract_and_export
  save_db final
}

# ======================================================== 6. export only (Part 3)
# Re-creates the sign-off exports and SPEF from the saved final database
# without repeating filler insertion or any physical step:
#   make pnr STAGES="export"
if {[lsearch $STAGES export] >= 0} {
  if {[lsearch $STAGES finish] < 0} { restore_after final }
  p3_extract_and_export
}
exit
