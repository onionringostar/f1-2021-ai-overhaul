import pickle,csv,re,collections
roots,votes=pickle.load(open('attrib20.pkl','rb'))
L=pickle.load(open('loaders3.pkl','rb'))
res=pickle.load(open('attrib24.pkl','rb'))
inmod=lambda f:0x140190000<=f<0x140262000
loader_of={}
for f,v in L.items():
    for k,r,o in v: loader_of.setdefault(k,hex(f))
cat={}
for r in csv.DictReader(open('../../../data/engine/ai_key_catalogue.csv')):
    k=r['key']; suf=k if r['group']=='global' else re.split(r'\.ai_(?:vehicle|driver)_config\.',k)[1]
    cat[(r['group'],suf)]=r
G={'HV':'global','CAR':'car','DRV':'driver'}
base={'HV':('AI car +0x3a8 -> heat vision block',0),'CAR':('AI car +0x198 -> car config block (vehicle +0x230)',0),'DRV':('AI car +0x1a0 (copy of driver record +0xc310)',0x1a0)}
rows=[]
for g,S in roots.items():
    for k,o in S:
        L2=res.get(g+':'+k,[])
        conf=[(f,a,c) for f,a,u,c in L2]
        good=[x for x in conf if x[2] in('high','medium') and inmod(x[0])]
        cand=[x for x in conf if x not in good]
        full=k if g=='HV' else k
        c21=cat.get((G[g],k))
        rows.append({'key':k,'group':G[g],'in_2021_catalogue':'yes' if c21 else 'no (2020 only)',
            'loader_2020':loader_of.get(k,''),'block':base[g][0],'block_offset':hex(o),'ai_car_slot_offset':hex(base[g][1]+o) if g=='DRV' else '',
            'readers_2020':' '.join(sorted({hex(f) for f,a,c in good})),'read_sites_2020':' '.join(hex(a) for f,a,c in good[:8]),
            'candidate_readers_2020_unverified':' '.join(sorted({hex(f) for f,a,c in cand}))[:200],
            'reader_status':'read (traced)' if good else ('candidate only' if cand else 'no static reader found'),
            'readers_2021':(c21['readers'] if c21 else '')})
rows.sort(key=lambda r:(r['group'],r['key']))
with open('key_readers_2020.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
c=collections.Counter((r['group'],r['reader_status']) for r in rows); print(sorted(c.items()))
# cross with 2021: keys with no 2021 reader but 2020 traced
x=[r['key'] for r in rows if r['reader_status']=='read (traced)' and r['in_2021_catalogue']=='yes' and not r['readers_2021']]
print(len(x),x)
print([r['key'] for r in rows if r['in_2021_catalogue'].startswith('no')])
