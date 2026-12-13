"""Replace one resource fragment inside an EGO ERP (v3/v4) the way ERP tools do: the data region is
rewritten in original order with the new blob in place, later fragment offsets are shifted, and the
resource MD5 is updated. New data is zstd-compressed with the same frame layout as the game's own
(content size in header, no checksum). All other resource bytes are copied unchanged."""
import struct, hashlib, subprocess, os, tempfile
import os as _os
ZSTD = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'bin', 'zstd.exe')
def zstd_cmd():
    """The zstd.exe bundled in tools/bin, else zstd from PATH."""
    return [ZSTD] if _os.path.exists(ZSTD) else ['zstd']
def entries(buf, nres):
    p=0; out={}; frs_all=[]
    for i in range(nres):
        esz=struct.unpack_from('<I',buf,p)[0]; s=p+4
        nl=struct.unpack_from('<H',buf,s)[0]; name=buf[s+2:s+2+nl].rstrip(b'\0').decode()
        q=s+2+nl+16+4; nf=buf[q]; q+=1; frs=[]
        for j in range(nf): frs.append(q); frs_all.append(q); q+=33
        out[name]=(frs,q); p=s+esz
    return out,frs_all
def zcompress(raw, level=19):
    with tempfile.NamedTemporaryFile(delete=False) as t: t.write(raw); tn=t.name
    try: out=subprocess.run(zstd_cmd()+['-%d'%level,'--no-check','-c','-q',tn],capture_output=True,check=True).stdout
    finally: os.unlink(tn)
    assert out[4]&0x04==0 and out[4]&0x20, 'unexpected zstd frame header'
    return out
def patch(src, dst, resname, newraw, frag=0, level=19, packed=None):
    with open(src,'rb') as f:
        h=bytearray(f.read(0x38)); info_size=struct.unpack_from('<Q',h,0x18)[0]; data_off=struct.unpack_from('<Q',h,0x20)[0]
        nres=struct.unpack_from("<I",h,0x30)[0]; buf=bytearray(f.read(data_off-0x38))
        loc,allf=entries(bytes(buf),nres); frs,md5pos=loc[resname]; fp=frs[frag]
        comp=buf[fp+24]; old_off,old_size=struct.unpack_from('<QQ',buf,fp+4); old_packed=struct.unpack_from('<Q',buf,fp+25)[0]
        new_packed=(packed if packed is not None else zcompress(newraw,level)) if comp else newraw
        old_len=old_packed if comp else old_size; delta=len(new_packed)-old_len
        for q in allf:
            o=struct.unpack_from('<Q',buf,q+4)[0]
            if o>old_off: struct.pack_into('<Q',buf,q+4,o+delta)
        struct.pack_into('<Q',buf,fp+12,len(newraw)); struct.pack_into('<Q',buf,fp+25,len(new_packed))
        if len(frs)==1: buf[md5pos:md5pos+16]=hashlib.md5(newraw).digest()
        with open(dst,'wb') as o:
            o.write(h); o.write(buf); assert o.tell()==data_off
            f.seek(data_off)
            remaining=old_off
            while remaining>0:
                c=f.read(min(remaining,1<<24)); o.write(c); remaining-=len(c)
            o.write(new_packed); f.seek(data_off+old_off+old_len)
            for c in iter(lambda:f.read(1<<24),b''): o.write(c)
