#!/usr/bin/env python3
"""From the official worst-setup-path report derive the design-specific inputs of the
diagnostic stage (no hard-coded names):
   <out>/path_pairs.txt  driver-pin load-pin   (net arcs of the data path, in order)
   <out>/path_nets.txt   net names (for the SPEF comparison)
   <out>/endpoint.txt    "<pin> <rise|fall>"   (worst setup endpoint and its edge)
usage: prep_diag.py sta_setup_worst.rpt outdir"""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import path_tables as pt
text = open(sys.argv[1], errors='replace').read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
hdr, launch, cap = pt.split_blocks(text)
idx = pt.breakdown(launch); data = launch[idx + 1:]
pairs, nets = [], []
isout = lambda p: re.search(r'/(Y|S|CO|Z|QN|Q|ECK)$', p) is not None
for i in range(len(data) - 1):
    a, b = data[i], data[i + 1]
    if isout(a['pin']) and not isout(b['pin']) and a['net'] == b['net']:
        pairs.append((a['pin'], b['pin'])); nets.append(a['net'])
ep, edge = hdr['endpoint']
open(os.path.join(out, 'path_pairs.txt'), 'w').write('\n'.join(f'{a} {b}' for a, b in pairs) + '\n')
open(os.path.join(out, 'path_nets.txt'), 'w').write('\n'.join(nets) + '\n')
open(os.path.join(out, 'endpoint.txt'), 'w').write(f"{ep} {'rise' if edge == '^' else 'fall'}\n")
print(len(pairs), 'net arcs;', ep, edge)
