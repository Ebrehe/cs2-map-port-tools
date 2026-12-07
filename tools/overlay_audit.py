"""Audit info_overlays in a VMF: CS:GO clips each overlay to its 'sides' faces, the CS2 importer
writes the full uv0..uv3 quad. Reports how much of each quad is actually covered by its faces.
  overlay_audit.py MAP.vmf [OUT.vmf]   -- with OUT, overlays are trimmed/removed (see fix())."""
import re, sys

EPS = 1e-4
FACING = .9
LIFT_MARGIN = 1.0


def sub(a, b): return (a[0]-b[0], a[1]-b[1], a[2]-b[2])
def add(a, b): return (a[0]+b[0], a[1]+b[1], a[2]+b[2])
def mul(a, s): return (a[0]*s, a[1]*s, a[2]*s)
def dot(a, b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def norm(a):
    l = dot(a, a) ** .5
    return mul(a, 1/l) if l else a


def plane3(p):
    a, b, c = p
    n = norm(cross(sub(c, a), sub(b, a)))   # Hammer winding -> outward normal
    return n, dot(n, a)


def clip(poly, n, d):
    """keep the part with dot(n,p) <= d"""
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i+1) % len(poly)]
        da, db = dot(n, a)-d, dot(n, b)-d
        if da <= EPS:
            out.append(a)
        if (da < -EPS and db > EPS) or (da > EPS and db < -EPS):
            t = da/(da-db)
            out.append(add(a, mul(sub(b, a), t)))
    return out


def base_poly(n, d, size=1e5):
    p0 = mul(n, d)
    up = (0, 0, 1) if abs(n[2]) < .9 else (1, 0, 0)
    u = norm(cross(up, n)); v = cross(n, u)
    return [add(p0, add(mul(u, sx*size), mul(v, sy*size))) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def area2d(pts):
    a = 0
    for i in range(len(pts)):
        x1, y1 = pts[i]; x2, y2 = pts[(i+1) % len(pts)]
        a += x1*y2-x2*y1
    return abs(a)/2


def clip2d(poly, a, b):
    """keep left side of edge a->b (ccw clip polygon)"""
    out = []
    def side(p): return (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])
    for i in range(len(poly)):
        p, q = poly[i], poly[(i+1) % len(poly)]
        sp, sq = side(p), side(q)
        if sp >= -EPS:
            out.append(p)
        if (sp < -EPS and sq > EPS) or (sp > EPS and sq < -EPS):
            t = sp/(sp-sq)
            out.append((p[0]+(q[0]-p[0])*t, p[1]+(q[1]-p[1])*t))
    return out


def ccw(pts):
    a = 0
    for i in range(len(pts)):
        x1, y1 = pts[i]; x2, y2 = pts[(i+1) % len(pts)]
        a += x1*y2-x2*y1
    return pts if a > 0 else pts[::-1]


def vec(s): return tuple(float(x) for x in s.split())


def load(t):
    faces = {}   # side id -> (polygon, normal, material)
    for m in re.finditer(r'\n(\t*)solid\n\1\{', t):
        ind = m.group(1)
        end = t.find('\n'+ind+'}', m.end())
        b = t[m.end():end]
        sides = []
        sms = list(re.finditer(r'\n\t*side\n\t*\{\n\t*"id" "(\d+)"\n\t*"plane" "\(([^)]*)\) \(([^)]*)\) \(([^)]*)\)"(.*?)\n\t*"material" "([^"]*)"', b, re.S))
        for k, sm in enumerate(sms):
            sid = sm.group(1)
            n, d = plane3([vec(sm.group(i)) for i in (2, 3, 4)])
            nxt = sms[k+1].start() if k+1 < len(sms) else len(b)
            sb = b[sm.end():nxt]
            disp = False
            if 'dispinfo' in sb:
                # displaced vertex offsets from the base face (normal*distance + offset + elevation)
                def rows(name):
                    mm = re.search(r'\n\t*' + name + r'\n\t*\{(.*?)\}', sb, re.S)
                    return [list(map(float, r.split())) for r in re.findall(r'"row\d+" "([^"]*)"', mm.group(1))]
                NR, DR, OR = rows('normals'), rows('distances'), rows('offsets')
                el = float(re.search(r'"elevation" "([^"]*)"', sb).group(1))
                disp = []
                for r in range(len(DR)):
                    for c in range(len(DR[r])):
                        nv = NR[r][c*3:c*3+3]; ov = OR[r][c*3:c*3+3]
                        disp.append(tuple(nv[k]*DR[r][c] + ov[k] + n[k]*el for k in range(3)))
            sides.append((sid, n, d, sm.group(6), disp))
        for sid, n, d, mat, disp in sides:
            poly = base_poly(n, d)
            for sid2, n2, d2, _, _ in sides:
                if sid2 != sid:
                    poly = clip(poly, n2, d2)
                    if not poly:
                        break
            faces[sid] = (poly, n, d, mat, disp)
    return faces


def overlays(t):
    for m in re.finditer(r'\nentity\n\{\n\t"id" "(\d+)"\n\t"classname" "info_overlay"(.*?)\n\}', t, re.S):
        b = m.group(2)
        g = lambda k, b=b: re.search(r'\n\t"%s" "([^"]*)"' % k, b).group(1)
        yield m, m.group(1), g


def analyse(t, faces):
    res = []
    for m, oid, g in overlays(t):
        O = vec(g('BasisOrigin')); U = vec(g('BasisU')); V = vec(g('BasisV')); N = vec(g('BasisNormal'))
        uv = [vec(g('uv%d' % i))[:2] for i in range(4)]
        quad = ccw(uv)
        qa = area2d(quad)
        covered = []  # clipped polygons in overlay (u,v) space
        dist = None
        best = None
        covinfo = []
        lift = 0.
        depth = 0.
        front = 0.   # how far a covered flat face sticks out in front of the overlay plane
        for sid in g('sides').split():
            if sid not in faces or len(faces[sid][0]) < 3:
                continue
            poly, n, d, mat, disp = faces[sid]
            if abs(dot(n, N)) < FACING:   # tilted faces: a flat CS2 quad can't follow them
                continue
            # distance of overlay plane from the face plane (along the face normal)
            dd = abs(dot(n, O)-d)
            dist = dd if dist is None else min(dist, dd)
            p2 = ccw([(dot(sub(p, O), U), dot(sub(p, O), V)) for p in poly])
            c = quad
            for i in range(len(p2)):
                c = clip2d(c, p2[i], p2[(i+1) % len(p2)])
                if not c:
                    break
            if c and len(c) >= 3:
                covered.append(c)
                covinfo.append(((n, d), disp, dot(n, O) - d))
                if best is None or area2d(c) > best[0]:
                    best = (area2d(c), (n, d), disp)
                if disp:
                    # CS2 projects a static overlay only backwards from its plane (projectionFar):
                    # displacement surface that rises above the plane is missed
                    h = (d - dot(n, O)) * dot(n, N) + max(dot(N, v) for v in disp)
                    lift = max(lift, h)
                    depth = max(depth, -((d - dot(n, O)) * dot(n, N) + min(dot(N, v) for v in disp)))
                else:
                    # distance along -N from the overlay plane to the face, at each covered corner
                    for (u, v) in c:
                        p = add(O, add(mul(U, u), mul(V, v)))
                        depth = max(depth, (dot(n, p) - d) / dot(n, N))
                        front = max(front, -(dot(n, p) - d) / dot(n, N))
        ca = sum(area2d(c) for c in covered)
        res.append(dict(m=m, id=oid, mat=g('material'), O=O, uv=uv, quad_area=qa,
                        cover=ca/qa if qa else 0, covered=covered, covinfo=covinfo, dist=dist, g=g,
                        plane=best[1] if best else None, disp=best[2] if best else False,
                        lift=lift + LIFT_MARGIN if lift > 0 else 0., depth=depth, front=front, N=N))
    return res


def fmt(x):
    return ('%.4f' % x).rstrip('0').rstrip('.') if abs(x - round(x)) > 1e-4 else str(int(round(x)))


def set_origin(blk, O):
    for k in ('BasisOrigin', 'origin'):
        blk = re.sub(r'(\n\t"%s" )"[^"]*"' % k, lambda mm: mm.group(1) + '"%s %s %s"' % tuple(fmt(c) for c in O), blk)
    return blk


def fix(t, res, faces):
    """Shrink every overlay to the bounding box (in its own u,v plane) of what CS:GO shows on its
    faces, keeping the texture mapping; drop overlays CS:GO never shows; put floating ones on the face."""
    edits = []  # (start, end, new_text)
    stats = dict(removed=0, trimmed=0, split=0, moved=0, lifted=0, skipped=0)
    next_id = [max(int(x) for x in re.findall(r'\n\t*"id" "(\d+)"', t)) + 1]
    for r in res:
        whole = r['cover'] >= .97 and (r['dist'] is None or r['dist'] < .5)
        if whole and not r['lift']:
            continue
        m = r['m']; g = r['g']
        s, e = m.start(), m.end()
        if whole:
            edits.append((s, e, set_origin(t[s:e], add(r['O'], mul(vec(g('BasisNormal')), r['lift'])))))
            stats['lifted'] += 1
            continue
        ca = sum(area2d(c) for c in r['covered'])
        if ca < max(16.0, .02 * r['quad_area']):
            edits.append((s, e, ''))
            stats['removed'] += 1
            continue
        blk = t[s:e]
        uv = r['uv']
        Su, Eu, Sv, Ev = (float(g(k)) for k in ('StartU', 'EndU', 'StartV', 'EndV'))
        N = vec(g('BasisNormal'))
        # the quad is a parallelogram p0 + a*sa + b*sb, sa,sb in [0,1]
        # corners 0=(Su,Sv) 1=(Su,Ev) 2=(Eu,Ev) 3=(Eu,Sv): sa (0->1) runs along V, sb (0->3) along U
        p0, p1, p2, p3 = uv
        a = (p1[0]-p0[0], p1[1]-p0[1]); b = (p3[0]-p0[0], p3[1]-p0[1])
        det = a[0]*b[1]-a[1]*b[0]
        if abs(det) < 1e-6 or abs(p0[0]+a[0]+b[0]-p2[0]) > .5 or abs(p0[1]+a[1]+b[1]-p2[1]) > .5:
            stats['skipped'] += 1
            continue

        def param(p):
            dx, dy = p[0]-p0[0], p[1]-p0[1]
            return ((dx*b[1]-dy*b[0])/det, (a[0]*dy-a[1]*dx)/det)

        def bbox(polys):
            ps = [param(p) for c in polys for p in c]
            return (max(0., min(q[0] for q in ps)), min(1., max(q[0] for q in ps)),
                    max(0., min(q[1] for q in ps)), min(1., max(q[1] for q in ps)))

        def piece(blk, rect, info):
            sa0, sa1, sb0, sb1 = rect
            P = lambda sa, sb: (p0[0]+a[0]*sa+b[0]*sb, p0[1]+a[1]*sa+b[1]*sb)
            new = [P(sa0, sb0), P(sa1, sb0), P(sa1, sb1), P(sa0, sb1)]
            for i in range(4):
                blk = re.sub(r'(\n\t"uv%d" )"[^"]*"' % i, lambda mm: mm.group(1) + '"%s %s 0"' % (fmt(new[i][0]), fmt(new[i][1])), blk)
            for k, v in (('StartU', Su+(Eu-Su)*sb0), ('EndU', Su+(Eu-Su)*sb1), ('StartV', Sv+(Ev-Sv)*sa0), ('EndV', Sv+(Ev-Sv)*sa1)):
                blk = re.sub(r'(\n\t"%s" )"[^"]*"' % k, lambda mm: mm.group(1) + '"%s"' % fmt(v), blk)
            (n, d), disp, off = info
            if abs(off) >= .5 and not disp:
                # along the basis normal: u,v unchanged
                blk = set_origin(blk, sub(r['O'], mul(N, off / dot(n, N))))
                stats['moved'] += 1
            elif disp and r['lift']:
                blk = set_origin(blk, add(r['O'], mul(N, r['lift'])))
                stats['lifted'] += 1
            return blk

        groups = {}
        for c, info in zip(r['covered'], r['covinfo']):
            (n, d), disp, off = info
            key = (round(n[0], 3), round(n[1], 3), round(n[2], 3), round(d, 1))
            groups.setdefault(key, []).append((c, info))
        pieces = []
        for key, lst in groups.items():
            polys = [c for c, _ in lst]
            rect = bbox(polys)
            ra = (rect[1]-rect[0])*(rect[3]-rect[2])*abs(det)
            if ra > 0 and sum(area2d(c) for c in polys) / ra >= .85:
                # prefer a displacement face's info so the piece gets lifted above it
                pieces.append((rect, next((i for _, i in lst if i[1]), lst[0][1])))
            else:
                pieces += [(bbox([c]), info) for c, info in lst if area2d(c) >= 4]
        parts = []
        for rect, info in pieces:
            pb = piece(blk, rect, info)
            if parts:
                pb = re.sub(r'(\n\t"id" )"\d+"', lambda mm: mm.group(1) + '"%d"' % next_id[0], pb, count=1)
                next_id[0] += 1
            parts.append(pb)
        blk = ''.join(parts)
        stats['trimmed' if len(parts) == 1 else 'split'] += 1
        edits.append((s, e, blk))
    for s, e, new in sorted(edits, reverse=True):
        t = t[:s] + new + t[e:]
    return t, stats


if __name__ == '__main__':
    t = open(sys.argv[1], encoding='utf-8', errors='replace').read()
    faces = load(t)
    res = analyse(t, faces)
    if len(sys.argv) > 2:
        # overlays CS:GO also projects onto tilted faces (25..70 deg off) can't be rebuilt as one
        # flat quad: leave those as they were
        FACING = .3
        anyc = {r['id']: r['cover'] for r in analyse(t, faces)}
        FACING = .9
        tilted = [r for r in res if anyc[r['id']] - r['cover'] > .1]
        print('left alone (tilted faces):', ' '.join(r['id'] for r in tilted))
        res = [r for r in res if r not in tilted]
        t2, st = fix(t, res, faces)
        open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(t2)
        print('fix:', st)
        raise SystemExit
    bad = [r for r in res if r['cover'] < .97]
    print('overlays', len(res), 'not fully covered', len(bad))
    for r in sorted(bad, key=lambda r: r['cover']):
        print('%6s cover %.2f area %6.0f dist %s  %s  @ %s' % (r['id'], r['cover'], r['quad_area'],
              None if r['dist'] is None else round(r['dist'], 1), r['mat'], ' '.join('%g' % x for x in r['O'])))
