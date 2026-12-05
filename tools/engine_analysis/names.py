import re,sys,pickle
sys.path.insert(0,__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'..','gamedb'))
import gamedb
from egodis import D
db=gamedb.GameDB(__import__('os').environ.get('F1_GAMEDB','gamedatabases.bin'))
fnv=gamedb.fnv
keys=set(db.index)
strs=set(m.group().decode() for m in re.finditer(rb'[\x20-\x7e]{3,200}',D))
print('records',len(keys),'strings',len(strs))
found={}
def tryn(n):
    h=fnv(n)
    if h in keys and h not in found: found[h]=n; return True
    return False
for s in strs: tryn(s)
print('direct',len(found))
# segments
segs=set()
for s in strs:
    if re.fullmatch(r'[A-Za-z0-9_ \-%]+(\.[A-Za-z0-9_ \-%]+)*',s):
        for p in s.split('.'): segs.add(p)
segs=[x for x in segs if '%' not in x]
print('segs',len(segs))
pickle.dump((found,segs,strs),open('names0.pkl','wb'))
