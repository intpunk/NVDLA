// DIAGNOSTIC ONLY: extra top module that dumps the worst-setup-path region of the
// routed design during GLS (testbench and SDF are untouched).
`timescale 1ns/1ps
module p3_probe;
  initial begin
    $dumpfile("out/probe_gls.vcd");
    $dumpvars(1, tb_cmac.dut);
    $dumpvars(1, tb_cmac.dut.u_core);
    $dumpvars(0, tb_cmac.dut.u_core.u_mac_0.u_dot);
    $dumpvars(1, tb_cmac.dut.u_core.u_active);
  end
endmodule
