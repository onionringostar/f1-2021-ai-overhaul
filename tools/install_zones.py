"""Install / uninstall the per-track AI zone mod. Run from the project folder.
  python install_zones.py install <game dir> <preset dir> <track> [track ...]
  python install_zones.py uninstall <game dir> [track ...]   (no tracks = all installed)
  python install_zones.py status <game dir>
Install: copies each original ERP to backups/<same relative path> (once, SHA-256 recorded),
then writes the patched ERP over the game copy, built from the backup.
Uninstall: copies the backup back and checks the SHA-256 matches the original."""
import sys,os,shutil,hashlib,json
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here); proj=os.path.dirname(here)
import erp_patch
BK=os.path.join(proj,'backups'); STATE=os.path.join(BK,'installed.json')
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1<<24),b''): h.update(c)
    return h.hexdigest()
def state():
    return json.load(open(STATE)) if os.path.exists(STATE) else {}
def save(s): os.makedirs(BK,exist_ok=True); json.dump(s,open(STATE,'w'),indent=1)
def manifest(pdir):
    m={}
    for l in open(os.path.join(pdir,'manifest.tsv')):
        t,rel,name,_=l.rstrip('\n').split('\t'); m[t]=(rel,name)
    return m
def install(game,pdir,tracks):
    s=state(); m=manifest(pdir)
    if tracks==['all']: tracks=sorted(m)
    for t in tracks:
        rel,name=m[t]; g=os.path.join(game,rel); b=os.path.join(BK,rel)
        if t not in s:
            os.makedirs(os.path.dirname(b),exist_ok=True)
            if not os.path.exists(b): shutil.copyfile(g,b)
            h=sha(b); assert h==sha(g),'backup mismatch '+t
            s[t]={'rel':rel,'sha256':h}
        base=os.path.join(pdir,t+'_common.trackmarkup'); new=open(base+'.bxml','rb').read()
        packed=open(base+'.zst','rb').read() if os.path.exists(base+'.zst') else None
        tmp=g+'.zonemod_tmp'; erp_patch.patch(b,tmp,name,new,packed=packed); os.replace(tmp,g)
        s[t]['preset']=os.path.basename(os.path.normpath(pdir)); save(s); print('installed',t,s[t]['preset'])
def uninstall(game,tracks):
    s=state()
    for t in tracks or list(s):
        e=s[t]; g=os.path.join(game,e['rel']); b=os.path.join(BK,e['rel'])
        shutil.copyfile(b,g); assert sha(g)==e['sha256'],'restore mismatch '+t
        del s[t]; save(s); print('restored',t)
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='install': install(sys.argv[2],sys.argv[3],sys.argv[4:] or ['all'])
    elif cmd=='uninstall': uninstall(sys.argv[2],sys.argv[3:])
    else: print(json.dumps(state(),indent=1))
