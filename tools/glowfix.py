"""Shrink large env_particle_glow (imported CS:GO world-space glow sprites with occlusion proxies).
Also: glow01 -> particles/<PORT_TAG>/glow_static.vpcf (no view-angle roll; make it with make_glow_static.py) and
lensflare01 glints lying on the floor (z <= 10) start disabled (CS:GO's proxy fade hid them, CS2 draws a bright blob).
Usage: glowfix.py in.txt out.txt [min_scale] [scale_mul] [alpha_mul]"""
import re, sys, os
TAG = os.environ.get('PORT_TAG', 'port')
src, dst = sys.argv[1], sys.argv[2]
mn = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
sm = float(sys.argv[4]) if len(sys.argv) > 4 else 0.35
am = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
t = open(src, encoding='utf-8').read()
n = 0
def fix(m):
    global n
    b = m.group(0)
    s = float(re.search(r'"scale" "string" "([^"]*)"', b).group(1))
    if s < mn:
        return b
    a = float(re.search(r'"alphascale" "string" "([^"]*)"', b).group(1))
    n += 1
    b = re.sub(r'("scale" "string" )"[^"]*"', lambda x: x.group(1) + '"%g"' % (s * sm), b, count=1)
    b = re.sub(r'("alphascale" "string" )"[^"]*"', lambda x: x.group(1) + '"%g"' % (a * am), b, count=1)
    return b
t = re.sub(r'"classname" "string" "env_particle_glow".*?"alphascale" "string" "[^"]*"', fix, t, flags=re.S)
# optional: small lensflare glows embedded in a ceiling (skylight "stars") -> bigger and lowered out of the ceiling
# env GLOW_BOOST="x y z;x y z;..." (exact origins), GLOW_BOOST_DROP (20), GLOW_BOOST_SCALE (1.6)
BOOST = [o.strip() for o in os.environ.get('GLOW_BOOST', '').split(';') if o.strip()]
DROP = float(os.environ.get('GLOW_BOOST_DROP', '20'))
BSCALE = os.environ.get('GLOW_BOOST_SCALE', '1.6')
k = 0
def star(m):
    global k
    b = m.group(0)
    if 'lensflare01' not in b:
        return b
    o = re.search(r'"origin" "vector3" "([^"]*)"', b)
    if not o or o.group(1) not in BOOST:
        return b
    k += 1
    x, y, z = map(float, o.group(1).split())
    b = re.sub(r'("scale" "string" )"[^"]*"', lambda q: q.group(1) + '"%s"' % BSCALE, b, count=1)
    b = re.sub(r'("alphascale" "string" )"[^"]*"', lambda q: q.group(1) + '"1"', b, count=1)
    b = b.replace(o.group(0), '"origin" "vector3" "%g %g %g"' % (x, y, z - DROP))
    return b
if BOOST:
    t = re.sub(r'"classname" "string" "env_particle_glow".*?"origin" "vector3" "[^"]*"', star, t, flags=re.S)
    print('glows boosted', k)
# stock glow01.vpcf rolls the sprite by the player's view angle to the glow (CP12 dot product -> rotation curve):
# star/streak lensflares spin and flip as you walk. glow_static.vpcf is glow01 without that roll (upright, like CS:GO).
k2 = t.count('"effect_name" "string" "particles/environment/glow01.vpcf"')
t = t.replace('"effect_name" "string" "particles/environment/glow01.vpcf"', '"effect_name" "string" "particles/%s/glow_static.vpcf"' % TAG)
print('glows made static', k2)
# lensflare01 glints lying on the corridor floor (z 0-3): in CS:GO the floor occluded half of their glow proxy so they
# were barely visible; CS2 has no proxy fade and draws them as a bright blob ("light source visible") -> never start them
k3 = 0
def floorglint(m):
    global k3
    b = m.group(0)
    if 'lensflare01' not in b.lower():
        return b
    z = float(re.search(r'"origin" "vector3" "[^ ]+ [^ ]+ ([^"]+)"', b).group(1))
    if z > 10:
        return b
    k3 += 1
    return b.replace('"start_active" "string" "1"', '"start_active" "string" "0"')
t = re.sub(r'"classname" "string" "env_particle_glow".*?"origin" "vector3" "[^"]*"', floorglint, t, flags=re.S)
print('floor glints disabled', k3)
open(dst, 'w', encoding='utf-8').write(t)
print('glows shrunk', n)
