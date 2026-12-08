#!/usr/bin/env python3
"""Assemble deliverables/ from a run directory: report (md/html/pdf via headless Edge), docs, scripts, evidence,
hashes, source tarball and the handoff zip; copy PDF+zip to the Windows folder.
usage: build_deliverables.py RUN_DIR DELIV_DIR"""
import os, sys, shutil, subprocess, hashlib, json, tarfile, zipfile, glob
RUN, D = sys.argv[1], sys.argv[2]
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(H)
WIN = '/mnt/c/Users/Max/Downloads/ESE5700_Part3_Deliverables'
def sh(c, **k): return subprocess.run(c, shell=True, check=k.get('check', True), capture_output=True, text=True)
shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
SRC = os.path.join(D, 'Max_Part3_Report_Source')
print(sh(f'python3 -I part3/build_report.py {RUN} {SRC}').stdout.strip())
shutil.move(os.path.join(SRC, 'Max_Part3_Report.md'), os.path.join(D, 'Max_Part3_Report.md'))
shutil.copytree(os.path.join(SRC, 'figures'), os.path.join(D, 'figures'))
# PDF via headless Edge (Windows side); no external deps
os.makedirs(WIN, exist_ok=True); B = os.path.join(WIN, '_build'); os.makedirs(B, exist_ok=True)
shutil.copy(os.path.join(SRC, 'Max_Part3_Report.html'), os.path.join(B, 'r.html'))
EDGE = '/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
r = sh(f'timeout 120 "{EDGE}" --headless --disable-gpu --no-pdf-header-footer --print-to-pdf="C:\\\\Users\\\\Max\\\\Downloads\\\\ESE5700_Part3_Deliverables\\\\_build\\\\r.pdf" "file:///C:/Users/Max/Downloads/ESE5700_Part3_Deliverables/_build/r.html"', check=False)
print(r.stdout.strip()[-200:], r.stderr.strip()[-200:])
pdf = os.path.join(D, 'Max_Part3_Report.pdf'); shutil.copy(os.path.join(B, 'r.pdf'), pdf)
# docs
print(sh(f'python3 -I part3/build_docs.py {RUN} {D}').stdout.strip())
for f in ('PART3_REQUIREMENTS_CHECKLIST.md', 'PART3_PROGRESS.md'):
    if os.path.exists(f): shutil.copy(f, D)
shutil.copy(os.path.join(RUN, 'PART3_RESULTS.json'), D)
shutil.copy('PART3_RUN_MANIFEST.tsv', D)
# scripts
S = os.path.join(D, 'scripts'); os.makedirs(S)
for f in ('run_all_part3.sh', 'run_part3.sh', 'run_part3_remote.sh', 'sync_part3_to_parcc.sh'): shutil.copy(f, S)
shutil.copytree('part3', os.path.join(S, 'part3'), ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'probe*.tcl', 'probe_gls.log'))
shutil.copytree('scripts', os.path.join(S, 'scripts'))      # flow scripts incl. completed innovus/tempus/power.tcl (sta_metrics.tcl unmodified)
shutil.copytree('tools_part3', os.path.join(S, 'tools_part3'), ignore=shutil.ignore_patterns('__pycache__'))
# evidence (small): everything except huge raw sweep logs / VCDs / GDS / DEF
E = os.path.join(D, 'evidence'); shutil.copytree(os.path.join(RUN, 'evidence'), E, ignore=shutil.ignore_patterns('gls_power_*.stdout'))
for f in glob.glob('part3_logs/driver_run*.log'): shutil.copy(f, os.path.join(E, 'logs'))
# hashes of inputs and big remote artifacts
RD = '/vast/projects/radway/ese-5700-fall/maxmalak/project2-part3'
rem = '# hashes of the copies pulled from PARCC into evidence/ (same bytes as PARCC out/ at fetch time):\n' + sh('cd %s/evidence && sha256sum netlist/cmac_top.pnr.v sdf/cmac_top.sdf spef/cmac_top.quantus.spef spef/cmac_top.innovus.spef' % RUN).stdout
rem += ('# NOT hashed in this package (PARCC login credential had expired when packaging; run after re-authenticating):\n'
        f'#   ssh parcc5700 "cd {RD}/out && sha256sum cmac_top.pnr.lvs.v cmac_top.def cmac_top.gds cmac_gls.vcd && ls -la cmac_top.gds cmac_top.def cmac_gls.vcd && find db/final.enc.dat -type f ! -name \'*.log\' | sort | xargs sha256sum | sha256sum"\n')
loc = sh('sha256sum rtl/*.v rtl/nvdla/*.v rtl/filelist.f constraints/cmac_top.sdc scripts/*.tcl scripts/qrc.layermap tb/tb_cmac.sv ref/ref_cmac.v tools/fom.py incoming/ESE5700_Part2.tar.gz').stdout
open(os.path.join(E, 'INPUT_AND_ARTIFACT_HASHES.txt'), 'w').write('# inputs (local)\n' + loc + f'\n# large artifacts kept on PARCC: {RD}/out/ (not in this zip; hashes of the GDS/DEF/LVS netlist/VCD/database are pending, see the command above)\n' + rem)
# candidate source tarball
with tarfile.open(os.path.join(D, 'Max_Part3_candidate_source.tar.gz'), 'w:gz') as t:
    for p in ('rtl', 'scripts', 'constraints'): t.add(p, filter=lambda ti: None if '__pycache__' in ti.name else ti)
open(os.path.join(D, 'README_SOURCE_ARCHIVE.txt'), 'w').write('Max_Part3_candidate_source.tar.gz = rtl/ scripts/ constraints/ of Max\'s Part 3 workspace (Part 1 optimized RTL, completed innovus/tempus/power scripts, SDC at CLK_PERIOD 2.20).\nCANDIDATE ONLY: not the final official team submission; timing closure/DRC/LVS (Mohamed) not integrated.\n')
# manifest
with open(os.path.join(D, 'manifest.sha256'), 'w') as m:
    for root, _, fs in os.walk(D):
        for f in sorted(fs):
            p = os.path.join(root, f)
            if f == 'manifest.sha256': continue
            m.write(hashlib.sha256(open(p, 'rb').read()).hexdigest() + '  ' + os.path.relpath(p, D) + '\n')
z = os.path.join(os.path.dirname(os.path.abspath(D)), 'Max_ESE5700_Project2_Part3_Handoff.zip')
if os.path.exists(z): os.remove(z)
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
    for root, _, fs in os.walk(D):
        for f in fs:
            p = os.path.join(root, f); zf.write(p, os.path.join('Max_ESE5700_Project2_Part3_Handoff', os.path.relpath(p, D)))
print('zip', z, os.path.getsize(z))
