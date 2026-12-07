"""Fill in the offsets / offset_normals / triangle_tags blocks some VMF displacements lack (Hammer++ and old
compilers leave them out; source1import fails or drops the displacement).  Edits in place, keeps MAP.vmf.bak_disp.
Usage: fix_disp.py MAP.vmf"""
import re, sys, shutil

src = sys.argv[1]
shutil.copyfile(src, src + ".bak_disp")
t = open(src, encoding="latin1").read()

def block(name, rows, ind):
    s = ind + name + "\n" + ind + "{\n"
    for i, r in enumerate(rows):
        s += ind + '\t"row%d" "%s"\n' % (i, r)
    return s + ind + "}\n"

count = 0
def fix(m):
    global count
    body = m.group(0)
    power = int(re.search(r'"power" "(\d+)"', body).group(1))
    n = (1 << power) + 1
    tris = 1 << power
    ind = "\t\t\t\t"
    add = ""
    if re.search(r"\n\t\t\t\toffsets\s*\n", body) is None:
        add += block("offsets", [" ".join(["0 0 0"] * n)] * n, ind)
    if re.search(r"\n\t\t\t\toffset_normals\s*\n", body) is None:
        add += block("offset_normals", [" ".join(["0 0 1"] * n)] * n, ind)
    # fill empty triangle_tags
    body = re.sub(r"(\n\t\t\t\ttriangle_tags\s*\n\t\t\t\t\{\s*\n)(\t\t\t\t\})",
                  lambda mm: mm.group(1) + "".join(ind + '\t"row%d" "%s"\n' % (i, " ".join(["9"] * (tris * 2))) for i in range(tris)) + mm.group(2),
                  body)
    body = re.sub(r"(\n)(\t\t\t\tdistances\s*\n)", lambda mm: mm.group(1) + add + mm.group(2), body, count=1)
    count += 1
    return body

t = re.sub(r"dispinfo\s*\{.*?\n\t\t\t\}", fix, t, flags=re.S)
open(src, "w", encoding="latin1").write(t)
print("patched", count)
