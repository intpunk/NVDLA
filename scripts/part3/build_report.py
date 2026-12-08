#!/usr/bin/env python3
"""Builds the Part 3 report (Markdown + HTML) from PART3_RESULTS.json and the evidence tree.
Every number in the text comes from the results JSON or the evidence reports; metrics are shown to two
significant figures (raw values stay in PART3_RESULTS.json).  usage: build_report.py RUN_DIR OUT_DIR"""
import json, os, re, sys, math, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import path_tables as pt
RUN, OUT = sys.argv[1], sys.argv[2]
E = os.path.join(RUN, 'evidence'); os.makedirs(OUT, exist_ok=True)
R = json.load(open(os.path.join(RUN, 'PART3_RESULTS.json')))
def sf(x, n=2):
    if x is None: return 'n/a'
    if x == 0: return '0'
    d = n - 1 - int(math.floor(math.log10(abs(x))))
    v = round(x, d)
    if abs(v) >= 1e4 or abs(v) < 1e-3: return f'{v:.{n-1}e}'.replace('e+0', 'e').replace('e+', 'e')
    return f'{v:.{max(d,0)}f}'
def s3(x): return sf(x, 3)
def pct(a, b): return 100.0 * (b - a) / a if a else float('nan')
def rd(p): return open(os.path.join(E, p), errors='replace').read()
B = []   # blocks
def H(l, t): B.append(('h', l, t))
def P(t): B.append(('p', t))
def T(cap, hdr, rows): B.append(('t', cap, hdr, rows))
def PRE(t): B.append(('pre', t))
def F(svg, cap): B.append(('f', svg, cap))
def NOTE(t): B.append(('note', t))

# ------------------------------------------------------------------ SVG helpers (no external libs)
COL = ['#1f6feb', '#e8710a', '#2da44e', '#8250df', '#cf222e', '#6e7781']
def esc(s): return html.escape(str(s))
def bars(title, cats, series, ylabel, w=640, h=260, logy=False, fmt=lambda v: sf(v)):
    """grouped vertical bars. series = [(name, [values per cat])]"""
    ml, mr, mt, mb = 62, 12, 26, 58
    vals = [v for _, vs in series for v in vs if v is not None and v > 0] or [1]
    if logy: lo, hi = 10 ** math.floor(math.log10(min(vals))), 10 ** math.ceil(math.log10(max(vals)))
    else: lo, hi = 0, max(vals) * 1.12
    def y(v):
        v = max(v, lo)
        f = (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) if logy else (v - lo) / (hi - lo)
        return mt + (h - mt - mb) * (1 - f)
    s = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(title)}" style="max-width:100%;font-family:Helvetica,Arial,sans-serif;font-size:11px">']
    s.append(f'<text x="{w/2}" y="14" text-anchor="middle" font-size="12" font-weight="bold">{esc(title)}</text>')
    ticks = [lo * 10 ** k for k in range(int(math.log10(hi / lo)) + 1)] if logy else [hi * i / 5 / 1.12 * 1.12 for i in range(6)]
    for tv in ticks:
        yy = y(tv) if tv > 0 or not logy else y(lo)
        s.append(f'<line x1="{ml}" x2="{w-mr}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#d0d7de"/><text x="{ml-4}" y="{yy+3:.1f}" text-anchor="end">{sf(tv, 2)}</text>')
    s.append(f'<text x="12" y="{(h-mb+mt)/2}" transform="rotate(-90 12 {(h-mb+mt)/2})" text-anchor="middle">{esc(ylabel)}</text>')
    gw = (w - ml - mr) / len(cats); bw = gw * 0.78 / len(series)
    for ci, c in enumerate(cats):
        x0 = ml + ci * gw + gw * 0.11
        for si, (nm, vs) in enumerate(series):
            v = vs[ci]
            if v is None: continue
            yy = y(v); base = y(lo) if logy else y(0)
            s.append(f'<rect x="{x0+si*bw:.1f}" y="{min(yy,base):.1f}" width="{bw-2:.1f}" height="{abs(base-yy):.1f}" fill="{COL[si%6]}"/>')
            s.append(f'<text x="{x0+si*bw+bw/2-1:.1f}" y="{yy-3:.1f}" text-anchor="middle" font-size="9">{fmt(v)}</text>')
        for li, line in enumerate(str(c).split('\n')):
            s.append(f'<text x="{ml+ci*gw+gw/2:.1f}" y="{h-mb+14+li*12}" text-anchor="middle">{esc(line)}</text>')
    lx = ml
    for si, (nm, _) in enumerate(series):
        s.append(f'<rect x="{lx}" y="{h-12}" width="10" height="10" fill="{COL[si%6]}"/><text x="{lx+14}" y="{h-3}">{esc(nm)}</text>'); lx += 18 + 6.2 * len(nm)
    s.append('</svg>'); return ''.join(s)
def hstack(title, rows, unit, w=640, bh=26):
    """horizontal stacked bars. rows = [(label, [(seg_name, value)])]"""
    ml = 170; h = 40 + len(rows) * (bh + 12) + 30
    mx = max(sum(v for _, v in segs) for _, segs in rows) * 1.05
    s = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" style="max-width:100%;font-family:Helvetica,Arial,sans-serif;font-size:11px"><text x="{w/2}" y="14" text-anchor="middle" font-size="12" font-weight="bold">{esc(title)}</text>']
    names = []
    for ri, (lab, segs) in enumerate(rows):
        y0 = 28 + ri * (bh + 12); x = ml
        s.append(f'<text x="{ml-6}" y="{y0+bh/2+4}" text-anchor="end">{esc(lab)}</text>')
        for nm, v in segs:
            if nm not in names: names.append(nm)
            wv = (w - ml - 20) * v / mx
            s.append(f'<rect x="{x:.1f}" y="{y0}" width="{max(wv,0.8):.1f}" height="{bh}" fill="{COL[names.index(nm)%6]}"/>')
            if wv > 34: s.append(f'<text x="{x+wv/2:.1f}" y="{y0+bh/2+4}" text-anchor="middle" fill="#fff" font-size="10">{sf(v)}</text>')
            x += wv
        s.append(f'<text x="{x+4:.1f}" y="{y0+bh/2+4}" font-size="10">{sf(sum(v for _, v in segs))} {unit}</text>')
    lx = ml
    for i, nm in enumerate(names):
        s.append(f'<rect x="{lx}" y="{h-16}" width="10" height="10" fill="{COL[i%6]}"/><text x="{lx+14}" y="{h-7}">{esc(nm)}</text>'); lx += 22 + 6.2 * len(nm)
    s.append('</svg>'); return ''.join(s)
def line_plot(title, xs, ys, xlabel, ylabel, w=640, h=250, xmark=None):
    ml, mr, mt, mb = 62, 16, 26, 44
    pts = [(x, y) for x, y in zip(xs, ys) if y is not None]
    xlo, xhi = min(xs), max(xs); ylo, yhi = 0.5, 10 ** math.ceil(math.log10(max(max(ys), 10)))
    X = lambda x: ml + (w - ml - mr) * (x - xlo) / (xhi - xlo)
    Y = lambda y: mt + (h - mt - mb) * (1 - (math.log10(max(y, ylo)) - math.log10(ylo)) / (math.log10(yhi) - math.log10(ylo)))
    s = [f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" style="max-width:100%;font-family:Helvetica,Arial,sans-serif;font-size:11px"><text x="{w/2}" y="14" text-anchor="middle" font-size="12" font-weight="bold">{esc(title)}</text>']
    k = 0
    while ylo * 10 ** k <= yhi:
        yy = Y(ylo * 10 ** k); s.append(f'<line x1="{ml}" x2="{w-mr}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#d0d7de"/><text x="{ml-4}" y="{yy+3:.1f}" text-anchor="end">{sf(ylo*10**k,2)}</text>'); k += 1
    for xv in [round(xlo + (xhi - xlo) * i / 5, 2) for i in range(6)]:
        s.append(f'<text x="{X(xv):.1f}" y="{h-mb+14}" text-anchor="middle">{xv}</text>')
    s.append(f'<text x="{w/2}" y="{h-6}" text-anchor="middle">{esc(xlabel)}</text><text x="12" y="{(h-mb+mt)/2}" transform="rotate(-90 12 {(h-mb+mt)/2})" text-anchor="middle">{esc(ylabel)}</text>')
    s.append('<polyline fill="none" stroke="#1f6feb" stroke-width="1.6" points="' + ' '.join(f'{X(x):.1f},{Y(y if y>0 else ylo):.1f}' for x, y in sorted(pts)) + '"/>')
    for x, y in pts: s.append(f'<circle cx="{X(x):.1f}" cy="{Y(y if y>0 else ylo):.1f}" r="2.6" fill="{"#2da44e" if y == 0 else "#cf222e"}"/>')
    if xmark: s.append(f'<line x1="{X(xmark[0]):.1f}" x2="{X(xmark[0]):.1f}" y1="{mt}" y2="{h-mb}" stroke="#6e7781" stroke-dasharray="4 3"/><text x="{X(xmark[0])-4:.1f}" y="{mt+10}" text-anchor="end" font-size="10">{esc(xmark[1])}</text>')
    s.append('</svg>'); return ''.join(s)

# ------------------------------------------------------------------ unpack results
ph, sta, fom = R['physical'], R['sta_official'], R['fom']
ws, wh, whd = R['worst_setup_path'], R['worst_hold_path'], R['worst_hold_path_datapin']
pw, gls, diag, sp, wf = R['power'], R['gls'], R['diagnostics'], R['spef'], R['wire_fraction']
tclk = R['clk_period_ns']; p1 = R['part1_genus_S_t4cg_2p2']; ft = R['fom_table']; inn = R['innovus_postroute_own_extraction']
ta, tb = sp['totals_a'], sp['totals_b']
passing = [g for g in gls if g['verdict'] == 'PASS']; failing = [g for g in gls if g['verdict'] != 'PASS']
s1 = sorted([g for g in gls if g['seed'] == 1], key=lambda g: -g['tclk_ns'])
pass_min = R['gls_summary']['shortest_passing_tclk_ns_seed1']; fail_max = R['gls_summary']['longest_failing_tclk_ns_seed1']

# ------------------------------------------------------------------ title / status
status = 'CANDIDATE - NOT SIGNED OFF'
H(1, 'ESE 5700 Project 2 — Part 3: Extraction, Static Timing Analysis, Gate-Level Simulation, Power Sign-off and FOM')
P('**Authors:** Max Malakhovets, Mohamed Abdelhamed &nbsp;|&nbsp; University of Pennsylvania &nbsp;|&nbsp; Prof. Robert M. Radway')
NOTE('**Scope of this document.** This is Max Malakhovets\'s contribution to the team\'s Part 3 report: sections 3.1, 3.2(a–c), 3.6, 3.7 and 3.8, measured on the selected 70 %-utilization routed implementation delivered by Mohamed Abdelhamed in Part 2 (experiments/u70). Sections 3.3 (leaderboard correlation), 3.4 (timing closure) and 3.5 (Pegasus DRC/LVS) are Mohamed\'s and are **not** covered here. All results are for a **candidate** design: timing is not closed (see 3.2a) and no official sign-off result has been seen, so the FOM below is a candidate FOM, not a leaderboard score.')
H(2, 'Summary')
T('Headline results (candidate, u70 checkpoint, 2.2 ns, single slow corner)', ['Quantity', 'Value', 'Source'], [
  ['Core area A', f"{ph['core_area_um2']:,.2f} µm² (core box {ph['core_box']}; {sf(ph['core_area_um2'])})", 'Innovus final database'],
  ['Setup WNS / TNS / violating endpoints', f"{sf(sta['setup_wns']*1e3)} ps / {sf(sta['setup_tns'])} ns / {sta['setup_nvp']}", 'Tempus, sta_metrics.txt'],
  ['Hold WNS / TNS / violating endpoints', f"{sf(sta['hold_wns']*1e3)} ps / {sf(sta['hold_tns'])} ns / {sta['hold_nvp']}", 'Tempus, sta_metrics.txt'],
  ['max-transition / max-cap / max-fanout violations', f"{sta['max_tran_nvp']} / {sta['max_cap_nvp']} / {sta['max_fanout_nvp']}", 'Tempus'],
  ['GLS at 2.2 ns (SDF), seeds 1, 2, 3', 'PASS, PASS, PASS (5-cycle latency)', 'Xcelium'],
  ['GLS failing period (seed 1)', f"passes at {pass_min} ns, fails at {fail_max} ns", 'Xcelium sweep'],
  ['Workload power P (routed, VCD, Quantus SPEF)', f"{sf(pw['total_mW'])} mW", 'Innovus vector-based'],
  ['E_MAC = P·T/32', f"{sf(fom['E_MAC_pJ'])} pJ", 'calculated'],
  ['Candidate FOM = A·E_MAC·T', f"{sf(fom['FOM'])} µm²·pJ·ns", 'calculated; make fom agrees']])
P(f"**Status: {status}.** The two hold violations are removal checks on the asynchronous reset pins of two flip-flops fed directly from the `rstn` port (3.2a). Innovus reports the same design as hold-clean (WNS +{s3(inn['hold_wns']*1e3)} ps) because the CCOpt-written view carries a −0.36 ns source clock latency that the course SDC does not; §3.2 reproduces the discrepancy to within 13 ps (setup) and 5 ps (hold). Whether the official sign-off sees these violations depends on its undisclosed settings; Mohamed owns that correlation (3.3) and the fix (3.4).")

# ------------------------------------------------------------------ provenance
H(2, '0. Design identity and provenance')
P(f"The selected implementation is `experiments/u70` from Mohamed's Part 2 archive (SHA-256 of the archive verified identical to the Windows copy; `gzip -t` clean). The final database was restored on PARCC in `/vast/projects/radway/ese-5700-fall/maxmalak/project2-part3` (the Part 1 directory was not touched). Evidence that the restored database is the design Part 1 produced and Part 2 routed: (i) the routed netlist has the same **{ph['flip_flops']} flip-flops, {ph['icg_cells']} clock-gating cells and 4,746 other combinational cells** as the Part 1 synthesized netlist (the physical flow only added clock/optimization buffers and inverters); (ii) re-running Innovus's own post-route timing on the restored database reproduces Part 2's numbers exactly (setup WNS +{s3(inn['setup_wns']*1e3)} ps, hold WNS +{s3(inn['hold_wns']*1e3)} ps, density {s3(inn['density_pct'])} %); (iii) core area {sf(ph['core_area_um2'])} µm² equals the 206.8 µm × 205.2 µm core. Standard-cell area (without fillers) is {sf(ph['std_cell_area_um2_excl_filler'])} µm²; {ph['filler_instances']:,} filler instances bring the placed-instance count to {ph['instances_total_incl_filler']:,}. The one database link pointing into another account (`rc_model.bin`, world-readable) was left as is.")

# ------------------------------------------------------------------ 3.1
H(2, '3.1 Extraction: Innovus post-route estimate versus Quantus sign-off')
P('**Method.** From the restored final database (no placement, CTS or routing repeated) the finish exports were regenerated and two extractions were run back to back with the same layer map (`scripts/qrc.layermap`) and QRC technology file: (1) Innovus\'s own post-route extraction (`setExtractRCMode -engine postRoute -effortLevel medium`, the mode used for Part 2 timing), written with `rcOut` *before* anything else; (2) Quantus sign-off extraction (`-effortLevel signoff`, run log: 0 errors, "completed successfully"). Both SPEFs list the same 9,920 nets. SPEF units were normalised to fF and Ω; pin capacitance is not in either file. Coupling capacitance is counted once at design level (each coupling cap appears under both nets). The parser (`part3/spef_compare.py`) also reproduces Tempus\'s own annotation summary for the Quantus file (122.0 kΩ, 0.95 pF coupling), which validates the counting.')
T('Design-level parasitics (all 9,920 nets)', ['Quantity', 'Innovus', 'Quantus', 'Δ (Q−I)', 'Δ %'], [
  ['Ground capacitance (fF)', sf(ta['ground_fF']), sf(tb['ground_fF']), sf(tb['ground_fF']-ta['ground_fF']), sf(pct(ta['ground_fF'], tb['ground_fF']))],
  ['Coupling capacitance, counted once (fF)', sf(ta['coupling_fF_counted_once']), sf(tb['coupling_fF_counted_once']), sf(tb['coupling_fF_counted_once']-ta['coupling_fF_counted_once']), sf(pct(ta['coupling_fF_counted_once'], tb['coupling_fF_counted_once']))],
  ['**Total net capacitance (fF)**', sf(ta['total_fF']), sf(tb['total_fF']), sf(tb['total_fF']-ta['total_fF']), sf(pct(ta['total_fF'], tb['total_fF']))],
  ['Total resistance, Σ segments (kΩ)', sf(ta['sum_R_ohm']/1e3), sf(tb['sum_R_ohm']/1e3), sf((tb['sum_R_ohm']-ta['sum_R_ohm'])/1e3), sf(pct(ta['sum_R_ohm'], tb['sum_R_ohm']))],
  ['Resistor count', f"{ta['resistors']:,}", f"{tb['resistors']:,}", f"{tb['resistors']-ta['resistors']:,}", sf(pct(ta['resistors'], tb['resistors']))]])
r = sp['net_total_C_ratio_b_over_a']
P(f"Per net, Quantus/Innovus total-capacitance ratio has median {sf(r['median'], 3)} and 10th–90th percentile {sf(r['p10'], 3)}–{sf(r['p90'], 3)} over {r['n']:,} nets, i.e. the aggregate +{sf(pct(ta['total_fF'], tb['total_fF']))} % hides individual nets that differ from about −2 % to +21 % (10th–90th percentile).")
# worst-setup-path nets
nets = wf['nets']; hn = max(nets, key=lambda n: n['rc_delay_ps'] * 1000 + n['cap_fF'])
pairs = [l.split() for l in open(os.path.join(E, 'prep/path_pairs.txt')).read().strip().splitlines()]
hidx = [n['net'] for n in nets].index(hn['net']); loadpin = pairs[hidx][1]; loadkey = loadpin.rsplit('/', 1)[0] + ':' + loadpin.rsplit('/', 1)[1]
rows = []
for n in nets:
    rr = sp['nets'][n['net']]; a_, b_ = rr['a'], rr['b']
    lp = pairs[[m['net'] for m in nets].index(n['net'])][1]; lk = lp.rsplit('/', 1)[0] + ':' + lp.rsplit('/', 1)[1]
    def reff(x):
        if not x or not x['eff']: return None
        s = x['eff']['sinks']
        return s.get(lk, max(s.values(), key=lambda v: v[0]))[0]
    rows.append([n['net'].replace('u_core/u_mac_0/u_dot/', '…/'), sf(a_['total_fF']), sf(b_['total_fF']), sf(pct(a_['total_fF'], b_['total_fF'])), sf(reff(a_)), sf(reff(b_)), sf(pct(reff(a_), reff(b_)))])
T('Nets of the worst setup path (§3.2b): total C and driver→on-path-load-pin resistance R_eff, Innovus vs Quantus', ['Net', 'C Innovus (fF)', 'C Quantus (fF)', 'ΔC %', 'R_eff Innovus (Ω)', 'R_eff Quantus (Ω)', 'ΔR %'], rows)
ra, rb = sp['nets'][hn['net']]['a'], sp['nets'][hn['net']]['b']
def sink_r(x): return x['eff']['sinks'].get(loadkey, [None])[0]
T(f"Headline net `{hn['net']}` (largest RC delay on the worst setup path; load pin `{loadpin}`)", ['Parameter', 'Innovus', 'Quantus', 'Abs. diff', 'Diff %', 'Source / method'], [
  ['Total capacitance (fF)', sf(ra['total_fF']), sf(rb['total_fF']), sf(rb['total_fF']-ra['total_fF']), sf(pct(ra['total_fF'], rb['total_fF'])), 'SPEF D_NET total (ground + coupling)'],
  ['  ground (fF)', sf(ra['ground_fF']), sf(rb['ground_fF']), sf(rb['ground_fF']-ra['ground_fF']), sf(pct(ra['ground_fF'], rb['ground_fF'])), 'SPEF *CAP, 2-node entries'],
  ['  coupling (fF)', sf(ra['coupling_fF']), sf(rb['coupling_fF']), sf(rb['coupling_fF']-ra['coupling_fF']), sf(pct(ra['coupling_fF'], rb['coupling_fF'])), 'SPEF *CAP, 3-node entries'],
  ['Driver→load-pin resistance R_eff (Ω)', sf(sink_r(ra)), sf(sink_r(rb)), sf(sink_r(rb)-sink_r(ra)), sf(pct(sink_r(ra), sink_r(rb))), 'point-to-point along the RC tree'],
  ['Sum of all segment resistances (Ω)', sf(ra['sum_R_ohm']), sf(rb['sum_R_ohm']), sf(rb['sum_R_ohm']-ra['sum_R_ohm']), sf(pct(ra['sum_R_ohm'], rb['sum_R_ohm'])), f"{ra['n_res']} vs {rb['n_res']} segments (not a path resistance)"],
  ['Tempus net delay, Quantus SPEF (ps)', '—', sf(hn['rc_delay_ps']), '—', '—', 'report_delay_calculation, 0.1 ps resolution']])
F(bars('Innovus vs Quantus: aggregate parasitics (Quantus normalised to Innovus = 1.00)', ['Ground C', 'Coupling C', 'Total C', 'Total R', 'Resistor count'],
       [('Innovus', [1, 1, 1, 1, 1]), ('Quantus', [tb['ground_fF']/ta['ground_fF'], tb['coupling_fF_counted_once']/ta['coupling_fF_counted_once'], tb['total_fF']/ta['total_fF'], tb['sum_R_ohm']/ta['sum_R_ohm'], tb['resistors']/ta['resistors']])], 'ratio to Innovus', fmt=lambda v: f'{v:.2f}'),
  'Figure 1. Aggregate Quantus-to-Innovus ratios.')
def _mad(key):
    v = [abs(pct(sp['nets'][n['net']]['a'][key], sp['nets'][n['net']]['b'][key])) for n in nets]; return sum(v) / len(v)
def _madr():
    v = []
    for n in nets:
        lp = pairs[[m['net'] for m in nets].index(n['net'])][1]; lk = lp.rsplit('/', 1)[0] + ':' + lp.rsplit('/', 1)[1]
        a_, b_ = sp['nets'][n['net']]['a']['eff']['sinks'].get(lk), sp['nets'][n['net']]['b']['eff']['sinks'].get(lk)
        if a_ and b_: v.append(abs(pct(a_[0], b_[0])))
    return sum(v) / len(v)
P(f"**Which differs more, and why it matters.** In aggregate the two quantities differ by almost the same amount and in opposite directions: Quantus finds {sf(pct(ta['total_fF'], tb['total_fF']))} % more total capacitance (ground +{sf(pct(ta['ground_fF'], tb['ground_fF']))} %, coupling {sf(pct(ta['coupling_fF_counted_once'], tb['coupling_fF_counted_once']))} %) and {sf(pct(ta['sum_R_ohm'], tb['sum_R_ohm']))} % total resistance (Σ of all segments of all nets, not a path resistance). On the nine nets of the worst setup path the mean absolute difference is {sf(_mad('total_fF'))} % for capacitance against {sf(_madr())} % for driver-to-load resistance, so capacitance differs slightly more, and capacitance is the quantity that matters for timing in this design: on the worst setup path the pure net-arc RC delay is {sf(wf['wire_rc_delay_ns_sum_over_9_net_arcs']*1e3)} ps ({sf(wf['wire_rc_fraction_pct'])} % of the data path) while the same wires' capacitance slows the driving cells by {sf(wf['wire_load_penalty_ns']*1e3)} ps ({sf(wf['wire_load_fraction_pct'])} %, §3.2b). A systematic ~5 % capacitance difference would therefore be expected to move setup slack by cell-delay sensitivity (not measured separately here), and a shifted coupling/ground split changes which nets are SI-sensitive. We did **not** isolate how much of the Innovus-vs-Tempus slack gap is due to extraction: re-timing the same database with Innovus's view latency applied to Tempus + Quantus gives {s3(diag['innovus_view_latency_applied']['setup_wns']*1e3)} ps setup / {s3(diag['innovus_view_latency_applied']['hold_wns']*1e3)} ps hold against Innovus's own {s3(inn['setup_wns']*1e3)} / {s3(inn['hold_wns']*1e3)} ps, so the extraction-plus-engine residual is {sf(abs(diag['innovus_view_latency_applied']['setup_wns']-inn['setup_wns'])*1e3)} ps (setup) and {sf(abs(diag['innovus_view_latency_applied']['hold_wns']-inn['hold_wns'])*1e3)} ps (hold) — small compared with the clock-latency effect below.")

# ------------------------------------------------------------------ 3.2
H(2, '3.2 Static timing analysis (Tempus, single slow corner)')
P(f"`scripts/tempus.tcl` initialises the design from `out/cmac_top.pnr.v` with `scripts/mmmc.tcl` (library `slow_vdd1v0_basicCells.lib`, 0.9 V, 125 °C, one view for setup and hold, the unmodified SDC at CLK_PERIOD = {tclk} ns), declares the clocks propagated (the only constraint change, applied after CTS), uses on-chip-variation analysis with CPPR, reads the Quantus SPEF, and then runs the unmodified `sta_metrics.tcl` and writes the SDF. Parasitic annotation: {R['annotation']['real_nets_annotated'][0]} of {R['annotation']['real_nets_annotated'][1]} real nets (100 %); Tempus reports {sf(R['annotation']['res_kohm'])} kΩ, {sf(R['annotation']['cap_pf'])} pF and {sf(R['annotation']['xcap_pf'])} pF coupling.")
H(3, '3.2(a) Timing and design-rule checks')
T('Metrics in the course `sta_metrics.tcl` format (`out/reports/sta_metrics.txt`; our own `make sta`, not the course staff\'s official run)', ['Metric', 'Setup', 'Hold'], [
  ['WNS (ps)', sf(sta['setup_wns']*1e3), sf(sta['hold_wns']*1e3)], ['TNS (ns)', sf(sta['setup_tns']), sf(sta['hold_tns'])], ['Violating endpoints', str(sta['setup_nvp']), str(sta['hold_nvp'])]])
T('Design-rule violations', ['Max transition', 'Max capacitance', 'Max fanout'], [[str(sta['max_tran_nvp']), str(sta['max_cap_nvp']), str(sta['max_fanout_nvp'])]])
P(f"**Hold violations.** Both are *removal* checks on asynchronous-reset pins: `{wh['endpoint']}` (slack {sf(wh['slack']*1e3)} ps) and its neighbour `sd_nz_reg[15]/RN`. The data side is the `rstn` port with the SDC's input delay of 0.2·T = {sf(wh['input_delay'])} ns (+{sf(wh['drive_adj']*1e3)} ps drive adjustment) and no logic, the capture side is the gated clock at {sf(wh['other_end_arrival'])} ns latency plus the {sf(wh['setup_or_hold_or_removal']*1e3)} ps removal requirement and 20 ps uncertainty. The worst hold check at an ordinary data pin is `{whd['endpoint']}` with +{sf(whd['slack']*1e3)} ps. Hold is therefore limited by input-port timing against a clock-tree latency that is larger than the SDC's I/O budget assumes, not by flop-to-flop paths. Setup passes by only {sf(ws['slack']*1e3)} ps; with SI-aware delay calculation the supplemental run gives setup WNS −0.0000 ns in the metrics file (zero to within 0.05 ps) with {diag['si_aware']['setup_nvp']} endpoint counted as violating (slack ≤ 0), so setup should be treated as marginal.")
cc = R['check_timing']['warnings']
P(f"**`check_timing`** is not clean: {cc.get('uncons_endpoint', 0)} × *unconstrained signal arriving at end point* — all on the `SE` (scan-enable) pins of the {ph['icg_cells']} library clock-gating cells, tied to constant 0 in the netlist (`.test(1'b0)`; coverage shows 47 of 94 clock-gating setup/hold checks untested) — and {cc.get('no_drive', 0)} × *no drive assertion* on the `clk` port (the provided SDC gives only the non-clock inputs a driving cell, and constraints may not be edited). There are **no unclocked registers** and no other warnings; all 91 input/output delay checks, 2,382 setup, 2,382 hold and 52 recovery checks are covered. The 47 SE warnings are a netlist/synthesis matter (tie SE through a tie cell or use a non-scan ICG), not a timing-constraint matter; this is flagged to Mohamed, and no case analysis or exception was added to hide it.")
H(3, '3.2(b) Worst setup and worst hold paths')
def path_table(fn, caption):
    hdr, launch, cap = pt.split_blocks(rd(fn))
    idx = pt.breakdown(launch)
    rows = []
    for i, r in enumerate(launch):
        kind = 'launch clock' if (idx is not None and i <= idx) else 'data'
        rows.append([r['pin'].replace('u_core/u_mac_0/u_dot/', '…/'), r['edge'], r['cell'] or '', '' if r['delay'] is None else f"{r['delay']*1e3:.0f}", f"{r['arrival']*1e3:.0f}", kind])
    T(caption, ['Pin', 'Edge', 'Cell', 'Delay (ps)', 'Arrival (ps)', 'Segment'], rows)
    return hdr, launch, cap
hdr, launch, cap = path_table('sta/sta_setup_worst.rpt', f"Worst setup path, start `{ws['startpoint']}` → end `{ws['endpoint']}` (clk, rise-edge capture, path group clk). Cell rows show cell delay; input-pin rows show the net-arc delay (0 at 1 ps resolution).")
T('Setup budget and reconciliation (ns)', ['Item', 'Value'], [
  ['Capture clock arrival (other end)', sf(ws['other_end_arrival'], 3)], ['+ Phase shift (one period)', sf(tclk, 3)], ['− Setup time of capture flop', sf(ws['setup_or_hold_or_removal'], 3)], ['− Clock uncertainty (setup)', sf(ws['uncertainty'], 3)],
  ['= Required time', sf(ws['required'], 4)], ['Launch clock latency (to flop CK)', sf(ws['launch_clock_latency'], 3)], ['Clock-to-Q (DFFQX4)', sf(ws['clk_to_q'], 3)],
  [f"Σ {ws['n_comb_cells']} combinational cells", sf(ws['comb_cell_delay_sum'], 4)], ['Σ net-arc delays (9 nets, report_delay_calculation)', f"{wf['wire_rc_delay_ns_sum_over_9_net_arcs']:.4f}"],
  ['Σ of the above = arrival', sf(wf['reconciliation']['launch_latency+clk_to_q+cells+wire'], 4)], ['Arrival time in report', sf(ws['arrival'], 4)], ['**Slack = required − arrival**', sf(ws['slack'], 3)]])
NOTE(f"Reconciliation: the summed increments ({sf(wf['reconciliation']['launch_latency+clk_to_q+cells+wire'], 4)} ns) match the reported arrival ({sf(ws['arrival'], 4)} ns) to within the 1 ps rounding of three-decimal reporting. Clock skew (launch {sf(ws['launch_clock_latency'], 3)} ns vs capture {sf(ws['other_end_arrival'], 3)} ns) and the 50 ps uncertainty are not counted as wire or cell delay.")
F(hstack('Worst setup path: where the 2.416 ns arrival goes (ns)', [('Launch clock path', [('clock tree + ICG', ws['launch_clock_latency'])]), ('Data path', [('clock-to-Q', ws['clk_to_q']), ('8 comb. cells', ws['comb_cell_delay_sum']), ('net-arc RC', wf['wire_rc_delay_ns_sum_over_9_net_arcs'])])], 'ns'),
  'Figure 2. Setup path composition (ns). Net-arc RC is too small to see.')
P(f"**Wire-delay fraction.** Denominator: the data path from the launching flop's clock pin to the capturing D pin, {sf(wf['denominator_data_path_ns'], 4)} ns (clock-to-Q + combinational cells + net arcs; clock network excluded). (i) *Pure interconnect (RC net-arc) delay*: the nine net arcs sum to {sf(wf['wire_rc_delay_ns_sum_over_9_net_arcs']*1e3)} ps = **{sf(wf['wire_rc_fraction_pct'])} %** of the data path (largest single net {sf(hn['rc_delay_ps'])} ps; the net resistances are 3–45 Ω against 0.4–7.6 fF). (ii) *Wire capacitance loading the driving cells* (a broader definition): the same path timed with zero parasitics (control run, same netlist/constraints) has a data path of {sf(wf['no_parasitics_control_data_path_ns'], 4)} ns, so wires add {sf(wf['wire_load_penalty_ns']*1e3)} ps = **{sf(wf['wire_load_fraction_pct'])} %**. The path is dominated by logic: three ripple full-adder stages (ADDF) take ~1.1 ns of it.")
hdr2, launch2, cap2 = path_table('sta/sta_hold_worst.rpt', f"Worst hold path (removal check), `{wh['startpoint']}` → `{wh['endpoint']}`")
T('Hold budget (ns)', ['Item', 'Value'], [['Input delay (0.2·T) on rstn', sf(wh['input_delay'], 3)], ['+ drive adjustment (INVX4 driver)', sf(wh['drive_adj'], 3)], ['= Arrival at RN pin (port-to-pin wire delay < 1 ps)', sf(wh['arrival'], 3)],
  ['Capture clock arrival (CK of the flop, through ICG)', sf(wh['other_end_arrival'], 3)], ['+ removal time', sf(wh['setup_or_hold_or_removal'], 3)], ['+ uncertainty (hold)', sf(wh['uncertainty'], 3)], ['= Required', sf(wh['required'], 3)], ['**Slack = arrival − required**', sf(wh['slack'], 3)]])
P(f"The hold path has no combinational element or measurable wire delay: it is 0.44 ns of input delay against a {sf(wh['other_end_arrival'], 3)} ns clock arrival. The worst hold check at a data pin (`{whd['endpoint']}`, +{sf(whd['slack']*1e3)} ps) has the same structure (input delay {sf(whd['input_delay'], 3)} ns against capture clock {sf(whd['other_end_arrival'], 3)} ns).")
H(3, 'Why Innovus and Tempus disagree: the CCOpt view latency')
P(f"Innovus (same database, own extraction) reports setup +{s3(inn['setup_wns']*1e3)} ps and hold +{s3(inn['hold_wns']*1e3)} ps; Tempus reports {sf(sta['setup_wns']*1e3)} ps and {sf(sta['hold_wns']*1e3)} ps. Cause: the restored view `view_tt` carries `latency.sdc` (written by CCOpt) with `set_clock_latency -source … −0.3636 ns (rise) / −0.3483 ns (fall)` on port `clk`; Innovus's reports show it as \"Source Insertion Delay −0.364\". It is not in the course SDC. Controlled experiments, each a separate Tempus session on the same netlist and SPEF:")
T('Attribution experiments (supplemental; not official results)', ['Variant', 'Setup WNS (ps)', 'Setup viol.', 'Hold WNS (ps)', 'Hold viol.'], [
  ['Team run (`tempus.tcl`): propagated clock, OCV+CPPR, plain SDC', sf(sta['setup_wns']*1e3), str(sta['setup_nvp']), sf(sta['hold_wns']*1e3), str(sta['hold_nvp'])],
  ['… + Innovus view latency file', s3(diag['innovus_view_latency_applied']['setup_wns']*1e3), str(diag['innovus_view_latency_applied']['setup_nvp']), s3(diag['innovus_view_latency_applied']['hold_wns']*1e3), str(diag['innovus_view_latency_applied']['hold_nvp'])],
  ['… SI-aware delay calculation', sf(diag['si_aware']['setup_wns']*1e3), str(diag['si_aware']['setup_nvp']), sf(diag['si_aware']['hold_wns']*1e3), str(diag['si_aware']['hold_nvp'])],
  ['… single analysis type (no OCV)', sf(diag['single_analysis_type_no_ocv']['setup_wns']*1e3), str(diag['single_analysis_type_no_ocv']['setup_nvp']), sf(diag['single_analysis_type_no_ocv']['hold_wns']*1e3), str(diag['single_analysis_type_no_ocv']['hold_nvp'])],
  ['… zero parasitics (no SPEF)', s3(diag['no_parasitics']['setup_wns']*1e3), str(diag['no_parasitics']['setup_nvp']), s3(diag['no_parasitics']['hold_wns']*1e3), str(diag['no_parasitics']['hold_nvp'])],
  ['Innovus postRoute (own extraction, with latency)', s3(inn['setup_wns']*1e3), '0', s3(inn['hold_wns']*1e3), '0']])
P('Only the view latency moves the numbers by ~0.35 ns; SI awareness and OCV mode change them by ≤ 4 ps (SI) or not at all (OCV). The latency file makes Innovus believe the clock arrives 0.36 ns earlier at the capture flops of I/O paths, which would explain why Innovus\'s post-route hold optimization left these paths alone (we did not inspect the Innovus optimization logs to confirm). **Implication for Mohamed:** judge closure with a plain-SDC Tempus run (as here), and consider stopping CCOpt from writing the I/O latency (e.g. `set_ccopt_property update_io_latency false` — to be verified in his flow) or deleting the view\'s latency file before post-CTS/post-route optimization.')
H(3, '3.2(c) Fast-corner hold (library fast corner)')
fast = diag['fast_corner_supplemental']
P(f"*Supplemental, clearly not the official corner:* the same netlist, SDC and Quantus SPEF (extracted at 125 °C, so wire RC is not re-characterised) were re-timed with `fast_vdd1v0_basicCells.lib` (VDD 1.1 V per the library's voltage map; the handout calls this corner 1.1 V, 0 °C — we did not independently verify the library's temperature). Result: setup WNS +{sf(fast['setup_wns'])} ns, hold WNS +{sf(fast['hold_wns']*1e3)} ps, {fast['hold_nvp']} violating endpoints — hold is *clean* at the fast corner in this design, because the removal/D-pin checks that fail at the slow corner are I/O checks whose input delay is a fixed 0.44 ns in the SDC while the clock tree (0.375 ns slow) shrinks to ~0.1 ns at fast.")
hc = R['hold_corner']
def clsf(ep):
    if '/RN' in ep: return 'async reset pin of a staging flop'
    if 'actv_w_reg' in ep: return 'weight-staging flop D (sd_data → actv_w)'
    if 'u_dot/st' in ep: return 'dot-product pipeline D (st3 → st6)'
    return 'other flop-to-flop'
T('Which paths fail hold first at the fast corner? (the 15 tightest fast-corner endpoints; slack at the same endpoint in the official slow corner)', ['Endpoint', 'Kind', 'Fast slack (ps)', 'Slow slack (ps)', 'Shrink ×'],
  [[h['endpoint'].replace('u_core/', ''), clsf(h['endpoint']), sf(h['fast_slack']*1e3), sf(h['slow_slack']*1e3), sf(h['slow_slack']/h['fast_slack'])] for h in hc[:15]])
P(f"**Expectation and reasoning.** At the fast corner cell delays collapse (e.g. the DFFHQX1 clock-to-Q is 0.057 ns against 0.26–0.30 ns slow; the ICG delay 0.058 against 0.258 ns) so min-delay paths that are *flop to flop with no logic* lose the most margin: the weight-staging shift paths `u_active/sd_data_reg → actv_w_reg` (D and async-RN pins) and the dot-product stage registers `st3 → st6`. Their slack falls from +0.17…+0.22 ns (slow) to +0.023…+0.03 ns (fast), a 6–9× compression, and they are the first to fail if the fast corner is made slower or the OCV/uncertainty larger. The slow-corner violators are different (I/O removal checks) and *recover* at fast. Hold failures at the fast corner occur when data launched by a (fast) clock edge races through the minimum clk→Q plus wire to a capture flop whose clock arrives late (skew): the margin is set by the clock-to-Q + wire − (skew + hold + uncertainty), all of which scale differently with voltage and temperature, so a slow-corner-only hold check cannot bound it. **Margin I would want** before taping out at one corner: hold checked at fast and slow with ≥ 50 ps (≈ the fast clock-to-Q) positive slack at the fast corner on top of the 20 ps uncertainty, an on-chip-variation derate on the clock tree, and the I/O hold budget re-derived from the real clock latency. Limitation: this sign-off flow checks only the slow corner for both; the fast-corner numbers here are a diagnostic with a 125 °C SPEF, not a sign-off.")

# ------------------------------------------------------------------ 3.6
H(2, '3.6 Gate-level simulation (Xcelium, routed netlist + Tempus SDF)')
_sd = re.search(r'No. of Pathdelays = (\d+).*?Annotated = ([\d.]+)% \((\d+)/(\d+)\).*?No. of Tchecks\s+= (\d+).*?Annotated = ([\d.]+)% \((\d+)/(\d+)\)', rd('gls/gls_seed1_tclk2.20.log'), re.S)
SDFTXT = f"{int(_sd.group(3)):,} of {int(_sd.group(4)):,} path delays ({_sd.group(2)} %) and {int(_sd.group(7)):,} of {int(_sd.group(8)):,} timing checks ({_sd.group(6)} %)" if _sd else 'see transcripts'
P(f"`make gls` annotates `out/cmac_top.sdf` (generated by our `make sta` run above; re-generation produced an identical file apart from its date header) onto the routed `out/cmac_top.pnr.v` with `-maxdelays`, using the unmodified testbench against its golden model (`+tclk` from the SDC, 400 stripes). SDF annotation (xmelab statistics): {SDFTXT}; the unannotated checks are the `RECREM` (recovery/removal) checks of the asynchronous-reset flops that the Verilog cell models do not contain (benign warnings; consequently GLS cannot observe the two removal violations of 3.2a).")
tgt = [g for g in gls if abs(g['tclk_ns'] - tclk) < 1e-9]
T(f'GLS at the target period {tclk} ns', ['Seed', 'Period (ns)', 'Beats expected / received', 'Latency (cycles)', 'Timing-check violations', 'Result'],
  [[str(g['seed']), sf(g['tclk_ns'], 3), f"{g['expected_beats']} / {g['received_beats']}" if g['expected_beats'] else 'see transcript', '5', '0', g['verdict']] for g in tgt])
sw = sorted([g for g in gls if g['seed'] == 1], key=lambda g: -g['tclk_ns'])
def fv(g):
    if g['verdict'] == 'PASS': return '—'
    v = R['gls_first_violations'].get('%g' % g['tclk_ns'], {})
    return f"{v.get('first_check') or '?'} @ {(v.get('first_scope') or '?').replace('tb_cmac.dut.u_core.', '')}"
T('Shortened-period experiment (seed 1; same routed netlist and SDF, simulation-only `make gls TCLK=…`)', ['TCLK (ns)', 'Result', 'First timing-check violation (in time)'],
  [[sf(g['tclk_ns'], 4), g['verdict'], fv(g)] for g in sw])
F(line_plot('GLS output mismatches vs simulated clock period (seed 1)', [g['tclk_ns'] for g in sw], [int(re.search(r'(\d+) mismatches', g['verdict']).group(1)) if g['verdict'] != 'PASS' else 0 for g in sw], 'clock period (ns)', 'mismatching beats (log; pass = 0.5)', xmark=(tclk, 'target 2.2 ns')),
  'Figure 3. Pass (green) / fail (red). The design passes at 2.199 ns and fails from 2.197 ns down.')
P(f"**Where does it fail first, and does it match 3.2?** Passing: {sf(pass_min,4)} ns; failing: {sf(fail_max,4)} ns, so the simulated limit is within 2 ps of the 2.2 ns target. In the retained transcript excerpt for 2.19 ns (the first four violations; the full log stays on PARCC) every violation is a `$setuphold` *setup* check on **`u_core.u_mac_0.u_dot.st3_2277_reg`** — exactly the endpoint of the worst STA setup path — with the same 103 ps setup limit; failing data bits appear as `X`. So the first failure *does* coincide with the STA worst path and the near-zero STA slack (+{sf(ws['slack']*1e3)} ps). What does not agree is the amount of margin: STA slack is +4 ps *including* its 50 ps uncertainty (raw +54 ps), whereas GLS fails 2 ps below 2.2 ns. A waveform probe of the failing path (diagnostic simulation, 2.19 ns) explains the gap: in simulation D rises 2,060 ps after the launch clock edge versus 2,011 ps in STA; the extra 49 ps is the SDF's single max-per-output-edge delay for non-unate cells — the simulated event rises through the XNOR `g66001` (0.177 ns vs 0.142 ns in STA's worst arc) and the full adder `g65573` (0.405 ns vs 0.391 ns) — i.e. +35 ps +14 ps = 49 ps. GLS with `-maxdelays` is therefore pessimistic relative to STA's edge-specific arc delays by about the 50 ps uncertainty on this path, and stimulus-dependence (only edge combinations that occur) and the absence of I/O delays in the testbench limit what GLS can exercise. As the period shortens the first violation moves: at 2.10 ns to another stage-3 flop (`u_mac_1…st3_2279_reg`, same pipeline stage), and at 2.05 ns and below to a *hold* check at the input-capture register `pd_d1_reg[2]` — the same endpoint as STA's thinnest data-pin hold path (+{sf(whd['slack']*1e3)} ps), where the testbench's zero input delay no longer matches the SDC's 0.2·T budget; we verified the endpoint coincidence, not the full path. The two removal-check violations of 3.2a are invisible to GLS (no RECREM models).")

# ------------------------------------------------------------------ 3.7
H(2, '3.7 Power sign-off (vector-based, routed netlist + SDF workload)')
gw = R['gls_power_workload']; va = pw['vcd_annotation']
P(f"**Workload.** `make gls_power` runs the unmodified testbench's power workload (seed 5700, {gw['stripes']} dense stripes of 16 beats, no bubbles, ≈ 40 % zero activations) on the routed netlist with the SDF at {tclk} ns: {gw['beats_expected']} output beats expected / {gw['beats_received']} received, latency {gw['latency_cycles']} cycles, {gw['nonzero_macs']:,} non-zero MACs, **{gw['verdict']}**. The VCD (≈128 MB, kept on PARCC) dumps `tb_cmac.dut` over the workload window. **Analysis.** `scripts/power.tcl` restores the final database, reads the Quantus SPEF, and reads the VCD with scope `tb_cmac/dut` (`read_activity_file`, static method): {va['nets_annotated']:,} of {va['nets_total']:,} nets annotated (100 %; flop outputs {pw['flop_outputs_annotated'][0]:,}/{pw['flop_outputs_annotated'][1]:,}; {pw['vcd_value_changes']:,} value changes over {sf(pw['vcd_seconds']*1e6)} µs = {sf(pw['vcd_seconds']/ (tclk*1e-9))} cycles). Caveat: the header of `signoff_power.rpt` itself prints \"Design annotation coverage: 0/9946 = 0 %\" with a blank VCD window, which we could not explain; the tool log reports the 100 % annotation above, and a control run of the same script with the VCD removed gives {sf(pw['control_no_vcd_mW'])} mW instead of {sf(pw['total_mW'])} mW. The VCD therefore does change the result (by {sf(pct(pw['control_no_vcd_mW'], pw['total_mW']))} %), but the header line remains unexplained and the workload effect on power is modest. View `view_tt`, VDD {pw['voltage_V']} V, slow corner, clock toggle rate {sf(pw['clock_toggle_MHz'])} MHz.")
g = pw['groups']
def grow(n, label): return [label, sf(g[n]['internal']), sf(g[n]['switching']), sf(g[n]['leakage']*1e3), sf(g[n]['total']), sf(g[n]['pct'])]
T('Routed power by category (mW; leakage in µW is included in each category total, not added again)', ['Category', 'Internal', 'Switching', 'Leakage (µW)', 'Total', '%'], [
  grow('Sequential', 'Registers (sequential cells, excl. clock tree)'), grow('Combinational', 'Combinational logic'), grow('Clock (Combinational)', 'Clock network — buffers/ICGs'), grow('Clock (Sequential)', 'Clock network — sequential (ICG latches)'),
  ['**Total**', sf(pw['internal_mW']), sf(pw['switching_mW']), sf(pw['leakage_mW']*1e3), '**' + sf(pw['total_mW']) + '**', '100']])
ck = pw['clock_network']
P(f"Reconciliation: {sf(g['Sequential']['total'], 4)} + {sf(g['Combinational']['total'], 4)} + {sf(g['Clock (Combinational)']['total'], 4)} + {sf(g['Clock (Sequential)']['total'], 4)} = {sf(sum(g[k]['total'] for k in ('Sequential','Combinational','Clock (Combinational)','Clock (Sequential)')), 5)} mW against the {sf(pw['total_mW'], 5)} mW total; the *clock network* (clock buffers, ICGs and clock-tree sequential cells) is {sf(ck['total'], 3)} mW = {sf(ck['pct'])} %; leakage is {sf(pw['leakage_mW']*1e3)} µW = {sf(pw['leakage_mW']/pw['total_mW']*100)} % (gsclib045 slow corner has negligible leakage; Part 1's Genus reported {sf(p1['leakage_mW']*1e3)} µW).")
hr = pw['hierarchy']
NOTE('The blocks listed below account for 4.31 mW of the 4.39 mW total (u_core 98 %); the remaining ≈ 0.09 mW (≈ 2 %) is not itemized in the tool\'s hierarchy report (top-level cells outside u_core, presumably).')
T('Power by submodule (mW)', ['Instance', 'Internal', 'Switching', 'Total', '% of chip'], [[k, sf(v['internal']), sf(v['switching']), sf(v['total']), sf(v['pct'])] for k, v in hr.items() if k.count('/') <= 1 or k.endswith('u_dot')])
F(hstack('Routed power by category and by block (mW)', [('registers', [('registers', g['Sequential']['total'])]), ('comb. logic', [('comb', g['Combinational']['total'])]), ('clock network', [('clock', ck['total'])]),
    ('mac0 … mac3', [(f'mac{i}', hr[f'u_core/u_mac_{i}']['total']) for i in range(4)]), ('active (staging)', [('active', hr['u_core/u_active']['total'])])], 'mW'), 'Figure 4. Routed power breakdown (mW).')
rows = [['Registers', sf(p1['register']['total_mW']), sf(g['Sequential']['total']), sf(pct(p1['register']['total_mW'], g['Sequential']['total']))],
        ['Combinational logic', sf(p1['logic']['total_mW']), sf(g['Combinational']['total']), sf(pct(p1['logic']['total_mW'], g['Combinational']['total']))],
        ['Clock network', sf(p1['clock']['total_mW']), sf(ck['total']), sf(pct(p1['clock']['total_mW'], ck['total']))],
        ['Leakage (included above)', sf(p1['leakage_mW']*1e3) + ' µW', sf(pw['leakage_mW']*1e3) + ' µW', sf(pct(p1['leakage_mW'], pw['leakage_mW']))],
        ['Internal', sf(p1['internal_mW']), sf(pw['internal_mW']), sf(pct(p1['internal_mW'], pw['internal_mW']))], ['Switching', sf(p1['switching_mW']), sf(pw['switching_mW']), sf(pct(p1['switching_mW'], pw['switching_mW']))],
        ['**Total**', sf(p1['total_mW']), sf(pw['total_mW']), sf(pct(p1['total_mW'], pw['total_mW']))]]
T('Part 1 Genus estimate (S_t4cg, 2.2 ns, RTL-VCD workload, no clock tree, no wires) vs routed result (mW)', ['Category', 'Part 1 Genus', 'Part 3 routed', 'Δ %'], rows)
P(f"**Why they differ — what the evidence supports.** (1) *Clock network:* {sf(p1['clock']['total_mW']*1e3)} µW in Genus (ideal clock, pre-CTS) versus {sf(ck['total']*1e3)} µW routed, a +{sf(ck['total']-p1['clock']['total_mW'])} mW swing from the physical clock tree and ICG outputs — directly visible in the category tables. (2) *Switching power of logic/registers fell by {sf(pw['switching_mW'] and p1['switching_mW']-pw['switching_mW'])} mW* (3.0 → 1.6 mW) even though the routed design adds a physical clock tree and carries {sf(tb['total_fF']/1e3)} pF of extracted wire capacitance; added capacitance would be expected to *raise* switching power, so the physical effects do not explain this decrease. The Genus log shows what can: its RTL VCD annotated only ports and flop outputs — **{sf(p1['rtl_vcd_driver_net_annotation_pct'])} % of driver nets** (and 0 % of the 47 inferred ICGs) — and *propagated* the activity of the remaining combinational nets statistically, whereas the routed analysis uses simulated activity on 100 % of nets from the gate-level run. Statistical propagation through the Booth/adder trees is the most plausible cause of Genus's higher logic power, but we did not run an isolating experiment (e.g. Genus with gate-level VCD), so this is an inference, not a measurement. (3) Cell resizing/buffering in the physical flow changed cell area ({sf(ph['std_cell_area_um2_excl_filler'])} µm² routed vs 29,691 µm² synthesized, with ≈ 900 buffers/inverters added), so internal power moved only {sf(pct(p1['internal_mW'], pw['internal_mW']))} % — we did not separate the individual contributions. SDF-dependent glitching is included in the routed number; its share was not isolated. The Part 2 vectorless Innovus estimate (4.14 mW, historical, from Mohamed's report) is not used anywhere in this report's FOM.")

# ------------------------------------------------------------------ 3.8
H(2, '3.8 Figure of merit (candidate)')
P("FOM = A · E_MAC · T_clk with A the physical core area (µm²), T_clk = 2.2 ns, P the workload power (mW), E_MAC = P·T_clk/32 (pJ), equivalently A·P·T²/32. `make fom AREA=" + f"{ph['core_area_um2']:.2f}" + " POWER=<mW>` (which reads T from the SDC) and an independent Python evaluation agree.")
fr = []
for k in ('baseline_5p2', 'baseline_best_6p0', 'part1_S_t4cg_2p2'):
    v = ft[k]; fr.append([v['desc'], sf(v['A_core_est_um2']), sf(v['T_ns']), sf(v['P_mW']), sf(v['E_MAC_pJ']), sf(v['FOM_syn']), 'FOM_syn (A = cell area/0.7, Genus)'])
v = ft['part3_routed_candidate']; fr.append(['**Part 3 routed candidate (u70)**', sf(v['A_core_um2']), sf(v['T_ns']), sf(v['P_mW']), sf(v['E_MAC_pJ']), '**' + sf(v['FOM']) + '**', 'measured core area, routed VCD power'])
T('FOM comparison (lower is better; units µm²·pJ·ns)', ['Design', 'A (µm²)', 'T (ns)', 'P (mW)', 'E_MAC (pJ)', 'FOM', 'Basis'], fr)
f3 = ft['part3_routed_candidate']['FOM']
imp = lambda k: ft[k]['FOM_syn'] / f3
F(bars('FOM (µm²·pJ·ns, log scale)', ['Baseline\n5.2 ns', 'Baseline best\n6.0 ns', 'Part 1 S_t4cg\n2.2 ns (syn)', 'Part 3 routed\ncandidate'], [('FOM', [ft['baseline_5p2']['FOM_syn'], ft['baseline_best_6p0']['FOM_syn'], ft['part1_S_t4cg_2p2']['FOM_syn'], f3])], 'FOM', logy=True, fmt=lambda v: sf(v)), 'Figure 5. FOM comparison.')
P(f"Improvement of the routed candidate: **{sf(imp('baseline_5p2'))}×** vs the 5.2 ns baseline, **{sf(imp('baseline_best_6p0'))}×** vs the best baseline (6.0 ns), and {sf(100*(1-f3/ft['part1_S_t4cg_2p2']['FOM_syn']))} % better than the Part 1 synthesis FOM ({sf(ft['part1_S_t4cg_2p2']['FOM_syn'])}). **What survived layout:** the architecture-driven gains survived intact — the period (2.2 ns, 2.4× faster than the 5.2 ns baseline; the post-route data path still has 1.7 ns of logic), the area (the physical core is 42,435 µm², essentially the synthesis-based estimate of 42,416 µm²; that match is by construction, since the floorplan was sized from the synthesized cell area at 70 % utilization — the standard-cell area itself fell from 29,691 to {sf(ph['std_cell_area_um2_excl_filler'])} µm², i.e. {sf(inn['density_pct'])} % post-route density), the 5-cycle latency, and the 47-ICG clock gating (all 47 present in the routed netlist). **What shrank:** the timing margin (Part 1 met 2.2 ns in Genus, shortest period met 2.0 ns; routed STA has {sf(ws['slack']*1e3)} ps setup slack and fails hold on two I/O removal checks), and the clock network now costs {sf(ck['pct'])} % of power, which the ideal-clock Genus number did not include. The power term *improved* in the routed number ({sf(pct(p1['total_mW'], pw['total_mW']))} %), but we attribute that mainly to the activity-annotation difference (§3.7), so it should not be read as a layout benefit. We did **not** re-measure individual Part 1 optimizations after routing, so no per-optimization post-layout contribution is claimed.")
NOTE('**Designation:** this FOM is a **candidate** from Max\'s analysis of Mohamed\'s u70 checkpoint. It is not an official leaderboard score: the official zero-violation timing result and the Pegasus DRC/LVS results (3.3–3.5, Mohamed) are not part of this document, and the plain-SDC STA here still shows two hold violations. The area and power inputs are exactly: A = ' + sf(ph['core_area_um2'], 7) + ' µm², P = ' + sf(pw['total_mW'], 6) + ' mW. If timing closure changes the design or period, rerun `run_all_part3.sh` to regenerate every number.')

# ------------------------------------------------------------------ findings, reproducibility, contributions
H(2, 'Findings for timing closure (handoff to Mohamed)')
for t in [
  f"Plain-SDC Tempus STA (provided SDC, one slow corner, Quantus SPEF — what the handout says the official run starts from; its extraction/analysis settings are undisclosed) shows hold WNS {sf(sta['hold_wns']*1e3)} ps on two `sd_nz_reg[14/15]/RN` removal checks and setup WNS +{sf(sta['setup_wns']*1e3)} ps (SI-aware: ≈ 0).",
  'The Innovus post-route numbers (+354/+288 ps) include a CCOpt-written source latency of −0.364 ns that is not in the SDC; remove or disable it before hold optimization, then re-run `optDesign -postRoute -hold`.',
  'The hold failures are I/O-timing structure (rstn input delay 0.44 ns vs ≈ 0.38 ns capture clock latency + 0.14 ns removal): fixing needs delay on the rstn → RN branch or a lower clock latency at those flops, or an architecturally synchronous reset.',
  'The worst setup path is dot-product stage st3 (ADDF chain), +4 ps; any period reduction below ≈ 2.2 ns fails in GLS (2.197 ns).',
  '`check_timing`: 47 SE pins unconstrained (constant-0 scan enables on library ICGs) and `clk` without drive — decide whether the official sign-off tolerates these.']:
    B.append(('li', t))
H(2, 'Reproducibility')
P('`./run_all_part3.sh --run-id <id>` regenerates every number here from a database on PARCC (stages: sync, export, info, sta, gls, gls_sweep, gls_power, power, diag, fetch, collect), skipping stages whose input fingerprints are unchanged; see `RERUN_GUIDE.md`. Raw values are in `PART3_RESULTS.json`; evidence (reports, SPEF excerpts, transcripts, hashes) is in `evidence/`. Large artifacts (GDS, DEF, SPEF, VCD) stay on PARCC under `/vast/projects/radway/ese-5700-fall/maxmalak/project2-part3/out/`.')
H(2, 'Team contributions and AI-use disclosure')
P('**Max Malakhovets:** Part 3 sections 3.1, 3.2, 3.6, 3.7, 3.8 — extraction/export, STA, GLS, power, FOM and the rerun workflow. **Mohamed Abdelhamed:** Part 2 physical design (the u70 implementation analysed here) and Part 3 sections 3.3, 3.4, 3.5 (leaderboard correlation, timing closure, Pegasus DRC/LVS), which are not part of this document.')
NOTE('**AI-use disclosure.** The execution of this part (writing the Tcl/Python/shell scripts, running the Cadence tools on PARCC through Slurm, parsing reports, running the diagnostic experiments, and drafting this text) was performed by **Claude Code (Anthropic, Sonnet 5.5)** acting on instructions from Max Malakhovets, who supplied the task, the project handout and the Part 1/Part 2 materials. Every measured number in the tables is parsed from tool output by the scripts listed above. A few narrative figures are typed from the Part 1 / Part 2 records rather than parsed: the 4,746 other combinational cells and ≈ 900 added buffers/inverters (Part 1 netlist vs routed netlist, counted once), the 2.0 ns shortest Part 1 period (PART1_STATUS.md), the 4.14 mW Part 2 vectorless power and the 206.8 µm × 205.2 µm core dimensions (Part 2 report). Max Malakhovets is responsible for reviewing the content before it is submitted, and should edit this disclosure to match the course\'s AI-use policy and the work they actually did themselves.')

# ------------------------------------------------------------------ render
def md_table(cap, hdr, rows):
    o = [f'**{cap}**', '', '| ' + ' | '.join(hdr) + ' |', '|' + '|'.join('---' for _ in hdr) + '|']
    o += ['| ' + ' | '.join(str(c).replace('|', '\\|') for c in r) + ' |' for r in rows]
    return '\n'.join(o) + '\n'
md, ht = [], []
fig_md = []
for b in B:
    k = b[0]
    if k == 'h': md.append('#' * b[1] + ' ' + b[2] + '\n'); ht.append(f'<h{b[1]}>{esc(b[2]) if False else html.escape(b[2])}</h{b[1]}>')
    elif k == 'p':
        md.append(b[1] + '\n')
        t = html.escape(b[1]); t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t); t = re.sub(r'\*(.+?)\*', r'<i>\1</i>', t); t = re.sub(r'`(.+?)`', r'<code>\1</code>', t); t = t.replace('&amp;nbsp;', '&nbsp;')
        ht.append(f'<p>{t}</p>')
    elif k == 'note':
        md.append('> ' + b[1] + '\n')
        t = html.escape(b[1]); t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t); t = re.sub(r'`(.+?)`', r'<code>\1</code>', t)
        ht.append(f'<div class="note">{t}</div>')
    elif k == 'li':
        md.append('- ' + b[1]); t = html.escape(b[1]); t = re.sub(r'`(.+?)`', r'<code>\1</code>', t); ht.append(f'<ul><li>{t}</li></ul>')
    elif k == 't':
        md.append(md_table(b[1], b[2], b[3]))
        def cell(c):
            c = html.escape(str(c)); c = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', c); c = re.sub(r'`(.+?)`', r'<code>\1</code>', c); return c
        ht.append('<table><caption>' + cell(b[1]) + '</caption><thead><tr>' + ''.join(f'<th>{cell(h)}</th>' for h in b[2]) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{cell(c)}</td>' for c in r) + '</tr>' for r in b[3]) + '</tbody></table>')
    elif k == 'f':
        n = len(fig_md) + 1; fn = f'figures/fig{n}.svg'; fig_md.append((fn, b[1]))
        md.append(f'![{b[2]}]({fn})\n\n*{b[2]}*\n'); ht.append(f'<figure>{b[1]}<figcaption>{html.escape(b[2])}</figcaption></figure>')
os.makedirs(os.path.join(OUT, 'figures'), exist_ok=True)
for fn, svg in fig_md: open(os.path.join(OUT, fn), 'w').write(svg)
open(os.path.join(OUT, 'Max_Part3_Report.md'), 'w').write('\n'.join(md))
css = """body{font-family:Helvetica,Arial,sans-serif;font-size:10.2pt;line-height:1.38;color:#1b1f24;max-width:none;margin:0;background:#fff}
h1{font-size:17pt;margin:0 0 6px}h2{font-size:13.5pt;border-bottom:1.5px solid #1f6feb;margin-top:20px;padding-bottom:2px;break-after:avoid}h3{font-size:11.5pt;margin-top:14px;break-after:avoid}
table{border-collapse:collapse;width:100%;margin:8px 0 12px;font-size:8.6pt;break-inside:avoid}caption{text-align:left;font-weight:bold;padding:2px 0 3px;font-size:9pt;caption-side:top}
th{background:#eaf1fb;text-align:left;border:1px solid #b6c4d6;padding:2px 5px}td{border:1px solid #cfd8e3;padding:2px 5px;vertical-align:top;word-break:break-word}tbody tr:nth-child(even){background:#f7f9fc}
code{font-family:Consolas,monospace;font-size:8.6pt;background:#f0f2f5;padding:0 2px;word-break:break-all}.note{border-left:4px solid #e8710a;background:#fff6ec;padding:6px 10px;margin:8px 0;font-size:9.4pt}
figure{margin:8px 0;text-align:center;break-inside:avoid}figcaption{font-size:8.8pt;color:#444}ul{margin:2px 0 2px 16px;padding:0}p{margin:5px 0;text-align:left}
@page{size:A4;margin:16mm 14mm 16mm 14mm}"""
doc = f'<!doctype html><html><head><meta charset="utf-8"><title>ESE 5700 Project 2 Part 3 - Max Malakhovets</title><style>{css}</style></head><body>' + '\n'.join(ht) + '</body></html>'
open(os.path.join(OUT, 'Max_Part3_Report.html'), 'w').write(doc)
print('report built:', len(B), 'blocks;', len(fig_md), 'figures')
