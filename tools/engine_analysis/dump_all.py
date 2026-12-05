import sys,capstone,re
from egodis import D,va2off,cstr
from funcs import F
k,n=int(sys.argv[1]),int(sys.argv[2])
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
rip=re.compile(r'rip ([+-]) (0x[0-9a-f]+)')
out=open(f'asm_{k}.txt','w')
fl=[f for f in F if 0x140001000<=f[0]<0x14231a800]
for i,(a,b) in enumerate(fl):
    if i%n!=k: continue
    o=va2off(a)
    out.write(f'F {a:x} {b:x}\n')
    for addr,size,m,ops in md.disasm_lite(D[o:o+(b-a)],a):
        mm=rip.search(ops)
        if mm:
            t=addr+size+int(mm.group(2),16)*(1 if mm.group(1)=='+' else -1)
            ops=rip.sub(hex(t),ops)
        out.write(f'{addr:x}\t{m}\t{ops}\n')
