import pickle,collections,re
from load import load
fn=load()
out=pickle.load(open('derefs2.pkl','rb'))
res=pickle.load(open('attrib21.pkl','rb'))
prov_of={(f,a):(R0,prov) for f,a,R0,D,prov,use in out}
final={}
for k,L in res.items():
    keep=[]
    for f,a,u,c in L:
        if k.startswith('DRV'):
            R0,prov=prov_of[(f,a)]
            ins=fn[f][1]
            ok=False
            for aa,m,o in ins:
                if re.search(r'\[%s \+ 0x(198|3a8)\]'%R0,o): ok=True;break
                if prov and m=='mov' and re.search(r'\+ 0x(198|3a8)\]$',o):
                    # another reg loaded from same base as R0's provenance
                    mm=re.search(r'\[(\w+)',o)
                    pm=re.search(r'\[(\w+)',prov)
                    if mm and pm and mm.group(1)==pm.group(1) and prov.split('[')[1].split(' ')[0]==mm.group(1): pass
            c='medium' if ok else 'unverified'
        keep.append((f,a,u,c))
    final[k]=keep
pickle.dump(final,open('attrib24.pkl','wb'))
cnt=collections.Counter()
for k,L in final.items():
    g=k.split(':')[0]
    if any(c in('high','medium') for f,a,u,c in L): cnt[g+'_ok']+=1
    else: cnt[g+'_unv']+=1
print(cnt)
for k,L in sorted(final.items()):
    if k.startswith('DRV'): print(k,[(hex(f),c) for f,a,u,c in L][:3])
