"""Make a CS:GO radar's dark background transparent for CS2 (CS2 draws the whole square, so an opaque
background shows the image's corners in the round minimap).  radaralpha.py IN.png OUT.png [LO HI]
Pixels with luminance <= LO become transparent, >= HI stay opaque, linear in between (soft edges).
Reads/writes 8-bit RGBA PNG, no PIL."""
import struct, sys, zlib

src, dst = sys.argv[1:3]
LO = float(sys.argv[3]) if len(sys.argv) > 3 else 34.
HI = float(sys.argv[4]) if len(sys.argv) > 4 else 60.

d = open(src, 'rb').read()
assert d[:8] == b'\x89PNG\r\n\x1a\n'
w, h, depth, ctype = struct.unpack('>IIBB', d[16:26])
assert depth == 8 and ctype == 6, 'needs 8-bit RGBA'
idat = b''
i = 8
while i < len(d):
    n = struct.unpack('>I', d[i:i + 4])[0]
    if d[i + 4:i + 8] == b'IDAT':
        idat += d[i + 8:i + 8 + n]
    i += 12 + n
raw = bytearray(zlib.decompress(idat))
st = w * 4 + 1

# undo PNG row filters
prev = bytearray(w * 4)
rows = []
for y in range(h):
    f = raw[y * st]
    r = bytearray(raw[y * st + 1:(y + 1) * st])
    for x in range(len(r)):
        a = r[x - 4] if x >= 4 else 0
        b = prev[x]
        c = prev[x - 4] if x >= 4 else 0
        if f == 1: r[x] = (r[x] + a) & 255
        elif f == 2: r[x] = (r[x] + b) & 255
        elif f == 3: r[x] = (r[x] + (a + b) // 2) & 255
        elif f == 4:
            p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
            r[x] = (r[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
    rows.append(r)
    prev = r

clear = 0
for r in rows:
    for x in range(0, len(r), 4):
        lum = (r[x] + r[x + 1] + r[x + 2]) / 3.
        a = 0. if lum <= LO else 1. if lum >= HI else (lum - LO) / (HI - LO)
        r[x + 3] = min(r[x + 3], int(round(a * 255)))
        clear += r[x + 3] == 0


def chunk(t, b):
    return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b) & 0xffffffff)


out = b''.join(b'\x00' + bytes(r) for r in rows)
open(dst, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
                      + chunk(b'IDAT', zlib.compress(out, 9)) + chunk(b'IEND', b''))
print(dst, w, h, 'transparent %.1f%%' % (100. * clear / (w * h)))
