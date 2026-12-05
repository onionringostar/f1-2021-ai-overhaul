import pickle,os,re
def load():
    if os.path.exists('fn.pkl'): return pickle.load(open('fn.pkl','rb'))
    fn={}; cur=None
    for line in open('asm.txt'):
        if line[0]=='F':
            _,a,b=line.split(); cur=[]; fn[int(a,16)]=(int(b,16),cur); continue
        a,m,o=line.rstrip('\n').split('\t')
        cur.append((int(a,16),m,o))
    pickle.dump(fn,open('fn.pkl','wb'),protocol=5)
    return fn
