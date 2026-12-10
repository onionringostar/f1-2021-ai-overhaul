import pickle,collections,re,json
roots,votes=pickle.load(open('attrib20.pkl','rb'))
out=pickle.load(open('derefs2.pkl','rb'))
HV={o:k for k,o in roots['HV']}; CAR={o:k for k,o in roots['CAR']}; DRV={o:k for k,o in roots['DRV']}
inmod=lambda f:0x140190000<=f<0x140262000
res=collections.defaultdict(list)
for f,a,R0,D,prov,use in out:
    p=prov or ''
    conf='high' if inmod(f) else 'low'
    if re.search(r'\+ 0x3a8\]$',p) and p.startswith('mov') and D in HV: res['HV:'+HV[D]].append((f,a,use,conf))
    elif re.search(r'\+ 0x198\]$',p) and p.startswith('mov') and D in CAR: res['CAR:'+CAR[D]].append((f,a,use,conf))
    elif inmod(f) and 0x1a0<=D<0x3a8 and (D-0x1a0) in DRV and not re.search(r'\+ 0x(198|3a8)\]$',p): res['DRV:'+DRV[D-0x1a0]].append((f,a,use,'medium'))
pickle.dump(dict(res),open('attrib21.pkl','wb'))
for g,S in (('HV',HV),('CAR',CAR),('DRV',DRV)):
    hit=[k for k in S.values() if res.get(g+':'+k)]
    print(g,len(hit),'of',len(S))
