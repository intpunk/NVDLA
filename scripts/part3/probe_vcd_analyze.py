#!/usr/bin/env python3
"""Reads the diagnostic GLS VCD (part3/probe_gls.sh) and prints the transitions of the worst-setup-path nets
between the launch edge and the first setup violation. usage: probe_vcd_analyze.py probe_gls.vcd [t_lo_ps t_hi_ps]"""
import sys
f = sys.argv[1]; lo, hi = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (333900, 336600)
lines = open(f).read().split('\n'); scope = []; names = {}; i = 0
while i < len(lines):
    l = lines[i]
    if l.startswith('$scope'): scope.append(l.split()[2])
    elif l.startswith('$upscope'): scope.pop()
    elif l.startswith('$var'):
        p = l.split(); names.setdefault(p[3], []).append('.'.join(scope) + '.' + ' '.join(p[4:-1]))
    elif l.startswith('$enddefinitions'): i += 1; break
    i += 1
want = ['dat_actv_data[18]', 'FE_OFN230', 'FE_OFN233', 'n_153', 'n_230', 'n_581', 'n_915', 'n_1028', 'n_1107', 'st3_2277_reg.delayed_D', 'st3_2277_reg.delayed_CK']
sel = {k: n for k, ns in names.items() for n in ns if any(w in n for w in want) and 'u_core' in n and ('u_mac_0.u_dot' in n or 'dat_actv_data[18]' in n or 'FE_OFN230' in n)}
t = 0
for l in lines[i:]:
    if not l: continue
    if l[0] == '#': t = int(l[1:]); continue
    if l[0] in '01xzXZ' and lo <= t <= hi and l[1:] in sel: print(t, sel[l[1:]].replace('tb_cmac.dut.u_core.', ''), l[0])
