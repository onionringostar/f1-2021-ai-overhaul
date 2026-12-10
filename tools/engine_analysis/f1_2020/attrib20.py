import pickle,re,collections,json
L=pickle.load(open('loaders3.pkl','rb'))
out=pickle.load(open('derefs2.pkl','rb'))
def sub(f,base): return [(k,base+o) for k,r,o in L[f]]
CAR=sub(0x1401d9970,0)+sub(0x1401d2fa0,0)+sub(0x1401d34b0,0x78)+sub(0x1401d37a0,0xa0)+sub(0x1401d3b10,0x168)+sub(0x1401d3e00,0x1a8)+sub(0x1401d40e0,0x210)+sub(0x1401da0a0,0x270)
DRV=sub(0x1401bc200,0)+sub(0x1401bc470,0x20)+sub(0x1401bd2f0,0xa0)+[(k,o) for k,r,o in L[0x140b0d150] if k.startswith('exit_')]+sub(0x1401bd7e0,0x120)+sub(0x1401bc990,0x158)+sub(0x1401bce80,0x1c8)
HV=sub(0x1401e5e80,0)
for nm,S in (('CAR',CAR),('DRV',DRV),('HV',HV)):
    offs=collections.defaultdict(list)
    for k,o in S: offs[o].append(k)
    dup={o:v for o,v in offs.items() if len(v)>1}
    print(nm,len(S),'dups',dup)
roots={'CAR':CAR,'DRV':DRV,'HV':HV}
# vote provenance
votes={}
for nm,S in roots.items():
    od={o:k for k,o in S}
    c=collections.defaultdict(set)
    for f,a,R0,D,prov,use in out:
        if D in od and prov: c[prov].add(od[D])
    best=sorted(c.items(),key=lambda x:-len(x[1]))[:8]
    print(nm,[(p,len(s)) for p,s in best])
    votes[nm]=c
pickle.dump((roots,votes),open('attrib20.pkl','wb'))
