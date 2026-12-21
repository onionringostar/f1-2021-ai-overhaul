"""Install / uninstall the per-track AI zone mod. Run from the project folder.
  python install_zones.py install <game dir> <preset dir> <track> [track ...]
  python install_zones.py uninstall <game dir> [track ...]   (no tracks = all installed)
  python install_zones.py status <game dir>
  python install_zones.py leftovers <game dir>   list tracks that still hold this mod's zones but are not in this folder's records
Install: copies each original ERP to backups/<same relative path> (once, SHA-256 recorded),
then writes the patched ERP over the game copy, built from the backup. A track file that already holds this mod's zones
is never taken as an original: stock_tracks.tsv lists the checksums of the unmodified files, and any other file is
accepted only if it has none of our zones in it.
Uninstall: copies the backup back and checks the SHA-256 matches the original."""
import sys,os,shutil,hashlib,json,subprocess
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here); proj=os.path.dirname(here)
import erp_patch, bxml
from erp_extract import parse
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
def stock_shas():
    with open(os.path.join(here,'stock_tracks.tsv'),encoding='utf-8') as f:
        return dict(l.rstrip('\n').split('\t') for l in f if l.strip())
def has_our_zones(erp,name=None):
    d,res=parse(erp)
    for n,typ,fr in res:
        if typ=='TM' and name in (None,n):
            _,off,_,_,_,packed=fr[0]
            with open(erp,'rb') as f: f.seek(d+off); raw=f.read(packed)
            raw=subprocess.run(erp_patch.zstd_cmd()+['-dc'],input=raw,capture_output=True,check=True).stdout
            zones=[e.get('Name') or '' for e in bxml.loads(raw)[0].iter() if e.tag=='MarkupElement']
            return any(z.startswith('ai_override_r') or z=='ai_override_lap' or (z.startswith('ai_override_') and z.endswith('_b')) for z in zones)
    raise SystemExit('ERROR: no track zone data in %s'%erp)
def check_original(t,rel,g,name):
    """Stop before a modified track file is saved as if it were the original."""
    if sha(g)==stock_shas().get(rel): return
    if has_our_zones(g,name):
        raise SystemExit('ERROR: %s already has zones from an earlier copy of this mod, and its original file is not in this '
                         'folder. Run RESTORE.bat from the earlier mod folder (or verify the game files), then install again.'%t)
    print('note: the %s track file is not the version this mod knows; saving it as your original'%t)
def leftovers(game):
    """Tracks changed by another copy of this mod, which this folder cannot put back."""
    s=state(); base='2021_asset_groups/environment_package/tracks/'
    with open(os.path.join(here,'track_files.tsv'),encoding='utf-8') as f: rows=[l.rstrip('\n').split('\t') for l in f if l.strip()]
    return [t for t,rt,p,_ in rows if rt=='TM' and t not in s and os.path.exists(os.path.join(game,base+p)) and has_our_zones(os.path.join(game,base+p))]
def install(game,pdir,tracks):
    s=state(); m=manifest(pdir)
    if tracks==['all']: tracks=sorted(m)
    for t in tracks:
        rel,name=m[t]; g=os.path.join(game,rel); b=os.path.join(BK,rel)
        if t not in s:
            if not os.path.exists(b): check_original(t,rel,g,name)
            os.makedirs(os.path.dirname(b),exist_ok=True)
            if not os.path.exists(b): shutil.copyfile(g,b)
            h=sha(b); assert h==sha(g),'backup mismatch '+t
            s[t]={'rel':rel,'sha256':h}
        elif sha(b)!=s[t]['sha256']: raise SystemExit('ERROR: the saved original of %s is damaged; not touching the game file'%t)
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
    elif cmd=='leftovers':
        found=leftovers(sys.argv[2]); print('\n'.join(found)); sys.exit(1 if found else 0)
    else: print(json.dumps(state(),indent=1))
