"""Paint CS2 foliage vertex-animation masks into imported CS:GO tree meshes.
csgo_foliage (F_VERTEX_ANIMATION) reads the sway weight from vertex color red and leaf flutter from blue (Valve's
trees have them painted; the Source 1 import has no vertex colors, so nothing moved).  CS:GO's $treeSway derived
the weight from height/radius instead; this bakes the same thing into color$0:
  red  = height factor (from $treeSwayStartHeight*Height to Height) x (0.35 + 0.65 * radius factor)
  blue = leaves only (alpha-tested material): 0.4 + 0.6 * max(height, radius factor)
Usage: treepaint.py MESH.dmx HEIGHT START_HEIGHT RADIUS START_RADIUS   (binary dmx, edited in place; idempotent)"""
import os, re, subprocess, sys
dmx = sys.argv[1]
H, SH, R, SR = map(float, sys.argv[2:6])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cs2paths
BIN = cs2paths.cs2_bin('dmxconvert.exe')
txt = dmx + '.kv2.txt'
subprocess.run([BIN, '-i', dmx, '-o', txt, '-oe', 'keyvalues2'], check=True, capture_output=True)
t = open(txt, encoding='utf-8').read()
if '"color$0"' in t:
    print('already painted', os.path.basename(dmx)); os.remove(txt); sys.exit()
sat = lambda x: max(0.0, min(1.0, x))
out = []; pos = 0; n = 0
for m in re.finditer(r'"DmeVertexData"\s*\{', t):
    s = m.start()
    e = t.find('\n}', s)
    blk = t[s:e]
    # the material of the mesh that owns this vertex data: the last mtlName before it
    mtl = re.findall(r'"mtlName" "string" "([^"]*)"', t[:s])[-1].lower()
    leaves = 'branches' in mtl or 'leaves' in mtl or 'farm' in mtl
    P = [tuple(map(float, x.split())) for x in re.findall(r'"([^"]+)"', re.search(r'"position\$0" "vector3_array"\s*\[(.*?)\]', blk, re.S).group(1))]
    pidx = re.search(r'"position\$0Indices" "int_array"\s*\[(.*?)\]', blk, re.S).group(1)
    cols = []
    for x, y, z in P:
        hf = sat((z - SH * H) / max((1 - SH) * H, 1))
        rf = sat(((x * x + y * y) ** .5 - SR * R) / max((1 - SR) * R, 1))
        red = hf * (0.35 + 0.65 * rf)
        blue = (0.4 + 0.6 * max(hf, rf)) if leaves else 0.0
        cols.append('\t\t"%.4f 0 %.4f 1"' % (red, blue))
    add = '\t"color$0" "vector4_array" \n\t[\n' + ',\n'.join(cols) + '\n\t]\n\t"color$0Indices" "int_array" \n\t[' + pidx + ']\n'
    blk = blk.replace('\t\t"tangent$0"\n\t]', '\t\t"tangent$0",\n\t\t"color$0"\n\t]', 1)
    out.append(t[pos:s]); out.append(blk + '\n' + add.rstrip('\n')); pos = e
    n += 1
    print('  %s: %d verts, leaves=%s, mean red %.2f' % (mtl[mtl.rfind(chr(92)) + 1:], len(P), leaves, sum(float(c.split('"')[1].split()[0]) for c in cols) / len(cols)))
out.append(t[pos:])
open(txt, 'w', encoding='utf-8').write(''.join(out))
if not os.path.exists(dmx + '.orig'):
    os.replace(dmx, dmx + '.orig')
subprocess.run([BIN, '-i', txt, '-o', dmx, '-oe', 'binary'], check=True, capture_output=True)
os.remove(txt)
print('painted', n, 'vertex data blocks in', os.path.basename(dmx))
