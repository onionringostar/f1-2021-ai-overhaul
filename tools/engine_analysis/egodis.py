import sys,struct,capstone
D=open(__import__('os').environ.get('F1_EXE','F1_2021_dx12.exe'),'rb').read()
BASE=0x140000000
import struct as _st
_e=_st.unpack_from('<I',D,0x3c)[0]; _n=_st.unpack_from('<H',D,_e+6)[0]; _o=_st.unpack_from('<H',D,_e+20)[0]
SECS=[_st.unpack_from('<8sIIII',D,_e+24+_o+i*40) for i in range(_n)]
def va2off(v):
    r=v-BASE
    for nm,vs,va,rs,ro in SECS:
        if va<=r<va+min(vs,rs) and nm.rstrip(b'\0')!=b'.trace': return ro+r-va
    return None
def _old(v):
    r=v-BASE
    # .rdata code
    if 0x1000<=r<0x1000+0x2319800: return 0x600+r-0x1000
    if 0x231b000<=r<0x231b000+0x94e000: return 0x2319e00+r-0x231b000
    if 0x2c69000<=r<0x2c69000+0xfe000: return 0x2c67200+r-0x2c69000
    return None
def cstr(v):
    o=va2off(v)
    if o is None: return None
    e=D.find(b'\0',o,o+300); s=D[o:e]
    try: s=s.decode('ascii')
    except: return None
    return s if s and all(32<=ord(c)<127 for c in s) else None
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64); md.detail=False
def dis(va,n=200,stop_ret=True):
    o=va2off(va); out=[]
    for ins in md.disasm(D[o:o+n*15],va):
        s=ins.op_str; extra=''
        if 'rip +' in s or 'rip -' in s:
            import re
            m=re.search(r'rip ([+-]) (0x[0-9a-f]+)',s)
            if m:
                t=ins.address+ins.size+(int(m.group(2),16)*(1 if m.group(1)=='+' else -1))
                c=cstr(t); extra=f' ; {hex(t)}'+(f' "{c}"' if c else '')
        out.append((ins.address,ins.mnemonic,s,extra))
        if len(out)>=n or (stop_ret and ins.mnemonic=='ret' ): break
        if ins.mnemonic=='int3': break
    return out
if __name__=='__main__':
    for a,m,s,e in dis(int(sys.argv[1],16),int(sys.argv[2]) if len(sys.argv)>2 else 200, len(sys.argv)<=3):
        print(hex(a),m,s,e)
