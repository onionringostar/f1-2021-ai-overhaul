import pickle,struct,subprocess,sys,re
sys.path.insert(0,__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'..','gamedb'))
import gamedb
db=gamedb.GameDB(__import__('os').environ.get('F1_GAMEDB','gamedatabases.bin'))
found,segs,strs=pickle.load(open('names0.pkl','rb'))
open('keys.bin','wb').write(b''.join(struct.pack('<Q',k) for k in db.index))
segs=sorted(set(segs)|{'_metadata_'})
open('segs.txt','w').write('\n'.join(segs)+'\n')
names=set(found.values())
done=set()
seed=pickle.load(open('seedpref.pkl','rb'))
for it in range(12):
    pref=set()
    for n in names:
        parts=n.split('.')
        for i in range(1,len(parts)): pref.add('.'.join(parts[:i]))
    # array elements from instancecounts
    for n in list(names):
        m=re.fullmatch(r'(.*)\._(.+)_instancecount_',n)
        if m:
            try: c=int(db.get(n))
            except: c=0
            for i in range(c): pref.add(f'{m.group(1)}.{m.group(2)}_{i}')
    if it==0: pref|=seed
    new=sorted(pref-done); done|=pref
    if not new: break
    open('pref.txt','w').write('\n'.join(new)+'\n')
    out=subprocess.run(['./fnvs','keys.bin','pref.txt','segs.txt','0'],capture_output=True,text=True).stdout.split('\n')
    before=len(names); names|=set(x for x in out if x)
    print(it,len(new),'prefixes ->',len(names),'names',flush=True)
pickle.dump(names,open('names1.pkl','wb'))
