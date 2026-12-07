"""Limit how far CS2 projects each imported static overlay.
The importer gives every CMapStaticOverlay projectionFar 128 and backFacingAngle 90, so an overlay
also lands on faces up to 128 units behind it, including walls almost edge-on to it (stretched smears).
CS:GO only drew overlays on their own 'sides'. For each overlay of the VMF whose faces all face it,
set projectionFar to just reach its faces and skip near-perpendicular faces.
  overlayfar.py MAP.vmf ENV_IN.txt ENV_OUT.txt"""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlay_audit as oa

vmf, src, out = sys.argv[1:4]
t = open(vmf, encoding='utf-8').read()
faces = oa.load(t)
oa.FACING = .3
anyr = {r['id']: r for r in oa.analyse(t, faces)}
oa.FACING = .9
want = {}
for r in oa.analyse(t, faces):
    ra = anyr[r['id']]
    if ra['cover'] - r['cover'] > .1:
        # CS:GO also drew it on faces 25..72 deg off: reach those, still skip edge-on walls
        r, bfa = ra, 80.
    else:
        bfa = 75.
    if not r['covered']:
        continue
    # CS2 projects only backwards from the overlay plane: a face that leans out in front of it
    # (tilted wall band, inside corner) loses that part. Move the overlay out by that much.
    fr = r['front'] + .5 if .05 < r['front'] <= 12. else 0.
    far = max(r['depth'], 0.) + 4.0 + fr
    key = (r['mat'].lower(), tuple(round(c, 1) for c in r['O']))   # split pieces share an origin: keep the largest
    of, ob, ofr, _ = want.get(key, (0., 0., 0., None))
    want[key] = (max(far, of), max(bfa, ob), max(fr, ofr), r['N'])

# the importer sometimes shifts an overlay's origin a few units off its face: match the nearest one
bymat = {}
for (mat, o), v in want.items():
    bymat.setdefault(mat, []).append((o, v))


def lookup(mat, org):
    best = None
    for o, v in bymat.get(mat, ()):
        d = sum((a - b) ** 2 for a, b in zip(o, org))
        if d <= 16. and (best is None or d < best[0]):
            best = (d, v)
    return best and (best[1][0] + best[0] ** .5, best[1][1], best[1][2], best[1][3])   # far must also cover the shift

lines = open(src, encoding='utf-8').read().split('\n')
n = done = moved = 0
i = 0
while i < len(lines):
    if lines[i].strip() == '"CMapStaticOverlay"':
        n += 1
        j = i + 1; mat = org = None; fi = bi = None
        depth = 0
        while j < len(lines):
            s = lines[j].strip()
            if s.endswith('{'):
                depth += 1
            if s in ('{',):
                pass
            if mat is None and s.startswith('"materials/') and s.endswith('.vmat"') or (mat is None and s.startswith('"materials/') and s.endswith('.vmat",')):
                mat = s.strip('",')[len('materials/'):-len('.vmat')]
            m = re.match(r'"origin" "vector3" "([-\d.e]+) ([-\d.e]+) ([-\d.e]+)"', s)
            if m and org is None:
                org = tuple(round(float(x), 1) for x in m.groups())
                oi, ov = j, [float(x) for x in m.groups()]
            if s.startswith('"projectionFar" "float"'):
                fi = j
            if s.startswith('"backFacingAngle" "float"'):
                bi = j
            if fi is not None and bi is not None and org is not None:
                break
            j += 1
        w = lookup(mat.lower(), org) if mat and org else None
        if w and fi is not None:
            ind = lines[fi][:len(lines[fi]) - len(lines[fi].lstrip())]
            lines[fi] = ind + '"projectionFar" "float" "%g"' % w[0]
            if bi is not None:
                lines[bi] = ind + '"backFacingAngle" "float" "%g"' % w[1]
            if w[2]:
                o = [a + b * w[2] for a, b in zip(ov, w[3])]
                oind = lines[oi][:len(lines[oi]) - len(lines[oi].lstrip())]
                lines[oi] = oind + '"origin" "vector3" "%.4f %.4f %.4f"' % tuple(o)
                moved += 1
            done += 1
        i = j
    i += 1
open(out, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
print('static overlays', n, 'limited', done, 'of', len(want), 'wanted, moved out', moved)
