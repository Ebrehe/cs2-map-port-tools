"""How much each texture changed between the pakfiles of two BSPs (mean pixel difference, % of strongly changed
pixels).  Usage: texdelta.py OLD.bsp NEW.bsp materials/x.vtf ..."""
import sys,os,struct,zipfile,io
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import contextlib
with contextlib.redirect_stdout(io.StringIO()): import vtflib
def pak(fn):
    d=open(fn,'rb').read(); L=[struct.unpack('<iiii',d[8+16*i:24+16*i]) for i in range(64)]
    o,l,_,_=L[40]; return zipfile.ZipFile(io.BytesIO(d[o:o+l]))
za,zb=pak(sys.argv[1]),pak(sys.argv[2])
ia={i.filename.lower():i for i in za.infolist()}; ib={i.filename.lower():i for i in zb.infolist()}
for n in sys.argv[3:]:
    with contextlib.redirect_stdout(io.StringIO()):
        A=vtflib.decode(za.read(ia[n])); B=vtflib.decode(zb.read(ib[n]))
    a,b=A[2],B[2]; step=max(1,len(a)//4//20000)*4
    s=sum(abs(a[i]-b[i])+abs(a[i+1]-b[i+1])+abs(a[i+2]-b[i+2]) for i in range(0,len(a),step))/ (3*len(range(0,len(a),step)))
    big=sum(1 for i in range(0,len(a),step) if abs(a[i]-b[i])+abs(a[i+1]-b[i+1])+abs(a[i+2]-b[i+2])>60)/len(range(0,len(a),step))
    print("%-45s mean diff %5.1f  strongly changed %%%5.1f"%(os.path.basename(n),s,big*100))
