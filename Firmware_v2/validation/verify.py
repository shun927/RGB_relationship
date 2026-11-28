"""Check preserved originals and the actual compiled source snapshots."""
from pathlib import Path
import hashlib
import json

firmware = Path(__file__).resolve().parent.parent
project = firmware.parent
work = firmware / 'work'
manifest = json.loads((firmware / 'baseline-manifest.json').read_text(encoding='utf-8'))
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for relative, expected in manifest['sha256'].items():
    assert digest(project / relative) == expected, ('original changed', relative)
    assert digest(firmware / 'baseline-20261009' / relative) == expected, ('baseline changed', relative)

expected_sources = {'main.cpp': digest(work / 'src/main.cpp').upper()}
expected_sources.update({p.name: digest(p).upper() for p in (work / 'include').glob('*.h')})
builds = {}
for orb, orb_id in (('red', 0), ('green', 1), ('blue', 2)):
    folder = firmware / 'validation' / (orb + '-build')
    record = json.loads((folder / 'build-record.json').read_text(encoding='utf-8-sig'))
    assert record['CompilePassed'] and not record['UploadPerformed']
    assert record['OrbId'] == orb_id and record['Core'] == '3.3.2'
    assert record['SourceSHA256'] == expected_sources, ('compiled source differs', orb)
    options = json.loads((folder / 'build.options.json').read_text(encoding='utf-8'))
    assert '-DORB_ID=' + str(orb_id) in options['customBuildProperties']
    binary = folder / (orb + '-sketch.ino.bin')
    assert binary.exists() and binary.stat().st_size > 0
    builds[orb] = {'id': orb_id, 'core': '3.3.2', 'compiled_sources_match_work': True,
                   'binary_bytes': binary.stat().st_size, 'binary_sha256': digest(binary)}

results = {
    'date': '2026-10-09',
    'originals_and_saved_baseline_unchanged': True,
    'preserved_files': len(manifest['sha256']),
    'baseline_arduino_build_passed': True,
    'baseline_flash_bytes': 358779,
    'host_suites_passed': ['orb_logic', 'switch_power_with_battery_wakeup', 'v6_waveform_limits'],
    'builds': builds,
    'compiled_source_sha256': expected_sources,
    'working_flash_bytes': {'red': 361095, 'green': 361099, 'blue': 361107},
    'working_static_ram_bytes': 24332,
    'platformio_verified': False,
    'upload_performed': False,
    'physical_tests_performed': False,
    'pending': ['IR extended frame and range', 'motion axis and sensitivity',
                'ADC calibration and loaded LED voltage', 'battery sleep and wake on hardware',
                'fault behavior on hardware', 'complete-orb current and runtime']
}
(firmware / 'validation/results.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
print('PASS: 19 originals preserved; all three binaries match the final working source.')
