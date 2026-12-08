#!/usr/bin/env bash
# diagnostic GLS (routed netlist + SDF) with extra dump, stops at 340 ns
CV=/vast/projects/radway/cad-tools/pdks/gsclib045_all_v4.8/gsclib045/verilog/slow_vdd1v0_basicCells.v
xrun -q -sv -define NO_REF -define GLS -define SDF_FILE=\"out/cmac_top.sdf\" -timescale 1ns/1ps -access +rwc -maxdelays \
  -xmlibdirname out/xm_probe tb/tb_cmac.sv out/cmac_top.pnr.v -v $CV part3/probe_gls.sv \
  +tclk=${1:-2.19} +seed=1 +stripes=400 -input part3/run340.tcl > out/probe_gls.log 2>&1
ls -la out/probe_gls.vcd; grep -a -c "Timing violation" out/probe_gls.log
