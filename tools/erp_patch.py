"""Replace one resource fragment inside an EGO ERP (v3/v4) by appending new zstd data and
rewriting that fragment's offset/size/packed size and the resource MD5. Everything else is
copied byte for byte."""
import struct, hashlib, subprocess, shutil, os
def locate(buf, nres):
    p=0; out={}
    for i in range(nres):
        esz=struct.unpack_from('<I',buf,p)[0]; s=p+4
        nl=struct.unpack_from('<H',buf,s)[0]; name=buf[s+2:s+2+nl].rstrip(b'\0').decode()
        q=s+2+nl+16+4; nf=buf[q]; q+=1; frs=[]
        for j in range(nf): frs.append(q); q+=33
        out[name]=(frs,q)  # q = md5 position
        p=s+esz
    return out
def patch(src, dst, resname, newraw, frag=0, level=19):
    shutil.copyfile(src,dst)
    with open(dst,'r+b') as f:
        h=f.read(0x38); info_size=struct.unpack_from('<Q',h,0x18)[0]; data_off=struct.unpack_from('<Q',h,0x20)[0]
        nres=struct.unpack_from('<I',h,0x30)[0]; buf=bytearray(f.read(info_size))
        loc=locate(bytes(buf),nres); frs,md5pos=loc[resname]; fp=frs[frag]
        comp=buf[fp+24]
        packed=subprocess.run(['zstd','-%d'%level,'-c','-q'],input=newraw,capture_output=True,check=True).stdout if comp else newraw
        f.seek(0,2); end=f.tell(); f.write(packed)
        struct.pack_into('<QQ',buf,fp+4,end-data_off,len(newraw))
        struct.pack_into('<Q',buf,fp+25,len(packed))
        if len(frs)==1: buf[md5pos:md5pos+16]=hashlib.md5(newraw).digest()
        f.seek(0x38); f.write(bytes(buf))
