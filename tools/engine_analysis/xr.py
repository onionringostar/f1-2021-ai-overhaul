import numpy as np, sys
from egodis import D, va2off
CODE_VA=0x140001000; CODE_OFF=0x600; CODE_SZ=0x2319800
b=np.frombuffer(D,dtype=np.uint8,count=CODE_SZ,offset=CODE_OFF).astype(np.int64)
disp=(b[:-3]|(b[1:-2]<<8)|(b[2:-1]<<16)|(b[3:]<<24)); disp=np.where(disp>=2**31,disp-2**32,disp)
pos=np.arange(len(disp),dtype=np.int64)
def refs(targets,tails=(4,5,8,6)):
    t=np.array(sorted(targets),dtype=np.int64); out=[]
    for tail in tails:
        tg=CODE_VA+pos+tail+disp
        for i in np.nonzero(np.isin(tg,t))[0]:
            out.append((CODE_VA+int(i),tail,int(tg[i])))
    return sorted(set(out))
def calls(target):
    tg=CODE_VA+pos+4+disp
    i=np.nonzero(tg==target)[0]
    return [CODE_VA+int(x)-1 for x in i if b[x-1]==0xe8 or b[x-1]==0xe9]
