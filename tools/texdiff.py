"""List pakfile files and world texture names that differ between two BSPs.  Usage: texdiff.py OLD.bsp NEW.bsp"""
import struct,sys,zipfile,io,re
BS=chr(92)
def load(fn):
    d=open(fn,'rb').read()
    L=[struct.unpack('<iiii',d[8+16*i:24+16*i]) for i in range(64)]
    o,l,_,_=L[40]; z=zipfile.ZipFile(io.BytesIO(d[o:o+l]))
    o,l,_,_=L[43]; names=set(x.lower().replace(BS,'/') for x in d[o:o+l].decode('latin1').split(chr(0)) if x)
    return {i.filename.lower():(i.CRC,i.file_size) for i in z.infolist()},names
(pa,na),(pb,nb)=load(sys.argv[1]),load(sys.argv[2])
common=set(pa)&set(pb)
ch=sorted(n for n in common if pa[n][0]!=pb[n][0])
gen=re.compile(r'(_-?\d+_-?\d+_-?\d+|wvt_patch|/c-?\d+_-?\d+_-?\d+|cubemapdefault)')
real=[n for n in ch if not gen.search(n)]
print("common",len(common),"changed",len(ch),"changed non-generated",len(real))
for n in real: print(" ",n,pa[n][1],'->',pb[n][1])
print("world textures only old:",sorted(na-nb))
print("world textures only new:",sorted(nb-na))
