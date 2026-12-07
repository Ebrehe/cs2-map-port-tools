"""Near-field correction for CS:GO lights with _fifty_percent_distance.
VRAD falls off as 1/(1+(d/d50)^2) (flat near the light); CS2 lights fall off as 1/d^2.  lightfix.convert matches
the far field (L ~ I*d50^2), so surfaces close to a light come out several times too bright in CS2 (a corridor
light 64 units above the floor lit the floor and walls ~2-4x).  For each light, cast rays against the map brushes
and scale it by  F = sum E_csgo(d) / sum E_cs2(d)  over the hit distances: the light then delivers to its own
surroundings the light it delivered in CS:GO.
Usage: nearfix.py vmf env_in.txt env_out.txt [min_factor] [rays]"""
import re, sys, math
import numpy as np

vmf, src, dst = sys.argv[1:4]
FMIN = float(sys.argv[4]) if len(sys.argv) > 4 else 0.2
NR = int(sys.argv[5]) if len(sys.argv) > 5 else 256
NONBLOCK = re.compile(r'tools/tools(clip|playerclip|npcclip|trigger|skip|hint|areaportal|occluder|invisible|fog|ladder|blockbullets|blocklos|black)', re.I)

v = open(vmf, encoding='latin1').read()


def blocks(text, key, start=0, end=None):
    end = len(text) if end is None else end
    for m in re.finditer(r'\n\s*' + key + r'\s*\n\s*\{', text[start:end]):
        i = start + m.end() - 1; d = 0; j = i
        while True:
            c = text[j]
            if c == '{': d += 1
            elif c == '}':
                d -= 1
                if d == 0: break
            j += 1
        yield i, text[i:j + 1]


# solids of the world and func_detail only (the geometry that casts baked shadows)
spans = []
for i, b in blocks(v, 'world'):
    spans.append((i, i + len(b)))
for i, b in blocks(v, 'entity'):
    if '"classname" "func_detail"' in b[:200]:
        spans.append((i, i + len(b)))
S_lo, S_hi, S_n, S_d = [], [], [], []
for a, z in spans:
    for _, b in blocks(v, 'solid', a, z):
        sides = re.findall(r'"plane" "\(([^)]*)\) \(([^)]*)\) \(([^)]*)\)"[^}]*?"material" "([^"]*)"', b)
        if not sides or all(NONBLOCK.search(s[3]) for s in sides):
            continue
        P = np.array([[list(map(float, x.split())) for x in s[:3]] for s in sides])
        n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        ln = np.linalg.norm(n, axis=1)
        keep = ln > 0
        n = n[keep] / ln[keep, None]; P = P[keep]
        d = (n * P[:, 0]).sum(1)
        cen = P.reshape(-1, 3).mean(0)
        flip = (n @ cen - d) > 0
        n[flip] *= -1; d[flip] *= -1
        pts = P.reshape(-1, 3)
        S_lo.append(pts.min(0)); S_hi.append(pts.max(0)); S_n.append(n); S_d.append(d)
S_lo = np.array(S_lo); S_hi = np.array(S_hi)
print('solids', len(S_n))

# ray directions (Fibonacci sphere)
k = np.arange(NR) + .5
phi = np.arccos(1 - 2 * k / NR); th = np.pi * (1 + 5 ** .5) * k
DIR = np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], 1)


def hit_dist(o, R):
    cand = np.where(np.all(S_lo <= o + R, 1) & np.all(S_hi >= o - R, 1))[0]
    best = np.full(NR, np.inf)
    for c in cand:
        n, d = S_n[c], S_d[c]
        dn = DIR @ n.T                      # rays x planes
        no = n @ o - d                      # planes (>0 outside)
        with np.errstate(divide='ignore', invalid='ignore'):
            t = -no / dn
        enter = np.where(dn < 0, t, -np.inf).max(1)
        exitt = np.where(dn > 0, t, np.inf).min(1)
        par_out = ((np.abs(dn) < 1e-9) & (no > 0)).any(1)
        ok = (enter <= exitt) & (exitt > 0) & ~par_out
        tt = np.where(enter > 0, enter, 0.)  # light inside a solid: hit at 0
        best = np.where(ok & (tt < best), tt, best)
    return best


lights = []
for m in re.finditer(r'"classname" "(light|light_spot)"', v):
    s = v.rfind('entity', 0, m.start()); e = v.find('\n}', m.start())
    kv = dict(re.findall(r'"([^"]+)" "([^"]*)"', v[s:e]))
    kv['_o'] = np.array(list(map(float, kv['origin'].split())))
    lights.append(kv)

t = open(src, encoding='utf-8').read()
out = []; pos = 0; fs = []
for m in re.finditer(r'"classname" "string" "(light_omni2|light_barn)"', t):
    i = m.start(); s = t.rfind('"entity_properties"', 0, i); e = t.find('}', i)
    org = np.array(list(map(float, re.search(r'"origin" "vector3" "([^"]+)"', t[i:]).group(1).split())))
    srcl = min(lights, key=lambda q: ((q['_o'] - org) ** 2).sum())
    try:
        d50 = float(srcl.get('_fifty_percent_distance') or 0)
    except ValueError:
        d50 = 0
    if srcl.get('classname') != 'light' or d50 <= 0:
        continue
    dist = hit_dist(srcl['_o'], 6 * d50)
    dist = np.maximum(dist, 1.0)
    hit = np.isfinite(dist)
    if not hit.any():
        continue
    dd = dist[hit] / d50
    F = float((1 / (1 + dd ** 2)).sum() / (1 / dd ** 2).sum())
    F = max(F, FMIN)
    blk = t[s:e]
    L = float(re.search(r'"brightness_legacy" "string" "([^"]*)"', blk).group(1)) * F
    lm = float(re.search(r'"brightness_lumens" "string" "([^"]*)"', blk).group(1)) * F
    blk = re.sub(r'("brightness" "string" )"[^"]*"', lambda x: x.group(1) + '"%.4f"' % math.log2(max(L, 1e-4)), blk)
    blk = re.sub(r'("brightness_legacy" "string" )"[^"]*"', lambda x: x.group(1) + '"%.4f"' % L, blk)
    blk = re.sub(r'("brightness_lumens" "string" )"[^"]*"', lambda x: x.group(1) + '"%.1f"' % lm, blk)
    out.append(t[pos:s]); out.append(blk); pos = e
    fs.append((F, tuple(srcl['_o']), d50, round(float(np.median(dist[hit])))))
out.append(t[pos:])
open(dst, 'w', encoding='utf-8').write(''.join(out))
for x in fs:
    if np.linalg.norm(np.array(x[1]) - np.array((4512, 600, 64))) < 400:
        print('  F %.2f' % x[0], x[1], 'd50', x[2], 'median hit', x[3])
F = sorted(x[0] for x in fs)
print('near-field corrected', len(fs), 'F min %.2f p25 %.2f med %.2f p75 %.2f max %.2f' % (F[0], F[len(F) // 4], F[len(F) // 2], F[3 * len(F) // 4], F[-1]))
