"""Verify archive preservation, current document links and unchanged design sources."""
from pathlib import Path
import hashlib,json,re,os
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
errors=[];notes=[]
latest=json.loads((ROOT/'archive/organization-20261007/manifest.json').read_text(encoding='utf-8'))
relocations={r['from'].replace('\\','/'):r['to'].replace('\\','/') for r in latest['files']}
# 2026-10-22: superseded CAD studies and tmp/ moved to archive/organization-20261022 (applied after 2026-10-07).
newest=json.loads((ROOT/'archive/organization-20261022/manifest.json').read_text(encoding='utf-8'))
relocations22={r['from']:r['to'] for r in newest['files']}
def moved22(key):return relocations22.get(key.replace('\\','/'),key.replace('\\','/'))
# 2026-10-22: superseded 3D exports and tool runtimes were moved to the Recycle Bin with the user's approval.
recycled_rows=json.loads((ROOT/'archive/organization-20261022/recycled.json').read_text(encoding='utf-8'))['files']
recycled={r['path'] for r in recycled_rows}
def is_recycled(p):return p.relative_to(ROOT).as_posix() in recycled
recycled_skipped=0
def located(name):
    key=name.replace('\\','/')
    return ROOT/moved22(relocations.get(key,key))
manifest=json.loads((ROOT/'archive/organization-20261006/manifest.json').read_text(encoding='utf-8'))
updates={row['path']:row for row in manifest.get('intentional_current_updates',[])}
count=0
for row in manifest['files']:
    p=located(row['to'])
    if is_recycled(p):recycled_skipped+=1;continue
    if not p.is_file():errors.append('Missing preserved file: '+row['to']);continue
    expected=row.get('sha256_after',row['sha256_before'])
    if row['to'] in updates:
        edit=updates[row['to']];backup=ROOT/edit['original_preserved_at']
        if not backup.is_file() or sha(backup)!=row['sha256_before']:errors.append('Before-update backup differs: '+row['to'])
        expected=edit['sha256_after']
    if sha(p)!=expected:errors.append('Preserved file differs: '+row['to'])
    count+=1
for row in latest['files']:
    p=ROOT/moved22(row['to'])
    if is_recycled(p):recycled_skipped+=1;continue
    if not p.is_file() or sha(p)!=row['sha256_after']:errors.append('2026-10-07 preserved file differs: '+row['to'])
    if row.get('original_preserved_at'):
        original=ROOT/row['original_preserved_at']
        if not original.is_file() or sha(original)!=row['before_update_sha256']:errors.append('Original before intentional update differs: '+row['to'])
for row in manifest['snapshots']:
    p=ROOT/moved22(row['to'])
    if is_recycled(p):recycled_skipped+=1;continue
    if not p.is_file():errors.append('Missing snapshot: '+row['to'])
    # Markdown links were deliberately rewritten during the move.
    elif p.suffix.lower()!='.md' and sha(p)!=row['sha256']:errors.append('Snapshot differs: '+row['to'])

md=[ROOT/'README.md',ROOT/'IR_Protocol.md',*ROOT.joinpath('docs').rglob('*.md'),*ROOT.joinpath('Hardware_v2').rglob('*.md'),ROOT/'archive/README.md',ROOT/'archive/organization-20261006/README.md']
links=0
for p in md:
    t=p.read_text(encoding='utf-8-sig')
    # Fenced examples are not links; unwrap angle-bracket paths with spaces.
    t=re.sub(r'```.*?```','',t,flags=re.S)
    for raw in re.findall(r'!?\[[^\]\n]*\]\(([^\n]+?)\)',t):
        ref=raw.strip()
        if ref.startswith('<'):ref=ref[1:ref.index('>')]
        else:ref=re.split(r'\s+["\']',ref,maxsplit=1)[0]
        if not ref or re.match(r'^(?:https?:|mailto:|codex:|data:|#)',ref):continue
        target=ref.split('#')[0]
        dest=(p.parent/target).resolve()
        if not dest.exists():errors.append('Broken link: '+p.relative_to(ROOT).as_posix()+' -> '+target)
        links+=1

v=json.loads((ROOT/'Hardware_v2/power-switch-review/validation.json').read_text(encoding='utf-8'))
# Old USB/battery observations refer to the preserved pre-module sketches.
# Keep those hashes immutable; validate the current candidate separately.
for folder,source in [('RGBSwitchCheck','power_switch_bench.cpp'),('RGBPowerCheck','main.cpp')]:
    pack=ROOT/'Hardware_v2/power-switch-review/arduino'/folder
    if sha(pack/'app.inc')!=v['source_sha256']['src/'+source]:errors.append('Historical packaged source mismatch: '+folder)
    for p in pack.glob('*.h'):
        expected=v['source_sha256'].get('include/'+p.name)
        if expected and sha(p)!=expected:errors.append('Historical packaged header mismatch: '+str(p))
current=json.loads((ROOT/'Hardware_v2/validation/socket-module-study-20261006/validation.json').read_text(encoding='utf-8'))
firmware_baseline=current
new_audit=ROOT/'Hardware_v2/validation/electrical-audit-20261007/validation.json'
if new_audit.exists():
    candidate=json.loads(new_audit.read_text(encoding='utf-8'))
    if candidate.get('firmware_build_passed') and candidate.get('waveform_host_test_passed'):
        firmware_baseline=candidate
for name,expected in firmware_baseline['source_sha256'].items():
    if sha(ROOT/name)!=expected:errors.append('Current verified firmware differs: '+name)
for folder,source in [('RGBSwitchCheckMPU','power_switch_bench.cpp'),('RGBPowerCheckMPU','main.cpp')]:
    pack=ROOT/'Hardware_v2/power-switch-review/arduino'/folder
    if sha(pack/'app.inc')!=sha(ROOT/'src'/source):errors.append('Current packaged source mismatch: '+folder)
    for p in pack.glob('*.h'):
        if sha(p)!=sha(ROOT/'include'/p.name):errors.append('Current packaged header mismatch: '+str(p))

libs=0
for p in ROOT.joinpath('Hardware_v2').rglob('*lib-table'):
    for path in re.findall(r'\(uri "([^"]+)"\)',p.read_text(encoding='utf-8')):
        if '${KIPRJMOD}' not in path:continue
        dest=Path(path.replace('${KIPRJMOD}',str(p.parent)))
        if not dest.exists():errors.append('Missing KiCad local library: '+str(dest))
        libs+=1

for row in newest['files']:
    p=ROOT/row['to']
    if is_recycled(p):recycled_skipped+=1;continue
    if not p.is_file() or sha(p)!=row['sha256']:errors.append('2026-10-22 moved file differs: '+row['to'])
# Current CAD = equator-ring design (eq-ring-20261021), Fusion rgb-ph3-chain-8-eq-ring.
files=json.loads((ROOT/'Hardware_v2/CAD/eq-ring-20261021/current-files.json').read_text(encoding='utf-8'))
for row in files['files']:
    p=ROOT/'Hardware_v2/CAD'/row['path_relative_to_CAD']
    if not p.is_file() or sha(p)!=row['sha256']:errors.append('Current CAD differs: '+row['role'])
cad_readback_path=ROOT/'Hardware_v2/CAD'/files.get('readback_relative_to_CAD','socket-module-20261006/readback.json')
cad_readback=json.loads(cad_readback_path.read_text(encoding='utf-8'))
cad_version=cad_readback.get('version',cad_readback.get('saved_version'))
assert files['Fusion_version']==cad_version
assert cad_readback['status'] in ('saved_readback','saved_readback_passed')
for p in [*ROOT.joinpath('tools').glob('*.py'),*ROOT.joinpath('Hardware_v2/CAD/eq-ring-20261021').rglob('*.py')]:
    try:compile(p.read_text(encoding='utf-8-sig'),str(p),'exec')
    except SyntaxError as e:errors.append(str(e))

result={'date':files['date'],'status':'passed' if not errors else 'failed','preserved_moved_files':count,'latest_reorganization_files_verified':len(latest['files']),'reorganization_20261022_files_verified':len(newest['files']),'recycled_20261022_files':len(recycled),'checks_skipped_as_recycled':recycled_skipped,'snapshots_present':len(manifest['snapshots']),'current_markdown_files':len(md),'local_links_checked':links,'KiCad_local_libraries_checked':libs,'current_firmware_hashes_match_validation':not any('firmware' in e or 'packaged' in e for e in errors),'historical_sketches_preserved':not any('Historical' in e for e in errors),'current_CAD_hashes_checked':len(files['files']),'Fusion_saved_version':cad_version,'Fusion_readback_verified':True,'battery_control_voltage_user_reported_pass':True,'battery_all_tests_done':False,'errors':errors,'notes':notes}
(ROOT/'docs/organization-validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
raise SystemExit(1 if errors else 0)
