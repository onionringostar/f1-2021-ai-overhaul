import struct, sys, subprocess, os
from erp_patch import zstd_cmd
def parse(path):
    f=open(path,'rb'); h=f.read(0x38)
    assert h[:4]==b'ERPK'
    ver=struct.unpack_from('<I',h,4)[0]
    info_off,info_size,data_off=struct.unpack_from('<QQQ',h,0x10)
    nres=struct.unpack_from('<I',h,0x30)[0]
    f.seek(0x38); buf=f.read(info_size); p=0; out=[]
    for i in range(nres):
        esz=struct.unpack_from('<I',buf,p)[0]; start=p+4
        nl=struct.unpack_from('<H',buf,start)[0]; name=buf[start+2:start+2+nl].rstrip(b'\0').decode()
        q=start+2+nl; rtype=buf[q:q+16].rstrip(b'\0').decode(errors='replace'); q+=16
        unk=struct.unpack_from('<I',buf,q)[0]; q+=4; nf=buf[q]; q+=1
        frags=[]
        for j in range(nf):
            fn=buf[q:q+4].decode(errors='replace'); off,size=struct.unpack_from('<QQ',buf,q+4); flags=struct.unpack_from('<I',buf,q+20)[0]
            comp=buf[q+24]; packed=struct.unpack_from('<Q',buf,q+25)[0]; q+=33
            frags.append((fn,off,size,flags,comp,packed))
        out.append((name,rtype,frags)); p=start+esz
    return data_off,out
if __name__=='__main__':
    path=sys.argv[1]; data_off,res=parse(path)
    want=sys.argv[2] if len(sys.argv)>2 else None; outdir=sys.argv[3] if len(sys.argv)>3 else None
    for name,rtype,frags in res:
        if want and want not in name: continue
        print(name,rtype,[(fn,off,size,hex(flags),comp,packed) for fn,off,size,flags,comp,packed in frags])
        if outdir:
            with open(path,'rb') as f:
                for k,(fn,off,size,flags,comp,packed) in enumerate(frags):
                    f.seek(data_off+off); raw=f.read(packed if comp else size)
                    if comp: raw=subprocess.run(zstd_cmd()+['-dc'],input=raw,capture_output=True).stdout
                    o=os.path.join(outdir,os.path.basename(name).split('?')[0]+'.'+fn+str(k)); open(o,'wb').write(raw); print('  wrote',o,len(raw))
