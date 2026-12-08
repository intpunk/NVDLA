#!/usr/bin/env python3
"""Section 3.1: compare two SPEF files (Innovus post-route estimate vs Quantus
sign-off) on the same design.  Pure python (no numpy).

  spef_compare.py --a innovus.spef --b quantus.spef [--nets netlist.txt] --out out.json

Design totals  : number of nets, sum of ground caps, sum of coupling caps
                 (each coupling cap counted once), total cap = ground+coupling,
                 sum of all resistor values, number of resistors.
Per net (--nets): total C (ground + coupling), ground C, coupling C,
                 sum of segment R, driver->each-sink effective resistance (R_eff,
                 point-to-point), and a wire-only Elmore delay to the slowest sink
                 (pin capacitance is NOT in these SPEFs: *DESIGN_FLOW PIN_CAP NONE).
Units are normalised to fF / ohm / ps.
"""
import argparse, json, re, sys, math
from collections import defaultdict

def parse(path):
    txt = open(path, errors='replace').read().splitlines()
    cscale = 1.0; rscale = 1.0
    nm = {}
    nets = {}
    i = 0; n = len(txt)
    cunit = {'FF': 1.0, 'PF': 1000.0}
    runit = {'OHM': 1.0, 'KOHM': 1000.0}
    sect = None
    cur = None
    delim = '/'
    for line in txt:
        if not line or line.startswith('//'): continue
        if line.startswith('*C_UNIT'):
            _, v, u = line.split(); cscale = float(v) * cunit[u.upper()]
        elif line.startswith('*R_UNIT'):
            _, v, u = line.split(); rscale = float(v) * runit[u.upper()]
        elif line.startswith('*NAME_MAP'): sect = 'map'
        elif line.startswith('*PORTS'): sect = 'ports'
        elif line.startswith('*D_NET'):
            f = line.split()
            cur = {'name': f[1], 'total': float(f[2]) * cscale, 'conn': [], 'cap': [], 'res': []}
            nets[f[1]] = cur; sect = 'dnet'
        elif line.startswith('*END'): cur = None; sect = None
        elif sect == 'map' and line.startswith('*'):
            f = line.split(None, 1)
            if len(f) == 2: nm[f[0]] = f[1].strip()
        elif cur is not None:
            if line.startswith('*CONN'): sect = 'conn'; continue
            if line.startswith('*CAP'): sect = 'cap'; continue
            if line.startswith('*RES'): sect = 'res'; continue
            f = line.split()
            if sect == 'conn' and f[0] in ('*P', '*I'):
                cur['conn'].append((f[0], f[1], f[2]))
            elif sect == 'cap':
                if len(f) == 3: cur['cap'].append((f[1], None, float(f[2]) * cscale))
                elif len(f) == 4: cur['cap'].append((f[1], f[2], float(f[3]) * cscale))
            elif sect == 'res' and len(f) == 4:
                cur['res'].append((f[1], f[2], float(f[3]) * rscale))
    def rn(tok):
        # *123  or *123:pin or *123:7 (internal node of net *123) -> resolved name
        if ':' in tok:
            a, b = tok.split(':', 1)
            return nm.get(a, a) + ':' + b
        return nm.get(tok, tok)
    out = {}
    for k, d in nets.items():
        name = nm.get(k, k)
        d['name'] = name
        out[name] = d
    return out, rn

def effective(d, rn):
    """driver -> sinks: R_eff (ohm) and wire-only Elmore (ps) to slowest sink."""
    conn = d['conn']
    driver = None
    for t, node, dr in conn:
        if (t == '*P' and dr == 'I') or (t == '*I' and dr == 'O'):
            driver = node; break
    sinks = [node for t, node, dr in conn if node != driver]
    if driver is None: return None
    adj = defaultdict(list)
    for a, b, r in d['res']:
        adj[a].append((b, r)); adj[b].append((a, r))
    gcap = defaultdict(float)
    for a, b, c in d['cap']:
        gcap[a] += c                       # coupling treated as cap to a quiet ground
        if b is not None and ':' in b and b.split(':')[0] == a.split(':')[0]: gcap[b] += c
    # tree walk from the driver (loops: first-reached path; flagged)
    parent = {driver: None}; order = [driver]; q = [driver]; loops = 0
    ru = {driver: 0.0}
    while q:
        x = q.pop(0)
        for y, r in adj[x]:
            if y not in parent:
                parent[y] = (x, r); ru[y] = ru[x] + r; order.append(y); q.append(y)
            elif parent[x] is None or parent[x][0] != y: loops += 1
    # downstream cap
    down = defaultdict(float)
    for x in reversed(order):
        down[x] += gcap.get(x, 0.0)
        if parent[x] is not None: down[parent[x][0]] += down[x]
    res = {}
    for s in sinks:
        if s not in parent: res[s] = (float('nan'), float('nan')); continue
        # elmore
        e = 0.0; x = s
        while parent[x] is not None:
            p, r = parent[x]; e += r * down[x]; x = p
        res[s] = (ru[s], e * 1e-15 * 1e12)   # ohm*fF -> ps
    return {'driver': rn(driver), 'sinks': {rn(s): v for s, v in res.items()}, 'loops': loops // 2}

def totals(nets):
    g = 0.0; c = 0.0; r = 0.0; nr = 0; ncoup = 0
    mism = 0
    for d in nets.values():
        gg = sum(x for a, b, x in d['cap'] if b is None)
        cc = sum(x for a, b, x in d['cap'] if b is not None)
        g += gg; c += cc; ncoup += sum(1 for a, b, x in d['cap'] if b is not None)
        r += sum(x for a, b, x in d['res']); nr += len(d['res'])
        if abs(d['total'] - (gg + cc)) > 1e-3 + 0.01 * d['total']: mism += 1
    return {'nets': len(nets), 'ground_fF': g, 'coupling_entries_fF_sum_per_net': c,
            'coupling_fF_counted_once': c / 2.0, 'total_fF': g + c / 2.0,
            'sum_dnet_total_fF': sum(d['total'] for d in nets.values()),
            'resistors': nr, 'sum_R_ohm': r, 'nets_total_vs_parts_mismatch': mism,
            'coupling_cap_entries': ncoup}

def netrow(d, rn):
    gg = sum(x for a, b, x in d['cap'] if b is None)
    cc = sum(x for a, b, x in d['cap'] if b is not None)
    e = effective(d, rn)
    return {'total_fF': d['total'], 'ground_fF': gg, 'coupling_fF': cc,
            'sum_R_ohm': sum(x for a, b, x in d['res']), 'n_res': len(d['res']), 'eff': e}

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--a', required=True); ap.add_argument('--b', required=True)
    ap.add_argument('--nets'); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    A, rnA = parse(a.a); B, rnB = parse(a.b)
    res = {'a_file': a.a, 'b_file': a.b, 'totals_a': totals(A), 'totals_b': totals(B),
           'common_nets': len(set(A) & set(B)), 'only_a': len(set(A) - set(B)), 'only_b': len(set(B) - set(A)),
           'nets': {}}
    # per-net ratio statistics over all common nets
    ratios = []
    for k in set(A) & set(B):
        if A[k]['total'] > 0: ratios.append(B[k]['total'] / A[k]['total'])
    ratios.sort()
    if ratios:
        res['net_total_C_ratio_b_over_a'] = {'median': ratios[len(ratios)//2], 'p10': ratios[len(ratios)//10],
                                             'p90': ratios[9*len(ratios)//10], 'n': len(ratios)}
    if a.nets:
        for nname in [l.strip() for l in open(a.nets) if l.strip() and not l.startswith('#')]:
            row = {}
            for tag, N, rn in (('a', A, rnA), ('b', B, rnB)):
                row[tag] = netrow(N[nname], rn) if nname in N else None
            res['nets'][nname] = row
    json.dump(res, open(a.out, 'w'), indent=1, default=lambda o: None if (isinstance(o, float) and math.isnan(o)) else o)
    ta, tb = res['totals_a'], res['totals_b']
    print('nets A/B', ta['nets'], tb['nets'], 'common', res['common_nets'])
    for k in ('ground_fF', 'coupling_fF_counted_once', 'total_fF', 'sum_dnet_total_fF', 'sum_R_ohm', 'resistors', 'nets_total_vs_parts_mismatch'):
        print(f'{k:34s} A={ta[k]:14.2f} B={tb[k]:14.2f}  B/A={tb[k]/ta[k] if ta[k] else float("nan"):.4f}')
