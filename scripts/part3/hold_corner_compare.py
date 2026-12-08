#!/usr/bin/env python3
"""3.2(c) supplemental. Two modes:
  hold_corner_compare.py --list FAST_ENDPOINTS.rpt OUT_LIST.txt      top-20 tightest fast-corner hold endpoints (pin names)
  hold_corner_compare.py FAST_ENDPOINTS.rpt SLOW_SLACK.txt OUT.json  merge: fast slack vs slow slack of the same endpoints"""
import re, sys, json
def parse(p):
    L = open(p, errors='replace').read().splitlines(); out = {}; i = 0
    while i < len(L):
        m = re.match(r'^\s+(\d+)\s+(\S+) ([\^v])\s+(VIOLATED|MET) (Hold|Removal)', L[i])
        if m:
            ep, edge = m.group(2), m.group(3)
            j = i + 1; sl = None
            while j < len(L) and not re.match(r'^\s+\d+\s+\S+ [\^v]\s+(VIOLATED|MET)', L[j]):
                fl = re.findall(r'(?<![\w.])-?\d+\.\d{3}(?![\w.])', L[j])
                if fl and sl is None: sl = float(fl[0])
                j += 1
            out.setdefault(ep, sl); i = j
        else: i += 1
    return out
if sys.argv[1] == '--list':
    fast = parse(sys.argv[2])
    top = sorted(fast.items(), key=lambda kv: kv[1] if kv[1] is not None else 9)[:20]
    open(sys.argv[3], 'w').write('\n'.join(k for k, v in top) + '\n')
else:
    fast = parse(sys.argv[1]); rows = []
    for l in open(sys.argv[2]).read().split('\n'):
        if l.strip():
            ep, sl = l.split(); rows.append({'endpoint': ep, 'fast_slack': fast.get(ep), 'slow_slack': float(sl)})
    json.dump(rows, open(sys.argv[3], 'w'), indent=1)
