"""DXT1/DXT5 DDS (top mip) -> RGBA PNG, no PIL.  dds2png.py IN.dds OUT.png"""
import struct, sys, zlib

src, dst = sys.argv[1:3]
d = open(src, 'rb').read()
assert d[:4] == b'DDS '
h, w = struct.unpack('<II', d[12:20])
fourcc = d[84:88]
data = d[128:]
px = bytearray(w * h * 4)


def c565(c):
    r = (c >> 11) & 31; g = (c >> 5) & 63; b = c & 31
    return [(r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)]


bs = 8 if fourcc == b'DXT1' else 16
off = 0
for by in range(0, h, 4):
    for bx in range(0, w, 4):
        blk = data[off:off + bs]; off += bs
        alpha = [255] * 16
        if fourcc == b'DXT5':
            a0, a1 = blk[0], blk[1]
            bits = int.from_bytes(blk[2:8], 'little')
            if a0 > a1:
                pal = [a0, a1] + [((6 - i) * a0 + (i + 1) * a1) // 7 for i in range(6)]
            else:
                pal = [a0, a1] + [((4 - i) * a0 + (i + 1) * a1) // 5 for i in range(4)] + [0, 255]
            alpha = [pal[(bits >> (3 * i)) & 7] for i in range(16)]
            blk = blk[8:]
        c0, c1, idx = struct.unpack('<HHI', blk)
        p0, p1 = c565(c0), c565(c1)
        if c0 > c1 or fourcc != b'DXT1':
            cols = [p0 + [255], p1 + [255], [(2 * p0[k] + p1[k]) // 3 for k in range(3)] + [255],
                    [(p0[k] + 2 * p1[k]) // 3 for k in range(3)] + [255]]
        else:
            cols = [p0 + [255], p1 + [255], [(p0[k] + p1[k]) // 2 for k in range(3)] + [255], [0, 0, 0, 0]]
        for i in range(16):
            x, y = bx + i % 4, by + i // 4
            c = cols[(idx >> (2 * i)) & 3]
            o = (y * w + x) * 4
            px[o:o + 4] = bytes([c[0], c[1], c[2], min(c[3], alpha[i])])

raw = b''.join(b'\x00' + bytes(px[y * w * 4:(y + 1) * w * 4]) for y in range(h))


def chunk(t, b):
    return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b) & 0xffffffff)


open(dst, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
                      + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))
print(src, fourcc, w, h, '->', dst)
