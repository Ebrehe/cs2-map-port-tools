"""CS:GO light -> CS2 brightness/range conversion used by lightapply.py.
Alone it prints stats: lightfix.py K stats LIGHTS.json  (list of {"src": VMF light keyvalues, "b": log2 brightness})"""
import re,json,math,sys
K=float(sys.argv[1]) if __name__=="__main__" and len(sys.argv)>1 else 1.0
MODE=sys.argv[2] if __name__=="__main__" and len(sys.argv)>2 else "stats"
def f(x,d=0.0):
    try: return float(x)
    except: return d
def convert(s):
    parts=(s.get('_light') or '255 255 255 200').split()
    I=f(parts[3],200) if len(parts)>3 else 200
    c,l,q=f(s.get('_constant_attn')),f(s.get('_linear_attn')),f(s.get('_quadratic_attn'),1)
    d50=f(s.get('_fifty_percent_distance')); z=f(s.get('_zero_percent_distance'))
    if d50>0:
        L=I/255*(d50/100)**2; rng=max(256,min(2048,5*d50))
        if z>0: rng=max(64,min(rng,z))
    elif q>0:
        L=I/255; rng=None
    elif l>0:
        L=I/255*0.5; rng=None
    else:  # constant only => linear-ish to zero%
        zz=z if z>0 else 400
        L=I/255*(zz/100)**2*0.25; rng=zz*1.1
    L*=K
    if rng is None: rng=max(256,min(2048,1000*math.sqrt(max(L,1e-4))))
    if z>0: rng=min(rng,z*1.1) if d50<=0 else rng
    return L,rng
if __name__=='__main__':
    R=json.load(open(sys.argv[3]))
    Ls=sorted(convert(r['src'])[0] for r in R)
    n=len(Ls); print('K',K,'min',round(Ls[0],3),'p25',round(Ls[n//4],3),'med',round(Ls[n//2],3),'p75',round(Ls[3*n//4],3),'max',round(Ls[-1],3))
    old=sorted(2**f(r['b']) for r in R if r['b']!='nan'); m=len(old)
    print('converter legacy: med',round(old[m//2],2),'p75',round(old[3*m//4],2))
