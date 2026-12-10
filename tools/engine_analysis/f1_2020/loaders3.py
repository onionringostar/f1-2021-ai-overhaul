import re,pickle
from load import load
from egodis import cstr
fn=load()
LOOK={'0x14137f900','0x1418e6d40','0x1418e78c0'}
L={}
KEYRE=re.compile(r'[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)*')
for f,(e,ins) in fn.items():
    last=None; pend=None; out=[]
    for a,m,o in ins:
        if m=='lea' and ', [0x' in o:
            s=cstr(int(o.split('[')[1].strip(']'),16))
            if s and KEYRE.fullmatch(s) and s not in('default',): last=s
        if m=='call' and o in LOOK: pend=last
        mm=re.fullmatch(r'qword ptr \[(r\w+)(?: \+ (0x[0-9a-f]+|\d+))?\], (\w+)',o) if m=='mov' else None
        if mm and pend and mm.group(1) not in('rsp','rbp'):
            out.append((pend,mm.group(1),int(mm.group(2) or '0',0))); pend=None
    if len(out)>=2: L[f]=out
pickle.dump(L,open('loaders3.pkl','wb'))
