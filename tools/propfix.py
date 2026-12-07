import re,sys
# usage: propfix.py src out bake_regex [probe_regex]
# bake_regex: prop_static -> baketoworld 1 ; probe_regex: prop_static -> bakelighting 0 (lightprobed) + baketoworld 1
src,out=sys.argv[1],sys.argv[2]; pat=re.compile(sys.argv[3]); ppat=re.compile(sys.argv[4]) if len(sys.argv)>4 else None
t=open(src,encoding='utf-8',errors='replace').read()
res=[];pos=0;n=0;np=0
for m in re.finditer(r'"classname" "string" "prop_static"',t):
    s=m.start(); e=t.find('}',s); seg=t[s:e]
    mm=re.search(r'"model" "string" "([^"]*)"',seg)
    if not mm: continue
    seg2=seg
    if pat.search(mm.group(1)) or (ppat and ppat.search(mm.group(1))):
        seg2=re.sub(r'"baketoworld" "string" "[^"]*"','"baketoworld" "string" "1"',seg2); n+=1
    if ppat and ppat.search(mm.group(1)):
        seg2,k=re.subn(r'"bakelighting" "string" "[^"]*"','"bakelighting" "string" "0"',seg2); assert k==1; np+=1
    if seg2!=seg:
        res.append(t[pos:s]); res.append(seg2); pos=e
res.append(t[pos:]); open(out,'w',encoding='utf-8').write(''.join(res)); print('props baked to world',n,'lightprobed',np)
