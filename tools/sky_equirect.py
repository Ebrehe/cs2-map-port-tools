"""Build an equirectangular (lat-long) TGA from Source 1 skybox faces.
Face axes follow the Quake/Source sky code: rt=+X, lf=-X, bk=+Y, ft=-Y, up=+Z, dn=-Z,
with in-face direction (st_to_vec) and t flipped for the image v axis.
Usage: sky_equirect.py FACE_DIR PREFIX OUT.tga [width] [yaw_offset_deg]"""
import math, struct, sys

face_dir, prefix, out = sys.argv[1], sys.argv[2], sys.argv[3]
W = int(sys.argv[4]) if len(sys.argv) > 4 else 2048
YAW = math.radians(float(sys.argv[5])) if len(sys.argv) > 5 else 0.0
H = W // 2


def load_tga(p):
    f = open(p, 'rb').read()
    idl, cmt, it = f[0], f[1], f[2]
    w, h = struct.unpack('<HH', f[12:16])
    bpp, desc = f[16], f[17]
    assert it == 2 and bpp in (24, 32), (p, it, bpp)
    s = bpp // 8
    d = f[18 + idl:18 + idl + w * h * s]
    top = bool(desc & 0x20)
    rows = []
    for y in range(h):
        sy = y if top else h - 1 - y
        r = d[sy * w * s:(sy + 1) * w * s]
        rows.append([(r[i * s + 2], r[i * s + 1], r[i * s]) for i in range(w)])  # BGR -> RGB
    return w, h, rows


# st_to_vec from Quake2/Source gl_warp: axis -> (x,y,z) built from (s, t, 1)
ST_TO_VEC = {'rt': (3, -1, 2), 'lf': (-3, 1, 2), 'bk': (1, 3, 2), 'ft': (-1, -3, 2), 'up': (-2, -1, 3), 'dn': (2, -1, -3)}
faces = {k: load_tga('%s/%s%s_color.tga' % (face_dir, prefix, k)) for k in ST_TO_VEC}


def invert(code):
    # for each stack slot (s,t,1) find which world axis and sign holds it
    inv = {}
    for j, k in enumerate(code):
        inv[abs(k) - 1] = (j, 1 if k > 0 else -1)
    return inv

INV = {k: invert(v) for k, v in ST_TO_VEC.items()}


def sample(dx, dy, dz):
    ax = max((abs(dx), 0), (abs(dy), 1), (abs(dz), 2))[1]
    d = (dx, dy, dz)
    best = None
    for name, inv in INV.items():
        j, sg = inv[2]  # slot 2 is the constant 1 -> the face's major axis
        if j == ax and (d[j] * sg) > 0:
            best = name
            break
    inv = INV[best]
    m = abs(d[ax])
    vals = []
    for slot in (0, 1):
        j, sg = inv[slot]
        vals.append(d[j] * sg / m)
    s, t = vals
    w, h, rows = faces[best]
    u = (s + 1) * 0.5 * (w - 1)
    v = (1 - (t + 1) * 0.5) * (h - 1)
    x0, y0 = int(u), int(v)
    x1, y1 = min(x0 + 1, w - 1), min(y0 + 1, h - 1)
    fx, fy = u - x0, v - y0
    c00, c10, c01, c11 = rows[y0][x0], rows[y0][x1], rows[y1][x0], rows[y1][x1]
    return tuple(int(round((c00[i] * (1 - fx) + c10[i] * fx) * (1 - fy) + (c01[i] * (1 - fx) + c11[i] * fx) * fy)) for i in range(3))


buf = bytearray()
for y in range(H):
    lat = math.pi / 2 - (y + 0.5) / H * math.pi
    cl, sl = math.cos(lat), math.sin(lat)
    for x in range(W):
        lon = math.pi - (x + 0.5) / W * 2 * math.pi + YAW  # u=0 -> +180 deg, centre -> +X
        r, g, b = sample(cl * math.cos(lon), cl * math.sin(lon), sl)
        buf += bytes((b, g, r))
hdr = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, W, H, 24, 0x20)
open(out, 'wb').write(hdr + bytes(buf))
print('wrote', out, W, H)
