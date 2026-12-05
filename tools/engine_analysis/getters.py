import re,collections,pickle
from load import load
from egodis import cstr
fn=load()
hexre=re.compile(r'0x[0-9a-f]+')
sites=[]  # (func, addr, name, callee)
ct=collections.Counter()
for f,(end,ins) in fn.items():
    pend=None
    for i,(a,m,o) in enumerate(ins):
        if m=='lea' and o.startswith(('rcx, [0x','rdx, [0x','r8, [0x')):
            t=int(o.split(', ')[1].strip('[]'),16); s=cstr(t)
            if s and '.' in s and re.fullmatch(r'[A-Za-z0-9_ .%\-]+',s): pend=(i,s,o.split(',')[0])
        elif m=='call' and pend and i-pend[0]<=6:
            tg=o if o.startswith('0x') else o
            sites.append((f,a,pend[1],pend[2],o)); ct[(o,pend[2])]+=1; pend=None
pickle.dump(sites,open('sites.pkl','wb'))
for k,v in ct.most_common(25): print(v,k)
