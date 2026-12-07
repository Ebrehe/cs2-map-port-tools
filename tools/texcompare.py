"""Render the same textures from the pakfiles of two BSPs side by side into PNGs (e.g. an old and a new release of
the map, to pick which texture version to port).  Usage: texcompare.py OLD.bsp NEW.bsp OUT_DIR materials/x.vtf ..."""
import sys,os,struct,zipfile,io
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import vtflib
def pak(fn):
    d=open(fn,'rb').read(); L=[struct.unpack('<iiii',d[8+16*i:24+16*i]) for i in range(64)]
    o,l,_,_=L[40]; return zipfile.ZipFile(io.BytesIO(d[o:o+l]))
za,zb=pak(sys.argv[1]),pak(sys.argv[2]); out=sys.argv[3]; names=sys.argv[4:]
def scale(w,h,px,W,H):
    o=bytearray(W*H*4)
    for y in range(H):
        sy=y*h//H
        for x in range(W):
            sx=x*w//W; o[(y*W+x)*4:(y*W+x)*4+4]=px[(sy*w+sx)*4:(sy*w+sx)*4+4]
    return o
def flat(px):
    # composite alpha onto checker for visibility
    o=bytearray(px); n=len(px)//4
    return o
for n in names:
    ia={i.filename.lower():i for i in za.infolist()}; ib={i.filename.lower():i for i in zb.infolist()}
    A=vtflib.decode(za.read(ia[n])); B=vtflib.decode(zb.read(ib[n]))
    H=256; Wa=max(1,A[0]*H//A[1]); Wb=max(1,B[0]*H//B[1]); gap=12; W=Wa+gap+Wb
    img=bytearray([40,40,40,255]*(W*H))
    pa=scale(*A,Wa,H); pb=scale(*B,Wb,H)
    for y in range(H):
        for x in range(Wa):
            p=pa[(y*Wa+x)*4:(y*Wa+x)*4+4]; a=p[3]/255; bg=200 if ((x//16+y//16)%2) else 150
            img[(y*W+x)*4:(y*W+x)*4+4]=bytes((int(p[0]*a+bg*(1-a)),int(p[1]*a+bg*(1-a)),int(p[2]*a+bg*(1-a)),255))
        for x in range(Wb):
            p=pb[(y*Wb+x)*4:(y*Wb+x)*4+4]; a=p[3]/255; bg=200 if ((x//16+y//16)%2) else 150; X=Wa+gap+x
            img[(y*W+X)*4:(y*W+X)*4+4]=bytes((int(p[0]*a+bg*(1-a)),int(p[1]*a+bg*(1-a)),int(p[2]*a+bg*(1-a)),255))
    fn=os.path.join(out,os.path.basename(n).replace('.vtf','')+'_ESKI_vs_YENI.png')
    vtflib.png(fn,W,H,bytes(img)); print(fn,A[:2],B[:2])
