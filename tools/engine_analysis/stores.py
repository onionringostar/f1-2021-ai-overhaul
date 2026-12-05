import pickle,collections,re
from load import load
fn=load()
sites=pickle.load(open('sites.pkl','rb'))
G={'0x141e4e160','0x141e4ed50','0x141e4e260'}
idx={}
for f,(e,ins) in fn.items():
    for i,x in enumerate(ins): pass
res=[]
byf=collections.defaultdict(list)
for f,a,n,r,c in sites:
    if c in G: byf[f].append((a,n,c))
for f,lst in byf.items():
    ins=fn[f][1]; pos={x[0]:i for i,x in enumerate(ins)}
    for a,n,c in lst:
        i=pos[a]; use=None
        for j in range(i+1,min(i+8,len(ins))):
            aa,m,o=ins[j]
            if m=='call': break
            if m=='mov' and o.endswith(', rax') and '[' in o:
                use=('store',o.split(', ')[0]); break
            if '[rax + 8]' in o or '[rax + 0x8]' in o:
                use=('read',m+' '+o); break
            if m=='mov' and o.startswith(('rbx, rax','rsi, rax','rdi, rax','r14, rax','r15, rax','r12, rax','r13, rax','rbp, rax')):
                use=('reg',o.split(',')[0]); break
            if m=='test' and o=='rax, rax':
                continue
        res.append((f,a,n,c,use))
pickle.dump(res,open('stores.pkl','wb'))
cnt=collections.Counter((r[4] or ('none',))[0] for r in res); print(cnt)
# loaders with many AI names
lf=collections.Counter(r[0] for r in res if re.search(r'^(ai\.|alongside|blocking|overtake|drafting|merge|allow|collision|exit_fall|race_start|cede|ers_use|under_safety|lost_control|spinning|traction|heat)',r[2]))
for f,v in lf.most_common(40): print(hex(f),v,[r[2] for r in res if r[0]==f][:2])
