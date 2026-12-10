import re,sys,pickle,collections
from egodis import cstr
cur=None; refs=collections.defaultdict(list)
for line in open('asm.txt'):
    if line[0]=='F': cur=int(line.split()[1],16); continue
    for t in re.findall(r'\[(0x14[0-9a-f]{7})\]',line):
        refs[int(t,16)].append((cur,int(line.split('\t')[0],16)))
pickle.dump(dict(refs),open('refs.pkl','wb'))
strs={}
for t in refs:
    s=cstr(t)
    if s and len(s)>3: strs[t]=s
pickle.dump(strs,open('strs.pkl','wb'))
print(len(refs),len(strs))
