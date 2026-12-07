"""List or extract files from a Source 1 VPK (v1/v2) without other tools.
Usage: vpk_tool.py pak01_dir.vpk OUT_DIR prefix1,prefix2   (OUT_DIR "-" only lists)"""
import struct, sys, os

def read_cstr(f):
    b = bytearray()
    while True:
        c = f.read(1)
        if c == b"\x00" or not c:
            return b.decode("utf-8", "replace")
        b += c

def main(dir_vpk, out_dir, prefixes):
    base = dir_vpk[: -len("_dir.vpk")]
    with open(dir_vpk, "rb") as f:
        sig, ver, tree_size = struct.unpack("<III", f.read(12))
        assert sig == 0x55AA1234, hex(sig)
        if ver == 2:
            f.read(16)
            header = 28
        else:
            header = 12
        print("VPK version", ver, "tree", tree_size)
        entries = []
        while True:
            ext = read_cstr(f)
            if not ext:
                break
            while True:
                path = read_cstr(f)
                if not path:
                    break
                while True:
                    name = read_cstr(f)
                    if not name:
                        break
                    crc, preload, arch, off, length, term = struct.unpack("<IHHIIH", f.read(18))
                    pre = f.read(preload)
                    full = (name + "." + ext) if path.strip() == "" else (path + "/" + name + "." + ext)
                    entries.append((full.lower(), arch, off, length, pre))
        data_start = header + tree_size
    n = 0
    handles = {}
    if out_dir == "-":
        [print(e[0], e[3]) for e in entries if any(e[0].startswith(p) for p in prefixes)]; return
    for full, arch, off, length, pre in entries:
        if not any(full.startswith(p) for p in prefixes):
            continue
        dst = os.path.join(out_dir, full.replace("/", os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as o:
            o.write(pre)
            if length:
                if arch == 0x7FFF:
                    fn = dir_vpk
                    pos = data_start + off
                else:
                    fn = "%s_%03d.vpk" % (base, arch)
                    pos = off
                h = handles.get(fn)
                if h is None:
                    h = handles[fn] = open(fn, "rb")
                h.seek(pos)
                o.write(h.read(length))
        n += 1
    for h in handles.values():
        h.close()
    print("extracted", n, "of", len(entries))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3].split(","))
