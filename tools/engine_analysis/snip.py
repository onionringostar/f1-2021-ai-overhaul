import pickle,sys
from load import load
fn=load()
res=pickle.load(open('attrib2.pkl','rb'))
pos={}
def ctx(f,a,n=10):
    ins=fn[f][1]
    i=[k for k,x in enumerate(ins) if x[0]==a][0]
    return ins[i:i+n]
flt=sys.argv[1] if len(sys.argv)>1 else ''
for k in sorted(res):
    if flt not in k: continue
    L=[x for x in res[k] if x[3]!='low']
    if not L: continue
    f,a,u,c=L[0]
    print('==',k,len(L),hex(f))
    print('   '+' | '.join(m+' '+o for _,m,o in ctx(f,a,11)[3:]))
