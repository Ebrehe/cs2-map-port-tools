"""Fix asset paths the Source 1 importer left without their folder.  Tools mode compiles such stray paths on the fly,
but the Workshop package leaves them out, so the published map dies with "attempting to render with error material".
  - env_sprite(_oriented) "model" "sprites/X.vmdl"  ->  "materials/sprites/X.vmat"   (gameplay prefab)
  - mesh mtlName without "materials/" (e.g. propper tspawn_bd: "woodsiding_ext_05.vmat") -> its real materials/ path
Usage: pathfix.py GAMEPLAY_PREFAB.vmap CONTENT_ADDON_DIR   (idempotent)"""
import os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cs2paths
BIN = cs2paths.cs2_bin('dmxconvert.exe')
prefab, addon = sys.argv[1:3]
B = chr(92)


def kv2_edit(path, fn):
    txt = path + '.kv2.txt'
    subprocess.run([BIN, '-i', path, '-o', txt, '-oe', 'keyvalues2'], check=True, capture_output=True)
    t = open(txt, encoding='utf-8').read()
    t2, n = fn(t)
    if n:
        open(txt, 'w', encoding='utf-8').write(t2)
        subprocess.run([BIN, '-i', txt, '-o', path, '-oe', 'binary'], check=True, capture_output=True)
    os.remove(txt)
    return n


# 1. sprite entities
n = kv2_edit(prefab, lambda t: re.subn(r'("model" "string" ")sprites/([^"/]+)\.vmdl"', r'\1materials/sprites/\2.vmat"', t))
print('sprite models fixed', n)

# 2. mesh material names without a folder: find the material by file name under materials/
index = {}
for r, _, fs in os.walk(os.path.join(addon, 'materials')):
    for f in fs:
        if f.endswith('.vmat'):
            rel = os.path.relpath(os.path.join(r, f), addon).replace(B, '/')
            index.setdefault(f.lower(), rel)
pat = re.compile(rb'[A-Za-z0-9_/.\-\\]+\.vmat')
total = 0
for r, _, fs in os.walk(os.path.join(addon, 'models')):
    if '_refs' not in r or 'phys' in r:
        continue
    for f in fs:
        if not f.endswith('.dmx'):
            continue
        p = os.path.join(r, f)
        names = {m.decode('latin1') for m in pat.findall(open(p, 'rb').read())}
        badn = [s for s in names if not s.replace(B, '/').lower().startswith('materials/') and s.lower() in index]
        if not badn:
            continue

        def fix(t):
            k = 0
            for s in badn:
                old = '"mtlName" "string" "%s"' % s
                k += t.count(old)
                t = t.replace(old, '"mtlName" "string" "%s"' % index[s.lower()])
            return t, k
        k = kv2_edit(p, fix)
        total += k
        print('  %s: %s -> %s' % (os.path.relpath(p, addon), badn, [index[s.lower()] for s in badn]))
print('mesh material paths fixed', total)

# 3. model skin remaps ("to" = "shopfront_sign02b.vmat") without a folder
vm = 0
for r, _, fs in os.walk(os.path.join(addon, 'models')):
    for f in fs:
        if not f.endswith('.vmdl'):
            continue
        p = os.path.join(r, f)
        t = open(p, encoding='utf-8').read()

        def rep(m):
            name = m.group(2)
            if '/' in name or name.lower() not in index:
                return m.group(0)
            return m.group(1) + index[name.lower()] + '"'
        t2, k = re.subn(r'((?:to|from) = ")([^"/]+\.vmat)"', lambda m: rep(m), t)
        if t2 != t:
            open(p, 'w', encoding='utf-8', newline='\n').write(t2)
            vm += 1
            print('  remap fixed in', os.path.relpath(p, addon))
print('model remaps fixed', vm)
