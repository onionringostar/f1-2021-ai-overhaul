import struct
from egodis import D,va2off,BASE
o=va2off(BASE+0x1c8ad000); F=[]
for i in range(0x17a24c//12):
    b,en,u=struct.unpack_from('<III',D,o+i*12)
    if b: F.append((BASE+b,BASE+en))
F=sorted(set(F))
