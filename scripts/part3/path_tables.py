#!/usr/bin/env python3
"""Parse a Tempus `report_timing -path_type full_clock -net` report (default
column format: Pin Edge Net Cell Delay Arrival Required) into a launch-clock /
data / capture-clock breakdown.  Writes JSON and a Markdown table.

usage: path_tables.py <report.rpt> <out_prefix> [--netdelays DIR]  (DIR = report_delay_calculation net_N.rpt, in path order)
"""
import re, sys, json, glob, os

def num(x):
    try: return float(x)
    except: return None

def parse_rows(lines):
    rows = []
    for l in lines:
        f = l.split()
        if len(f) >= 6 and re.match(r'^[\^v]$', f[1]) and re.match(r'^-?\d+\.\d+$', f[-1]) and re.match(r'^-?\d+\.\d+$', f[-2]):
            pin, edge = f[0], f[1]
            arr, req = num(f[-2]), num(f[-1])
            mid = f[2:-2]            # net cell delay   (cell/delay may be '-')
            delay = num(mid[-1]) if mid and mid[-1] != '-' else None
            cell = mid[-2] if len(mid) >= 2 else None
            net = mid[-3] if len(mid) >= 3 else (mid[0] if len(mid) == 2 else None)
            if len(mid) == 3: net, cell = mid[0], mid[1]
            rows.append({'pin': pin, 'edge': edge, 'net': net, 'cell': None if cell == '-' else cell,
                         'delay': delay, 'arrival': arr, 'required': req})
    return rows

def split_blocks(text):
    hdr = {}
    for k, pat in (('slack', r'Slack Time\s+(-?[\d.]+)'), ('arrival', r'\n\s*(?:-\s*)?Arrival Time\s+(-?[\d.]+)'),
                   ('required', r'Required Time\s+(-?[\d.]+)'), ('other_end', r'Other End Arrival Time\s+(-?[\d.]+)'),
                   ('uncertainty', r'[-+] Uncertainty\s+(-?[\d.]+)'), ('setup', r'- Setup\s+(-?[\d.]+)'),
                   ('hold', r'\+ Hold\s+(-?[\d.]+)'), ('removal', r'\+ Removal\s+(-?[\d.]+)'),
                   ('phase', r'Phase Shift\s+(-?[\d.]+)'), ('input_delay', r'\+ Input Delay\s+(-?[\d.]+)'),
                   ('drive_adj', r'Drive Adjustment\s+(-?[\d.]+)')):
        m = re.search(pat, text); hdr[k] = float(m.group(1)) if m else None
    for k, pat in (('check', r'Path 1: (\w+) (\w+) Check'), ('endpoint', r'Endpoint:\s+(\S+)\s+\((.)\)'),
                   ('startpoint', r'Beginpoint:\s+(\S+)\s+\((.)\)')):
        m = re.search(pat, text)
        if m: hdr[k] = m.groups()
    a = text.index('Timing Path:')
    b = text.find('Other End Path:')
    launch = parse_rows(text[a:b if b > 0 else None].splitlines())
    capture = parse_rows(text[b:].splitlines()) if b > 0 else []
    return hdr, launch, capture

def breakdown(launch):
    # launch clock path ends at the launching flop CK; the data path starts there
    idx = None
    for i, r in enumerate(launch):
        if re.search(r'/(CK|CKN)$', r['pin']) and i + 1 < len(launch) and re.search(r'/(Q|QN)$', launch[i+1]['pin']) and launch[i+1]['pin'].rsplit('/',1)[0] == r['pin'].rsplit('/',1)[0]:
            idx = i; break
    return idx

if __name__ == '__main__':
    rpt, outp = sys.argv[1], sys.argv[2]
    nd = None
    if '--netdelays' in sys.argv:
        d = sys.argv[sys.argv.index('--netdelays') + 1]
        nd = []
        for f in sorted(glob.glob(d + '/net_*.rpt'), key=lambda x: int(re.search(r'net_(\d+)', x).group(1))):
            t = open(f).read()
            m = re.search(r'Net delay\s*:\s*([\d.]+) ns ([\d.]+) ns', t)
            nd.append({'net': re.search(r'RC Summary for net (\S+)', t).group(1),
                       'net_cap_fF': float(re.search(r'Net capacitance\s*:\s*([\d.]+) pF', t).group(1)) * 1000,
                       'total_R_ohm': float(re.search(r'Total resistance\s*:\s*([\d.]+) Ohm', t).group(1)),
                       'rc_delay_ps_rise': float(m.group(1)) * 1000, 'rc_delay_ps_fall': float(m.group(2)) * 1000})
    text = open(rpt, errors='replace').read()
    hdr, launch, capture = split_blocks(text)
    idx = breakdown(launch)
    out = {'header': hdr, 'launch_rows': launch, 'capture_rows': capture}
    if idx is not None:
        ck = launch[idx]; q = launch[idx + 1]
        data = launch[idx + 1:]
        out['launch_clock_latency'] = ck['arrival']
        out['clk_to_q'] = q['delay']
        cells = [r for r in data[1:] if r['delay'] is not None and re.search(r'/(Y|S|CO|Z|QN|Q|ECK)$', r['pin'])]
        wires = [r for r in data[1:] if r['delay'] is not None and not re.search(r'/(Y|S|CO|Z|QN|Q|ECK)$', r['pin'])]
        out['data_path_total'] = data[-1]['arrival'] - ck['arrival']
        out['comb_cell_delay_sum'] = sum(r['delay'] for r in cells)
        out['wire_delay_reported_sum_3dp'] = sum(r['delay'] for r in wires)
        out['n_comb_cells'] = len(cells)
        if nd: out['net_rc'] = nd; out['wire_rc_delay_ps_max_sum'] = sum(max(x['rc_delay_ps_rise'], x['rc_delay_ps_fall']) for x in nd)
    if capture:
        cl = [r for r in capture if re.search(r'/(CK|CKN)$', r['pin'])]
        out['capture_clock_latency'] = cl[-1]['arrival'] if cl else None
    json.dump(out, open(outp + '.json', 'w'), indent=1)
    # markdown
    md = ['| # | Pin | Edge | Net | Cell | Delay (ns) | Arrival (ns) |', '|--:|---|:-:|---|---|--:|--:|']
    for i, r in enumerate(launch):
        md.append(f"| {i} | {r['pin']} | {r['edge']} | {r['net'] or ''} | {r['cell'] or ''} | {'' if r['delay'] is None else '%.3f' % r['delay']} | {r['arrival']:.3f} |")
    open(outp + '.md', 'w').write('\n'.join(md) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k not in ('launch_rows', 'capture_rows', 'net_rc')}, indent=1))
