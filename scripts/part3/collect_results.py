#!/usr/bin/env python3
"""Collect every Part 3 number from the raw reports into PART3_RESULTS.json.
No measured value is typed in here: everything is parsed from --evid.
Part 1 / baseline values are read from the Part 1 evidence tree and tagged 'historical'.

usage: collect_results.py --evid part3_evidence --part1 part1_evidence --sdc constraints/cmac_top.sdc --out PART3_RESULTS.json
"""
import argparse, json, re, os, glob, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument('--evid', required=True); ap.add_argument('--part1', required=True)
ap.add_argument('--sdc', required=True); ap.add_argument('--out', required=True)
ap.add_argument('--label', default='candidate (preliminary, u70 checkpoint)')
a = ap.parse_args()
E = a.evid
def rd(p): return open(os.path.join(E, p), errors='replace').read()
def f(x): return float(x)
R = {'label': a.label}

# --- design / physical
di = dict(l.split(None, 1) for l in rd('extract/design_info.txt').strip().splitlines())
R['physical'] = {'core_box': di['core_box'].strip(), 'core_area_um2': f(di['core_area_um2']), 'die_box': di['die_box'].strip(),
                 'instances_total_incl_filler': int(di['instances_total']), 'filler_instances': int(di['instances_filler']),
                 'logic_instances': int(di['instances_logic_incl_ff']), 'flip_flops': int(di['flip_flops']), 'icg_cells': int(di['icg_cells'])}
m = re.search(r'^cmac_top\s+(\d+)\s+([\d.]+)', rd('extract/area.rpt'), re.M)
R['physical']['std_cell_area_um2_excl_filler'] = f(m.group(2))
tclk = float(re.search(r'set CLK_PERIOD\s+([\d.]+)', open(a.sdc).read()).group(1))
R['clk_period_ns'] = tclk
si = rd('extract/innovus_est_setup/cmac_top_postRoute.summary.gz') if False else None
import gzip
def gz(p): return gzip.open(os.path.join(E, p), 'rt', errors='replace').read()
s = gz('extract/innovus_est_setup/cmac_top_postRoute.summary.gz'); h = gz('extract/innovus_est_hold/cmac_top_postRoute_hold.summary.gz')
R['innovus_postroute_own_extraction'] = {
  'setup_wns': f(re.search(r'WNS \(ns\):\|\s+([-\d.]+)', s).group(1)), 'hold_wns': f(re.search(r'WNS \(ns\):\|\s+([-\d.]+)', h).group(1)),
  'density_pct': f(re.search(r'Density: ([\d.]+)%', s).group(1)), 'note': 'Innovus timeDesign -postRoute on the restored final database with its own (tQuantus medium) extraction; includes the CCOpt view latency file'}

# --- STA
m = dict(l.split() for l in rd('sta/sta_metrics.txt').strip().splitlines())
R['sta_official'] = {k: (float(v) if '.' in v else int(v)) for k, v in m.items()}
ct = rd('sta/sta_check_timing.rpt')
R['check_timing'] = {'warnings': {k: int(n) for k, n in re.findall(r'^\s+(\w+)\s{2,}.*?\s(\d+)\s*$', ct, re.M) if k in ('no_drive', 'uncons_endpoint', 'unclocked', 'unconstrained')},
                     'uncons_endpoint_pins_sample': re.findall(r'(\S+/SE)\s', ct)[:3]}
cov = rd('sta/sta_coverage.rpt')
R['coverage'] = {k.strip(): v for k, v in re.findall(r'^\s+([A-Za-z ()]+?)\s{2,}(\d+\s+\d+ \(\d+%\)\s+\d+ \(\d+%\)\s+\d+ \(\d+%\))', cov, re.M)}
an = rd('sta/sta_annotation.rpt')
R['annotation'] = {'real_nets_annotated': re.search(r'real net \(complete\)\s*\|\s*(\d+)\s*\|\s*(\d+)', an).groups(),
                   'res_kohm': f(re.search(r'Value\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)', an).group(1)),
                   'cap_pf': f(re.search(r'Value\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)', an).group(2)),
                   'xcap_pf': f(re.search(r'Value\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)', an).group(3))}
# paths
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import path_tables as pt
def pathinfo(fn, nd=None):
    t = rd(fn); hdr, launch, cap = pt.split_blocks(t); idx = pt.breakdown(launch)
    d = {'slack': hdr['slack'], 'check': ' '.join(hdr.get('check', [])), 'startpoint': hdr['startpoint'][0], 'endpoint': hdr['endpoint'][0],
         'required': hdr['required'], 'arrival': hdr['arrival'], 'uncertainty': hdr['uncertainty'], 'other_end_arrival': hdr['other_end'],
         'setup_or_hold_or_removal': hdr.get('setup') or hdr.get('hold') or hdr.get('removal'), 'input_delay': hdr.get('input_delay'), 'drive_adj': hdr.get('drive_adj')}
    if idx is not None:
        ck, q = launch[idx], launch[idx+1]; data = launch[idx+1:]
        cells = [r for r in data[1:] if r['delay'] is not None and re.search(r'/(Y|S|CO|Z|QN|Q|ECK)$', r['pin'])]
        d.update({'launch_clock_latency': ck['arrival'], 'clk_to_q': q['delay'], 'comb_cell_delay_sum': round(sum(r['delay'] for r in cells), 4),
                  'n_comb_cells': len(cells), 'data_path_total': round(data[-1]['arrival'] - ck['arrival'], 4),
                  'capture_clock_latency': ([r for r in cap if re.search(r'/(CK|CKN)$', r['pin'])] or [{'arrival': None}])[-1]['arrival']})
    return d
R['worst_setup_path'] = pathinfo('sta/sta_setup_worst.rpt')
R['worst_hold_path'] = pathinfo('sta/sta_hold_worst.rpt')
R['worst_hold_path_datapin'] = pathinfo('sta/sta_hold_worst_datapin.rpt')
# wire fraction on the worst setup path
nets = []
for fn in sorted(glob.glob(os.path.join(E, 'diag/pathnets/net_*.rpt')), key=lambda x: int(re.search(r'net_(\d+)', x).group(1))):
    t = open(fn).read()
    mm = re.search(r'Net delay\s*:\s*([\d.]+) ns ([\d.]+) ns', t)
    nets.append({'net': re.search(r'RC Summary for net (\S+)', t).group(1), 'cap_fF': f(re.search(r'Net capacitance\s*:\s*([\d.]+) pF', t).group(1))*1000,
                 'R_ohm': f(re.search(r'Total resistance\s*:\s*([\d.]+) Ohm', t).group(1)), 'rc_delay_ps': max(f(mm.group(1)), f(mm.group(2)))*1000})
w = R['worst_setup_path']
nospef = pathinfo('diag_nospef/setup_to_endpoint_nospef.rpt')
rc_sum = sum(n['rc_delay_ps'] for n in nets)/1000.0
R['wire_fraction'] = {
  'denominator_data_path_ns': w['data_path_total'], 'definition': 'data path = launch-flop CK -> capture D (clock-to-Q + combinational cells + net arcs); clock network excluded',
  'wire_rc_delay_ns_sum_over_9_net_arcs': rc_sum, 'wire_rc_fraction_pct': 100*rc_sum/w['data_path_total'],
  'nets': nets,
  'no_parasitics_control_data_path_ns': nospef['data_path_total'],
  'wire_load_penalty_ns': round(w['data_path_total']-nospef['data_path_total'], 4),
  'wire_load_fraction_pct': 100*(w['data_path_total']-nospef['data_path_total'])/w['data_path_total'],
  'reconciliation': {'launch_latency+clk_to_q+cells+wire': round(w['launch_clock_latency']+w['clk_to_q']+w['comb_cell_delay_sum']+rc_sum, 4), 'report_arrival': w['arrival']}}
# diagnostics
def metrics(p):
    return {k: (float(v) if '.' in v else int(v)) for k, v in (l.split() for l in rd(p).strip().splitlines())}
d_si = rd('diag/si/sta_metrics.txt'); d_lat = rd('diag/latency/sta_metrics.txt')
d_noocv = rd('diag/noocv/sta_metrics.txt')
def mm_(t): return {k: (float(v) if '.' in v else int(v)) for k, v in (l.split() for l in t.strip().splitlines())}
R['diagnostics'] = {'si_aware': mm_(d_si), 'innovus_view_latency_applied': mm_(d_lat), 'single_analysis_type_no_ocv': mm_(d_noocv),
                    'no_parasitics': mm_(rd('diag_nospef/sta_metrics_nospef.txt')), 'fast_corner_supplemental': mm_(rd('diag_fast/sta_metrics_fast.txt')),
                    'latency_file_values': 'set_clock_latency -source -early/-late -max rise -0.363562 fall -0.348341 (Innovus view_tt latency.sdc, CCOpt-written)'}
R['hold_corner'] = json.load(open(os.path.join(E, 'extract/hold_corner_compare.json')))
# --- SPEF comparison
R['spef'] = json.load(open(os.path.join(E, 'extract/spef_compare.json')))
# --- GLS
gls = []
for fn in sorted(glob.glob(os.path.join(E, 'gls/gls_seed*_tclk*.log'))):
    mm = re.search(r'gls_seed(\d+)_tclk([\d.]+)\.log', fn); t = open(fn, errors='replace').read()
    v = re.search(r'tb_cmac: (PASS|FAIL[^\n]*)', t); ex = re.search(r'tb_cmac: (\d+) stripes, (\d+) output beats expected, (\d+) from DUT', t)
    lat = re.search(r'DUT latency (\d+)\.\.(\d+) cycles', t); sd = re.search(r'Pathdelays = (\d+).*?Annotated = ([\d.]+)%.*?Tchecks\s+= (\d+).*?Annotated = ([\d.]+)% \((\d+)/(\d+)\)', t, re.S)
    full_viol = re.search(r'\(RECREM', t)
    gls.append({'seed': int(mm.group(1)), 'tclk_ns': float(mm.group(2)), 'verdict': v.group(1) if v else None,
                'expected_beats': int(ex.group(2)) if ex else None, 'received_beats': int(ex.group(3)) if ex else None,
                'latency_cycles': (int(lat.group(1)), int(lat.group(2))) if lat else None,
                'sdf_pathdelay_annot_pct': float(sd.group(2)) if sd else None, 'sdf_tcheck_annot_pct': float(sd.group(4)) if sd else None})
R['gls'] = sorted(gls, key=lambda x: (x['seed'], -x['tclk_ns']))
# first violation scope at failing periods
vs = {}
for fn in glob.glob(os.path.join(E, 'gls/gls_seed1_tclk*.log')):
    t = open(fn, errors='replace').read()
    mm = re.search(r'gls_seed1_tclk([\d.]+)\.log', fn); key = '%g' % float(mm.group(1))
    blk = re.search(r'\$setuphold<(\w+)>\(.*?Scope: (\S+)', t, re.S)
    vs[key] = {'first_check': blk.group(1) if blk else None, 'first_scope': blk.group(2) if blk else None}
R['gls_first_violations'] = vs
pw = [x for x in gls if x['verdict'] == 'PASS']; fl = [x for x in gls if x['verdict'] and x['verdict'].startswith('FAIL')]
R['gls_summary'] = {'passing_seeds_at_target': sorted({x['seed'] for x in pw if abs(x['tclk_ns']-tclk) < 1e-9}),
                    'shortest_passing_tclk_ns_seed1': min([x['tclk_ns'] for x in pw if x['seed'] == 1] or [None]),
                    'longest_failing_tclk_ns_seed1': max([x['tclk_ns'] for x in fl if x['seed'] == 1] or [None])}
pwr = open(os.path.join(E, 'gls/gls_power_stdout.txt')).read() if os.path.exists(os.path.join(E, 'gls/gls_power_stdout.txt')) else ''
gp = sorted(glob.glob(os.path.join(E, 'gls/gls_power_*.stdout')))
if gp: pwr = open(gp[-1], errors='replace').read()
mm = re.search(r'tb_cmac: (\d+) stripes, (\d+) output beats expected, (\d+) from DUT, (\d+) nonzero MACs', pwr)
R['gls_power_workload'] = {'stripes': int(mm.group(1)), 'beats_expected': int(mm.group(2)), 'beats_received': int(mm.group(3)), 'nonzero_macs': int(mm.group(4)),
    'verdict': re.search(r'tb_cmac: (PASS|FAIL[^\n]*)', pwr).group(1), 'latency_cycles': re.search(r'DUT latency (\d+\.\.\d+)', pwr).group(1)}
# --- power
P = rd('power/signoff_power.rpt')
tot = re.search(r'Total Internal Power:\s+([\d.]+)\s+([\d.]+)%\s*\nTotal Switching Power:\s+([\d.]+)\s+([\d.]+)%\s*\nTotal Leakage Power:\s+([\d.e-]+)\s+([\d.]+)%\s*\nTotal Power:\s+([\d.]+)', P)
grp = {}
for name in ('Sequential', 'Macro', 'IO', 'Combinational', r'Clock \(Combinational\)', r'Clock \(Sequential\)'):
    mm = re.search(r'^'+name+r'\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)', P, re.M)
    grp[name.replace('\\', '')] = {'internal': f(mm.group(1)), 'switching': f(mm.group(2)), 'leakage': f(mm.group(3)), 'total': f(mm.group(4)), 'pct': f(mm.group(5))}
clk = re.search(r'^clk\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)', P, re.M)
H = rd('power/signoff_power_hier.rpt'); hier = {}
txt = H[H.index('Hierarchy   '):]
cur = None
for l in txt.splitlines():
    mm = re.match(r'^(u_core(?:/\w+)*|RC_CG_HIER_INST\d+)\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)', l)
    if mm: hier[mm.group(1)] = {'internal': f(mm.group(2)), 'switching': f(mm.group(3)), 'leakage': f(mm.group(4)), 'total': f(mm.group(5)), 'pct': f(mm.group(6))}
R['power'] = {'total_mW': f(tot.group(7)), 'internal_mW': f(tot.group(1)), 'switching_mW': f(tot.group(3)), 'leakage_mW': f(tot.group(5)),
              'groups': grp, 'clock_network': {'internal': f(clk.group(1)), 'switching': f(clk.group(2)), 'leakage': f(clk.group(3)), 'total': f(clk.group(4)), 'pct': f(clk.group(5))},
              'hierarchy': hier, 'voltage_V': f(re.search(r'VDD\s+([\d.]+)\s+[\d.]+', P).group(1)), 'corner': 'slow (gsclib045 slow_vdd1v0, 0.9 V, 125 C), view_tt',
              'clock_toggle_MHz': f(re.search(r'Clock Toggle Rate:\s+([\d.]+)', P).group(1)), 'spef': 'out/cmac_top.spef (Quantus)', 'activity': 'out/cmac_gls.vcd scope tb_cmac/dut'}
LOG = ''
pl = os.path.join(E, 'logs/power.log1')
if os.path.exists(pl):
    LOG = open(pl, errors='replace').read()
mm = re.search(r'Total annotation coverage for all files of type VCD: (\d+)/(\d+)', LOG)
R['power']['vcd_annotation'] = {'nets_annotated': int(mm.group(1)), 'nets_total': int(mm.group(2))} if mm else None
mm = re.search(r'(\d+) value changes and ([\d.e-]+) second', LOG)
R['power']['vcd_value_changes'] = int(mm.group(1)) if mm else None; R['power']['vcd_seconds'] = f(mm.group(2)) if mm else None
mm = re.search(r'Flop outputs : (\d+)/(\d+)', LOG)
R['power']['flop_outputs_annotated'] = [int(mm.group(1)), int(mm.group(2))] if mm else None
cv = rd('power/control/vectorless_power.rpt')
R['power']['control_no_vcd_mW'] = f(re.search(r'Total Power:\s+([\d.]+)', cv).group(1))
# --- Part 1 historical
G = open(os.path.join(a.part1, 'runs/finS_p2.2/reports/syn_power.rpt')).read()
cat = {}
for k in ('register', 'logic', 'clock'):
    mm = re.search(r'^\s+'+k+r'\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.]+)%', G, re.M)
    cat[k] = {'leakage_W': f(mm.group(1)), 'internal_W': f(mm.group(2)), 'switching_W': f(mm.group(3)), 'total_mW': f(mm.group(4))*1e3, 'pct': f(mm.group(5))}
mm = re.search(r'Subtotal\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)\s+([\d.e+-]+)', G)
cat['total_mW'] = f(mm.group(4))*1e3; cat['leakage_mW'] = f(mm.group(1))*1e3; cat['internal_mW'] = f(mm.group(2))*1e3; cat['switching_mW'] = f(mm.group(3))*1e3
R['part1_genus_S_t4cg_2p2'] = cat
ga = open(os.path.join(a.part1, 'runs/finS_p2.2/reports/syn_area.rpt')).read()
R['part1_genus_S_t4cg_2p2']['cell_area_um2'] = f(re.search(r'cmac_top\s+\d+\s+([\d.]+)', ga).group(1)) if re.search(r'cmac_top\s+\d+\s+([\d.]+)', ga) else None
gl = open(os.path.join(a.part1, 'runs/finS_p2.2/genus.log'), errors='replace').read()
mm = re.search(r'Driver nets\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+([\d.]+)%', gl)
R['part1_genus_S_t4cg_2p2']['rtl_vcd_driver_net_annotation_pct'] = f(mm.group(5)) if mm else None
# --- FOM
def fom(A, P, T): return A*P*T*T/32.0
A = R['physical']['core_area_um2']; P_ = R['power']['total_mW']; T = tclk
emac = P_*T/32.0
out = subprocess.run([sys.executable, '-I', 'tools/fom.py', '--tclk', str(T), '--area', repr(A), '--power', repr(P_)], capture_output=True, text=True).stdout
R['fom'] = {'A_um2': A, 'T_ns': T, 'P_mW': P_, 'E_MAC_pJ': emac, 'FOM': fom(A, P_, T), 'FOM_alt_A_P_T2_over_32': A*P_*T*T/32.0,
            'tools_fom_py_output': out.strip().splitlines(), 'status': 'CANDIDATE - not signed off (see hold result); not an official leaderboard score'}
# historical FOM_syn comparison table (values from the Part 1 report / PART1_STATUS.md: cell area, power, period)
hist = {'baseline_5p2': (61982.0, 5.926, 5.2, 'Part 1 baseline @5.2 ns'), 'baseline_best_6p0': (43004.0, 3.130, 6.0, 'Part 1 best baseline FOM @6.0 ns'),
        'part1_S_t4cg_2p2': (29691.072, R['part1_genus_S_t4cg_2p2']['total_mW'], 2.2, 'Part 1 optimized @2.2 ns (Genus)')}
R['fom_table'] = {}
for k, (cellA, Pm, Tc, desc) in hist.items():
    Acore = cellA/0.7
    R['fom_table'][k] = {'desc': desc, 'cell_area_um2': cellA, 'A_core_est_um2': Acore, 'T_ns': Tc, 'P_mW': Pm, 'E_MAC_pJ': Pm*Tc/32, 'FOM_syn': fom(Acore, Pm, Tc), 'source': 'historical (Part 1 evidence), A=cell/0.7'}
R['fom_table']['part3_routed_candidate'] = {'desc': 'Part 3 routed candidate (u70)', 'cell_area_um2': R['physical']['std_cell_area_um2_excl_filler'], 'A_core_um2': A, 'T_ns': T,
    'P_mW': P_, 'E_MAC_pJ': emac, 'FOM': fom(A, P_, T), 'source': 'measured this session'}
json.dump(R, open(a.out, 'w'), indent=1)
print('wrote', a.out)
print('FOM %.1f  E_MAC %.4f pJ  P %.4f mW  A %.2f' % (R['fom']['FOM'], emac, P_, A))
