"""Convert imported CS2 lights (light_omni2 / light_barn) to a brightness matching their CS:GO source light
(lightfix.convert: _light intensity, _fifty_percent / _zero_percent distances, attenuation).  Each CS2 light takes
the nearest light / light_spot of the VMF as its source.
Usage: lightapply.py VMF K CAP ENV_IN.txt ENV_OUT.txt [LUMS=1]
  K: global multiplier, CAP: max brightness (spots: 1.5x CAP), LUMS: lumens scale.  Env SPOT_MUL (0.75) scales spots."""
import re,json,math,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import lightfix
VMF=sys.argv[1]; K=float(sys.argv[2]); CAP=float(sys.argv[3]); src_txt=sys.argv[4]; out_txt=sys.argv[5]; LUMS=float(sys.argv[6]) if len(sys.argv)>6 else 1.0
lightfix.K=K
vmf=open(VMF,encoding='latin1').read()
vl=[]
for m in re.finditer(r'"classname" "(light|light_spot)"',vmf):
    s=vmf.rfind('entity',0,m.start()); e=vmf.find('\n}',m.start())
    kv=dict(re.findall(r'"([^"]+)" "([^"]*)"',vmf[s:e])); kv['_o']=tuple(float(x) for x in kv['origin'].split()); vl.append(kv)
t=open(src_txt,encoding='utf-8',errors='replace').read()
out=[];pos=0;n=0;log=[]
for m in re.finditer(r'"classname" "string" "(light_omni2|light_barn)"',t):
    i=m.start(); s=t.rfind('"entity_properties"',0,i); e=t.find('}',i)
    org=tuple(float(x) for x in re.search(r'"origin" "vector3" "([^"]+)"',t[i:]).group(1).split())
    src=min(vl,key=lambda q:sum((q['_o'][j]-org[j])**2 for j in range(3)))
    L,rng=lightfix.convert(src)
    SPOT=os.environ.get('SPOT_MUL'); SPOT=float(SPOT) if SPOT else 0.75
    if src.get('classname')=='light_spot':
        L*=SPOT; L=min(L,CAP*1.5)
    else:
        L=min(L,CAP)
    L=max(L,0.01)
    blk=t[s:e]
    kv0=dict(re.findall(r'"([a-z_0-9]+)" "string" "([^"]*)"',blk))
    try:
        r=float(kv0['brightness_lumens'])/float(kv0['brightness_legacy'])
        if not (r==r) or r<=0 or r>5000: raise ValueError
    except Exception:
        r=1000.0 if m.group(1)=='light_omni2' else 424.0
    LUM=L*r*LUMS
    blk=re.sub(r'("brightness_lumens" "string" )"[^"]*"',lambda mm:mm.group(1)+'"%.1f"'%LUM,blk)
    blk=re.sub(r'("brightness_units" "string" )"[^"]*"',lambda mm:mm.group(1)+'"1"',blk)
    blk=re.sub(r'("brightness" "string" )"[^"]*"',lambda mm:mm.group(1)+'"%.4f"'%math.log2(L),blk)
    blk=re.sub(r'("brightness_legacy" "string" )"[^"]*"',lambda mm:mm.group(1)+'"%.4f"'%L,blk)
    blk=re.sub(r'("range" "string" )"[^"]*"',lambda mm:mm.group(1)+'"%.1f"'%rng,blk)
    out.append(t[pos:s]); out.append(blk); pos=e; n+=1; log.append((m.group(1),org,src.get('_light'),round(L,3),round(rng),round(LUM),round(r)))
out.append(t[pos:])
open(out_txt,'w',encoding='utf-8').write(''.join(out))
print('lights patched',n)
import statistics as st
print('lumens median',st.median(x[5] for x in log),'max',max(x[5] for x in log),'ratios',sorted(set(x[6] for x in log))[:6],sorted(set(x[6] for x in log))[-4:])
