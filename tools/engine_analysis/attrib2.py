import pickle,collections,re
out=pickle.load(open('derefs2.pkl','rb'))
offs=pickle.load(open('offs.pkl','rb'))
HV=dict(offs[0x14020ae20]); CAR=dict(offs[0x140217610]); DRV=dict(offs[0x1401f6700])
inmod=lambda f:0x1401d0000<=f<0x140250000
res=collections.defaultdict(list)
for f,a,R0,D,prov,use in out:
    p=prov or ''
    conf='high' if inmod(f) else 'low'
    if re.search(r'\+ 0x3d0\]$',p) and p.startswith('mov') and D in HV: res['ai.heat_vision_settings'[:0]+HV[D]].append((f,a,use,conf))
    elif re.search(r'\+ 0x198\]$',p) and p.startswith('mov') and D in CAR: res['CAR:'+CAR[D]].append((f,a,use,conf))
    elif inmod(f) and 0x1a0<=D<0x3d0 and (D-0x1a0) in DRV and not re.search(r'\+ 0x(198|3d0)\]$',p): res['DRV:'+DRV[D-0x1a0]].append((f,a,use,'medium'))
pickle.dump(dict(res),open('attrib2.pkl','wb'))
byf=collections.defaultdict(set)
for k,L in res.items():
    for f,a,u,c in L:
        if c!='low': byf[f].add(k)
for f in sorted(byf): print(hex(f),sorted(byf[f]))
print(sum(1 for k in res if k.startswith('ai.')),sum(1 for k in res if k.startswith('CAR')),sum(1 for k in res if k.startswith('DRV')))
