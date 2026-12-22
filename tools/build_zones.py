"""Build modified per-track AI zone files (trackmarkup) for F1 2021.
usage: python build_zones.py <game dir> <preset> <out dir> [track ...]
presets:
  none      - no changes; tests that a repacked archive loads
  open      - remove stock 'Disable' on block/overtake zones (blue flags untouched)
  balanced  - stock kept except tuned real overtaking/defending spots (rules in balanced_rules.json) plus researched
              no-pass zones on walled or blind sections (research_zones)
Passing is allowed wherever no zone bans it, so real passing spots need no zone of their own. There is no value that makes
the AI attack harder: see OVERTAKE_VALUES. Every build is checked by check_zones before anything is written.
Every preset except 'none' can also remove the wheel lock-up zones
(canned_event_wheel_lockup) only with --remove-lockups. They are kept by default: race_type Pressure lock-ups fire
only when braking close to a rival, which the natural-mistakes gamedb preset relies on.
Writes <track>_common.trackmarkup.bxml + readable .xml + changes.txt. Never touches the game dir."""
import sys,os,subprocess,copy,json,csv
here=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,here)
from erp_extract import parse; import bxml
from erp_patch import zstd_cmd
def load(game,track):
    for line in open(os.path.join(here,'track_files.tsv')):
        t,rt,p,n=line.rstrip('\n').split('\t')
        if t==track and rt=='TM':
            erp=os.path.join(game,'2021_asset_groups/environment_package/tracks',p)
            bk=os.path.join(os.path.dirname(here),'backups','2021_asset_groups/environment_package/tracks',p)
            src=bk if os.path.exists(bk) else erp   # always build from the untouched original
            d,res=parse(src)
            for name,typ,fr in res:
                if typ=='TM':
                    fn,off,size,flags,comp,packed=fr[0]
                    with open(src,'rb') as f: f.seek(d+off); raw=f.read(packed)
                    raw=subprocess.run(zstd_cmd()+['-dc'],input=raw,capture_output=True,check=True).stdout
                    return erp,name,raw
    raise KeyError(track)
def overrides(root):
    for me in root.iter():
        if me.tag=='MarkupElement':
            for a in me.iter():
                if a.tag=='Attribute' and a.get('Type')=='ai_override': yield me,a
def new_override(name,start,end,block,overtake):
    """A new ai_override zone, laid out exactly like the stock ones. Works on tracks whose stock file has none."""
    me=bxml.E('MarkupElement',[('Name',name),('Start',start),('End',end),('SplineName','maintrack')])
    at=bxml.E('Attributes'); a=bxml.E('Attribute',[('Type','ai_override')]); ps=bxml.E('Properties')
    for k,v in (('block',block),('overtake',overtake),('blue_flag','Default')):
        ps.children.append(bxml.E('Property',[('Type',k),('Value',v)]))
    a.children.append(ps); at.children.append(a); me.children.append(at)
    return me
def remove_lockups(root,log):
    ml=root.children[0]
    for me in list(ml.children):
        types=[a.get('Type') for a in me.iter() if a.tag=='Attribute']
        if types and all(t=='canned_event_wheel_lockup' for t in types):
            ml.children.remove(me); log.append('removed scripted lock-up zone %s %s-%s'%(me.get('Name'),me.get('Start'),me.get('End')))
def _segs(s,e): return [(s,e)] if s<=e else [(s,1.0),(0.0,e)]
def _minus(iv,cuts):
    out=[iv]
    for a,b in cuts:
        n=[]
        for s,e in out:
            if b<=s or a>=e: n.append((s,e)); continue
            if a>s: n.append((s,a))
            if b<e: n.append((b,e))
        out=n
    return out
# What the game accepts in an ai_override zone, read in the F1 2021 code (0x141E7C3B0 and 0x141E82430; F1 2020 is the same).
#   overtake, blue_flag: Default, No and Yes all mean "allowed". ANY other text means "not allowed": Disable, but also an
#                        empty value or a word the game does not know, such as Pressure.
#   block:               Default, Left, Right, or Disable (No is the same as Disable). Any other text drops the whole zone.
# v9 to v12 used overtake=Pressure on the main passing spots, which banned passing there.
ALLOWED=('Default','No','Yes')
OVERTAKE_VALUES=ALLOWED+('Disable',)
BLOCK_VALUES=('Default','Left','Right','Disable','No')
def is_no_pass(r):
    """A researched spot where real drivers never pass and accidents happen: the only places this mod may ban passing."""
    s,e=float(r['start']),float(r['end'])
    return int(r['overtake_weight'])==0 and int(r['incident_weight'])>=2 and r['position_confidence']!='low' and 0<=e-s<=0.1
def research(track):
    with open(os.path.join(os.path.dirname(here),'data','track_zones.csv'),encoding='utf-8') as f:
        return [r for r in csv.DictReader(f) if r['track']==track]
def research_zones(root,track,log):
    """Add no-pass zones from the track research (data/track_zones.csv), never overlapping a stock zone: block and overtake =
    Disable on short walled/blind sections where nobody passes (see is_no_pass).
    Game geometry is untouched: positions come from the game's own braking and corner zones (see build_track_table.py)."""
    ml=root.children[0]
    cuts=[x for me,a in overrides(root) for x in _segs(float(me.get('Start')),float(me.get('End')))]
    n=0
    for r in research(track):
        if not is_no_pass(r): continue
        for a,b in _minus((float(r['start']),float(r['end'])),cuts):
            if b-a<0.01: continue
            n+=1; me=new_override('ai_override_r%02d'%n,'%.4f'%a,'%.4f'%b,'Disable','Disable'); ml.children.append(me)
            log.append('added %s %.4f-%.4f block=Disable overtake=Disable (%s %s: no-pass walled/blind section)'%(me.get('Name'),a,b,track,r['spot']))
def zone_values(root):
    """[(name, start, end, {property: value})] for every ai_override zone."""
    return [(me.get('Name'),float(me.get('Start')),float(me.get('End')),
             {p.get('Type'):p.get('Value') for p in a.iter() if p.tag=='Property'}) for me,a in overrides(root)]
def pass_bans(root):
    """Lap sections where the game will not let the AI pass, by the game's own reading of the values."""
    return [x for _,s,e,v in zone_values(root) if v.get('overtake') not in ALLOWED and v.get('block') in BLOCK_VALUES for x in _segs(s,e)]
def check_zones(stock,new,rows):
    """Compare a built zone file with the original. rows = the track's research rows. Returns a list of problems:
    a value the game does not know, or passing banned somewhere the research does not call a no-pass section."""
    problems=[]
    original={(n,k,v) for n,_,_,vals in zone_values(stock) for k,v in vals.items()}
    for name,s,e,vals in zone_values(new):
        for k,good in (('block',BLOCK_VALUES),('overtake',OVERTAKE_VALUES),('blue_flag',OVERTAKE_VALUES)):
            if vals.get(k) not in good and (name,k,vals.get(k)) not in original:
                problems.append('%s %.4f-%.4f: the game does not know %s=%r'%(name,s,e,k,vals.get(k)))
    known=pass_bans(stock)+[(float(r['start'])-1e-4,float(r['end'])+1e-4) for r in rows if is_no_pass(r)]
    for ban in pass_bans(new):
        for a,b in _minus(ban,known):
            if b-a>1e-6: problems.append('passing is banned at %.4f-%.4f, which is not a researched no-pass section'%(a,b))
    return problems
def apply(root,preset,log):
    if preset=='none':
        log.append('no changes (repack test)')
    elif preset=='open':
        for me,a in overrides(root):
            for p in a.iter():
                if p.tag=='Property' and p.get('Type') in ('block','overtake') and p.get('Value')=='Disable':
                    p.set('Value','Default'); log.append('%s %s-%s: %s Disable -> Default'%(me.get('Name'),me.get('Start'),me.get('End'),p.get('Type')))
    elif preset=='balanced':
        rules=json.load(open(os.path.join(here,'balanced_rules.json'))).get(TRACK,[])
        for rule in rules:
            for me in [m for m in root.iter() if m.tag=='MarkupElement' and m.get('Name')==rule['zone']]:
                if True:
                    for k,v in rule.get('set',{}).items():
                        for p in me.iter():
                            if p.tag=='Property' and p.get('Type')==k: p.set('Value',v)
                    if 'split' in rule:   # keep start..a in this zone, add a copy covering b..end
                        a,bb=rule['split']; cp=copy.deepcopy(me); cp.set('Name',rule['zone']+'_b'); cp.set('Start',bb)
                        me.set('End',a); ml=root.children[0]; ml.children.insert(ml.children.index(me)+1,cp)
                        log.append('%s split: %s-%s and %s %s-%s'%(rule['zone'],me.get('Start'),a,cp.get('Name'),bb,cp.get('End')))
                    if 'start' in rule: me.set('Start',rule['start'])
                    if 'end' in rule: me.set('End',rule['end'])
                    log.append('%s -> %s-%s %s : %s'%(rule['zone'],me.get('Start'),me.get('End'),rule.get('set',''),rule['why']))
        research_zones(root,TRACK,log)
    else: raise SystemExit('unknown preset '+preset)
if __name__=='__main__':
    args=[a for a in sys.argv[1:] if a not in ('--keep-lockups','--remove-lockups')]; REMOVE_LOCKUPS='--remove-lockups' in sys.argv
    game,preset,out=args[0:3]; tracks=args[3:] or sorted({l.split('\t')[0] for l in open(os.path.join(here,'track_files.tsv'))})
    os.makedirs(out,exist_ok=True); summary=[]
    for t in tracks:
        erp,name,raw=load(game,t); root,tail=bxml.loads(raw); stock,_=bxml.loads(raw); assert bxml.dumps(root,tail)==raw
        global TRACK; TRACK=t
        log=[]; apply(root,preset,log)
        if REMOVE_LOCKUPS and preset!='none': remove_lockups(root,log)
        problems=check_zones(stock,root,research(t))
        if problems: raise SystemExit('ERROR: bad zones for %s, nothing installed:\n  %s'%(t,'\n  '.join(problems)))
        new=bxml.dumps(root,tail); again,_=bxml.loads(new); assert bxml.toxml(again)==bxml.toxml(root),'zone file does not re-read: '+t
        base=os.path.join(out,t+'_common.trackmarkup')
        open(base+'.bxml','wb').write(new); open(base+'.xml','w').write(bxml.toxml(root))
        try:
            import erp_patch; open(base+'.zst','wb').write(erp_patch.zcompress(new))  # lets install run without zstd
        except Exception as e: print('note: no .zst written (%s)'%e)
        rel=os.path.relpath(erp,game).replace(os.sep,'/')
        summary.append('%s\t%s\t%s\t%d changes'%(t,rel,name,len(log)))
        open(os.path.join(out,t+'_changes.txt'),'w').write('\n'.join(log)+'\n')
    open(os.path.join(out,'manifest.tsv'),'w').write('\n'.join(summary)+'\n'); print('\n'.join(summary))
