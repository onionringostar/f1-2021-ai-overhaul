import re,pickle,collections
from load import load
fn=load()
memre=re.compile(r'qword ptr \[(r\w+)(?: \+ (0x[0-9a-f]+|\d+))?\]')
R64=set('rax rbx rcx rdx rsi rdi rbp r8 r9 r10 r11 r12 r13 r14 r15'.split())
out=[]
for f,(e,ins) in fn.items():
    n=len(ins)
    for i,(a,m,o) in enumerate(ins):
        if m!='mov': continue
        p=o.split(', ',1)
        if len(p)!=2 or p[0] not in R64: continue
        mm=memre.fullmatch(p[1])
        if not mm: continue
        g2=mm.group(2) or '0'
        R1,R0,D=p[0],mm.group(1),(int(g2,16) if g2.startswith('0x') else int(g2))
        if R0 in('rsp','rip'): continue
        # next: mov R2, qword ptr [R1]
        R2=None; j0=None
        for j in range(i+1,min(i+5,n)):
            aj,mj,oj=ins[j]
            q=oj.split(', ',1)
            if mj=='mov' and len(q)==2 and q[1]==f'qword ptr [{R1}]' and q[0] in R64: R2=q[0]; j0=j; break
            if oj.startswith(R1+','): break
        if not R2: continue
        use=None
        for j in range(j0+1,min(j0+10,n)):
            aj,mj,oj=ins[j]
            if (f'[{R2} + 8]' in oj): use=mj+' '+oj; break
            if mj=='call' : 
                use='call '+oj+' (rcx='+R2+')' if R2=='rcx' else None; break
            if oj.startswith(R2+',') and mj not in('test','cmp'): break
        if not use: continue
        prov=None
        for k in range(i-1,max(i-400,-1),-1):
            aa,mk,ok=ins[k]; q=ok.split(', ',1)
            if len(q)==2 and q[0]==R0 and mk in('mov','lea','cmovne','cmove'):
                prov=mk+' '+q[1]; break
        out.append((f,a,R0,D,prov,use))
pickle.dump(out,open('derefs2.pkl','wb'))
print(len(out))
c=collections.Counter()
for f,a,R0,D,prov,use in out:
    m=re.search(r'\+ (0x[0-9a-f]+)\]$',prov or '')
    if m: c[int(m.group(1),16)]+=1
for k,v in c.most_common(30): print(hex(k),v)
