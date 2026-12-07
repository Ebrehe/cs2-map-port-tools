"""Check that every resource the compiled map needs exists in the base game or in the addon's packed folders.
Walks external references (RERL) from maps/*.vpk recursively through the addon's compiled files, plus asset paths
named in the entity lumps.  Anything not found would be missing from the Workshop item.
Usage: refcheck.py ADDON_GAME_DIR BASE_LIST.txt [BASE_LIST2.txt ...]
Base lists: one game file path per line, e.g. the first column of
`Source2Viewer-CLI -i game/csgo/pak01_dir.vpk -l` (and game/core/pak01_dir.vpk)."""
import os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cs2paths
V = cs2paths.s2v_cli()
addon = sys.argv[1]
base = set()
for f in sys.argv[2:]:
    base.update(x.strip().lower() for x in open(f, encoding='utf-8', errors='replace'))
B = chr(92)
PACKED = ('maps/', 'materials/', 'models/', 'particles/', 'panorama/', 'resource/', 'sounds/', 'soundevents/', 'scripts/', 'lighting/', 'cfg/')
local = {}
for r, ds, fs in os.walk(addon):
    ds[:] = [d for d in ds if not d.startswith('_')]
    for f in fs:
        rel = os.path.relpath(os.path.join(r, f), addon).replace(B, '/').lower()
        local[rel] = os.path.join(r, f)
MAPS = sorted(k for k in local if k.startswith('maps/') and k.endswith('.vpk') and k.count('/') == 1)
# files inside the compiled map packages are present too
for v in MAPS:
    out = subprocess.run([V, '-i', local[v], '-l'], capture_output=True, text=True, errors='replace').stdout
    for line in out.splitlines():
        if line.strip():
            local.setdefault(line.split()[0].lower(), None)
REF = re.compile(r'^\s*[0-9A-F]{16}\s+(\S+)\s*$', re.M)


def refs_of(path):
    out = subprocess.run([V, '-i', path, '-b', 'RERL'], capture_output=True, text=True, errors='replace').stdout
    return [m.lower() for m in REF.findall(out)]


todo = []
for v in MAPS:
    todo += refs_of(local[v])
# asset paths in the entity lumps
ents = os.path.join(os.environ.get('TEMP', '.'), 'refcheck_ents')
for v in MAPS:
    subprocess.run([V, '-i', local[v], '-f', '*/entities/*', '-d', '-o', ents, '-q'], capture_output=True)
for r, _, fs in os.walk(ents):
    for f in fs:
        t = open(os.path.join(r, f), encoding='utf-8', errors='replace').read()
        todo += [m.lower().replace(B, '/') for m in re.findall(r'"([\w/\\.\-]+\.(?:vmat|vmdl|vpcf|vtex|vsnd|vdata))"', t)]
seen, missing, notpacked = set(), {}, set()
while todo:
    ref = todo.pop()
    if ref in seen:
        continue
    seen.add(ref)
    c = ref + '_c'
    if c in base or ref in base:
        continue
    if c in local:
        if not c.startswith(PACKED):
            notpacked.add(c)
        if local[c]:
            todo += refs_of(local[c])
        continue
    missing.setdefault(ref, 0)
    missing[ref] += 1
print('references checked', len(seen))
print('MISSING', len(missing))
for m in sorted(missing):
    print('  ', m)
print('OUTSIDE PACKED FOLDERS', len(notpacked))
for m in sorted(notpacked):
    print('  ', m)
