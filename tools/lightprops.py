"""Stop baked shadows from static props that enclose a light (lamp shades, barred windows, arches with grates).
CS:GO's VRAD tested static prop shadows against coarse collision models, so a light placed inside a lamp or
between window bars still lit the room; CS2 bakes shadows from the render mesh, and a bar 1-2 units in front of
the light blocks a large part of it.  A prop gets disableshadows 1 when a light lies inside its model bounds.
A thin prop (bars, grates) also counts when the light is within 10 units of it; big structures are skipped.
Usage: lightprops.py vmf env_in.txt env_out.txt S1_GAME_DIR [margin] [maxsize]
  S1_GAME_DIR: Source 1 game folder holding models/*.mdl (e.g. an extracted csgo/ folder)
  env LIGHTPROPS_SKIP: regex of model paths never touched (default: awning|stairs)"""
import re, sys, math, struct, os

vmf, src, dst = sys.argv[1:4]
MDL = sys.argv[4].replace(chr(92), '/').rstrip('/') + '/'
MARGIN = float(sys.argv[5]) if len(sys.argv) > 5 else 2.0
MAXSIZE = float(sys.argv[6]) if len(sys.argv) > 6 else 200.0  # skip big structures (vault ceilings, arches: their shadows matter)
THIN, THINMARGIN = 12.0, 10.0  # bars/grates/strips: a light just behind one is shaded by it
SKIP = re.compile(os.environ.get('LIGHTPROPS_SKIP', r'awning|stairs'))


v = open(vmf, encoding='latin1').read()
lights = []
for m in re.finditer(r'"classname" "(light|light_spot)"', v):
    s = v.rfind('entity', 0, m.start()); e = v.find('\n}', m.start())
    kv = dict(re.findall(r'"([^"]+)" "([^"]*)"', v[s:e]))
    lights.append(tuple(map(float, kv['origin'].split())))

bounds = {}


def mdl_bounds(model):
    if model in bounds:
        return bounds[model]
    p = MDL + model[:-5] + '.mdl' if model.endswith('.vmdl') else MDL + model
    b = None
    try:
        h = open(p, 'rb').read(152)
        hull = struct.unpack('<6f', h[104:128]); view = struct.unpack('<6f', h[128:152])
        b = view if any(abs(x) > 0 for x in view) else hull
    except OSError:
        pass
    bounds[model] = b
    return b


def axes(p, y, r):
    p, y, r = map(math.radians, (p, y, r))
    sp, cp, sy, cy, sr, cr = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    fwd = (cp * cy, cp * sy, -sp)
    right = (-sr * sp * cy + cr * sy, -sr * sp * sy - cr * cy, -sr * cp)
    up = (cr * sp * cy + sr * sy, cr * sp * sy - sr * cy, cr * cp)
    return fwd, tuple(-x for x in right), up


t = open(src, encoding='utf-8').read()
out = []; pos = 0; hits = []
for m in re.finditer(r'"classname" "string" "prop_static"', t):
    s = m.start(); e = t.find('}', s); seg = t[s:e]
    ds = re.search(r'"disableshadows" "string" "([^"]*)"', seg)
    if not ds or ds.group(1) not in ('0', ''):
        continue
    model = re.search(r'"model" "string" "([^"]*)"', seg).group(1)
    b = mdl_bounds(model)
    if not b:
        continue
    tail = t[e:e + 3000]
    o = tuple(map(float, re.search(r'"origin" "vector3" "([^"]+)"', tail).group(1).split()))
    a = tuple(map(float, re.search(r'"angles" "qangle" "([^"]+)"', tail).group(1).split()))
    sc = tuple(map(float, re.search(r'"scales" "vector3" "([^"]+)"', tail).group(1).split()))
    ext = [(b[i + 3] - b[i]) * sc[i] for i in range(3)]
    if max(ext) > MAXSIZE or SKIP.search(model):
        continue
    mg = THINMARGIN if min(ext) <= THIN else MARGIN
    lo = [b[i] * sc[i] - mg for i in range(3)]; hi = [b[i + 3] * sc[i] + mg for i in range(3)]
    rad = math.dist(lo, hi) / 2 + 1
    ax = axes(*a)
    inside = []
    for L in lights:
        d = [L[i] - o[i] for i in range(3)]
        if sum(x * x for x in d) > (rad + math.dist((0, 0, 0), [(lo[i] + hi[i]) / 2 for i in range(3)])) ** 2:
            continue
        loc = [sum(d[i] * ax[k][i] for i in range(3)) for k in range(3)]
        if all(lo[k] <= loc[k] <= hi[k] for k in range(3)):
            inside.append(L)
    if inside:
        hits.append((model, o, inside))
        out.append(t[pos:s]); out.append(seg.replace(ds.group(0), '"disableshadows" "string" "1"')); pos = e
out.append(t[pos:])
open(dst, 'w', encoding='utf-8').write(''.join(out))
for h in hits:
    print(' ', h[0], h[1], 'lights', h[2])
print('props around lights: shadows off', len(hits))
