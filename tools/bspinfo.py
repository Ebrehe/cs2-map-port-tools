"""Quick summary of Source 1 BSP files: version, map revision, entity class counts, worldspawn, pakfile size, face/brush/
displacement counts.  Usage: bspinfo.py MAP.bsp [MAP2.bsp ...]"""
import struct,sys,zipfile,io,re
for fn in sys.argv[1:]:
    d=open(fn,'rb').read()
    ident,ver=struct.unpack('<4si',d[:8])
    lumps=[struct.unpack('<iiii',d[8+16*i:24+16*i]) for i in range(64)]
    rev=struct.unpack('<i',d[8+16*64:12+16*64])[0]
    print("==",fn,len(d),ident,ver,"maprev",rev)
    o,l,_,_=lumps[0]; ent=d[o:o+l].decode('latin1')
    cls=re.findall(r'"classname" "([^"]+)"',ent)
    from collections import Counter
    print(" ents",len(cls),Counter(cls).most_common(12))
    m=re.search(r'"classname" "worldspawn".*?\}',ent,re.S); print(m.group(0)[:600] if m else '')
    o,l,_,_=lumps[40]
    import os
    z=zipfile.ZipFile(io.BytesIO(d[o:o+l])); n=z.namelist()
    print(" pak files",len(n), sum(i.file_size for i in z.infolist()))
    print(" faces",lumps[7][1]//56,"brushes",lumps[18][1]//12,"disp",lumps[26][1]//176,"props-lump",lumps[35][1])
