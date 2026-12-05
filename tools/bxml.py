import struct
class E:
    def __init__(s,tag,attrs=None): s.tag=tag; s.attrs=attrs or []; s.children=[]; s.close=5
    def get(s,k):
        for a,v in s.attrs:
            if a==k: return v
    def set(s,k,v):
        for i,(a,_) in enumerate(s.attrs):
            if a==k: s.attrs[i]=(a,v); return
        s.attrs.append((k,v))
    def iter(s):
        yield s
        for c in s.children: yield from c.iter()
def loads(b):
    assert b[:5]==b'\x01BXML'; p=5; stack=[]; root=None
    while p<len(b):
        if p+2>len(b): break
        ln=struct.unpack_from('<H',b,p)[0]
        if ln==0: break
        typ=struct.unpack_from('<H',b,p+2)[0]; body=b[p+4:p+2+ln]
        if typ==0:
            n=struct.unpack_from('<H',body,0)[0]; strs=body[2:].split(b'\0')[:-1]; strs=[x.decode('utf-8') for x in strs]
            assert len(strs)==1+2*n,(p,strs)
            e=E(strs[0],[(strs[1+2*i],strs[2+2*i]) for i in range(n)])
            if stack: stack[-1].children.append(e)
            else: root=e
            stack.append(e)
        elif typ in (5,6):
            stack.pop().close=typ
            if not stack: p+=2+ln; break
        else: raise ValueError('type %d at %d'%(typ,p))
        p+=2+ln
    return root,b[p:]
def dumps(root,tail=b'\x00'):
    out=[b'\x01BXML']
    def w(e):
        strs=[e.tag]+[x for a in e.attrs for x in a]
        body=struct.pack('<HH',0,len(e.attrs))+b''.join(x.encode('utf-8')+b'\0' for x in strs)
        out.append(struct.pack('<H',len(body))+body)
        for c in e.children: w(c)
        out.append(struct.pack('<HHH',4,e.close,0))
    w(root); out.append(tail)
    return b''.join(out)
def toxml(e,ind=0):
    a=''.join(' %s="%s"'%(k,v) for k,v in e.attrs); pad='  '*ind
    if not e.children: return pad+'<%s%s />\n'%(e.tag,a)
    return pad+'<%s%s>\n'%(e.tag,a)+''.join(toxml(c,ind+1) for c in e.children)+pad+'</%s>\n'%e.tag
