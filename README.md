# ESE 5700 Project 2 starter kit

One NVDLA (nv_small) convolution MAC partition, taken from RTL to sign-off.
The handout (`ese5700-project2.pdf`) is the specification. This file lists
the kit's contents and commands.

| Path | What it is | Edit? |
|---|---|---|
| `rtl/cmac_top.v` | top level: flat ports, tie-offs, pvld/pd realignment | yes, keep the ports |
| `rtl/nvdla/*.v` | NVDLA `NV_NVDLA_CMAC_core` and its submodules (generated, nv_small) | yes |
| `rtl/NV_CLK_gate_power.v` | pass-through stand-in for NVDLA's clock-gate cell | yes |
| `rtl/filelist.f` | design sources in compile order, read by every tool | add your files |
| `ref/ref_cmac.v` | frozen baseline (modules renamed `REF_*`) run beside yours | no |
| `tb/tb_cmac.sv` | self-checking testbench and power workload | no |
| `constraints/cmac_top.sdc` | timing constraints | `CLK_PERIOD` only |
| `scripts/setup.tcl` | library, LEF, QRC and corner paths | no |
| `scripts/genus.tcl` | synthesis skeleton (Part 1) | complete the TODOs |
| `scripts/innovus.tcl` | place-and-route skeleton (Part 2) | complete the TODOs |
| `scripts/mmmc.tcl` | the single analysis view | no |
| `scripts/tempus.tcl` | STA skeleton (Part 3) | complete the TODOs |
| `scripts/power.tcl` | power-analysis skeleton (Part 3) | complete the TODOs |
| `scripts/sta_metrics.tcl` | leaderboard timing numbers, also used by the official sign-off | no |
| `tools/fom.py` | figure-of-merit calculator | no |
| `tools/submit.py` | packages a leaderboard submission (`make submit`) | no |

The tool scripts are skeletons: each keeps the inputs, stage structure and
output files the rest of the kit depends on, and marks what you write with
`TODO(<handout section>)`. Keep the output file names.

Quick start:

```sh
make sim                 # RTL vs. golden model; expect "tb_cmac: PASS"
make vcd                 # power workload -> out/cmac_rtl.vcd
make syn                 # Genus
make lec                 # Conformal: RTL == netlist
make pnr                 # Innovus (STAGES="floorplan place" to run a subset)
make sta                 # Tempus, one corner for setup and hold
make gls                 # SDF gate-level simulation of the routed netlist
make gls_power power     # sign-off power from the routed netlist's activity
make drc lvs             # Pegasus sign-off DRC and LVS of the routed GDS
make fom AREA=... POWER=...
make submit TEAM=... AREA=... POWER=...   # leaderboard tarball for Canvas
```

## Running on PARCC

The Cadence tools run only on PARCC compute nodes, inside the course's CAD
container; never run them on a login node. Icarus is not installed there, so
use `SIM=xrun` for `make sim` and `make vcd`. Two ways in:

**A desktop (for the GUIs).** In Open OnDemand start an *Interactive Desktop*
with `custom_sif=/vast/projects/radway/cad-tools/cad-container-image-ood-latest.sif`,
`native_desktop=0`, queue `genoa-std-mem`, 8 cores. Its terminal is already
in the container; load the tools once per terminal, then run `make` as usual:

```sh
source /vast/projects/radway/cad-tools/etc/cad-container-shell-init.sh
module load xcelium conformal tempus genus innovus quantus pegasus
```

**One job per command, from a login node.** Each `srun` runs one `make`
target on a compute node and prints its output in your terminal (use `tmux`,
since a long run outlives an ssh session):

```sh
cad() {
  srun -A radway-ese-5700-fall -p genoa-std-mem -c 8 --time=04:00:00 \
    --container-image=/vast/projects/radway/cad-tools/cad-container-image-slurm-latest.sqsh \
    --container-mounts=/vast/projects/radway:/vast/projects/radway --container-workdir="$PWD" \
    bash -c 'source /vast/projects/radway/cad-tools/etc/cad-container-shell-init.sh
             module load xcelium conformal tempus genus innovus quantus pegasus
             '"$*"
}
cad make syn
cad make pnr
```

Do not pass `--mem`: PARCC derives it from the core count. Genus and Innovus
use up to 8 cores; the simulations need one (`-c 1`).

The NVDLA sources are from <https://github.com/nvdla/hw> (branch `nv_small`,
commit `771f20c`), generated with the repository's `tmake` flow with
`USE_DESIGNWARE=0` and the `//:` template comments removed; they are
distributed under the NVIDIA Open NVDLA License in `rtl/nvdla/LICENSE.NVDLA`.
