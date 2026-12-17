"""Build modified per-track AI zone files (trackmarkup) for F1 2021.
usage: python build_zones.py <game dir> <preset> <out dir> [track ...]
presets:
  none      - no changes; tests that a repacked archive loads
  open      - remove stock 'Disable' on block/overtake zones (blue flags untouched)
  balanced  - stock kept except tuned real overtaking/defending spots (rules in balanced_rules.json) plus researched
              zones on every track (research_zones: Pressure on main passing spots, Disable on walled no-pass sections)
  pressure  - experimental: one whole-lap zone block=Pressure, overtake=Pressure (F1 22 Improved AI style)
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
def research_zones(root,track,log):
    """Add zones from the track research (data/track_zones.csv) for every track, never overlapping a stock zone:
    overtake=Pressure on a track's main passing spots (weight 3, block stays Default), and block+overtake=Disable on short
    walled/blind sections where nobody passes (overtake 0, incident >= 2, position not 'low' confidence, at most 0.1 of a lap).
    Game geometry is untouched: positions come from the game's own braking and corner zones (see build_track_table.py)."""
    path=os.path.join(os.path.dirname(here),'data','track_zones.csv')
    ml=root.children[0]; tmpl=None
    for me,a in overrides(root):
        vals={p.get('Type'):p.get('Value') for p in a.iter() if p.tag=='Property'}
        if all(vals.get(k) for k in ('block','overtake','blue_flag')): tmpl=me; break
    if tmpl is None: log.append('research zones skipped: no template ai_override zone'); return
    cuts=[x for me,a in overrides(root) for x in _segs(float(me.get('Start')),float(me.get('End')))]
    n=0
    for r in csv.DictReader(open(path)):
        if r['track']!=track: continue
        ot,inc=int(r['overtake_weight']),int(r['incident_weight']); s,e=float(r['start']),float(r['end'])
        if s>e: continue
        if ot>=3: vals={'block':'Default','overtake':'Pressure'}; why='main passing spot'
        elif ot==0 and inc>=2 and r['position_confidence']!='low' and e-s<=0.1: vals={'block':'Disable','overtake':'Disable'}; why='no-pass walled/blind section'
        else: continue
        for a,b in _minus((s,e),cuts):
            if b-a<0.01: continue
            n+=1; cp=copy.deepcopy(tmpl); cp.set('Name','ai_override_r%02d'%n); cp.set('Start','%.4f'%a); cp.set('End','%.4f'%b)
            for p in cp.iter():
                if p.tag=='Property' and p.get('Type') in vals: p.set('Value',vals[p.get('Type')])
            ml.children.append(cp)
            log.append('added %s %.4f-%.4f block=%s overtake=%s (%s %s: %s)'%(cp.get('Name'),a,b,vals['block'],vals['overtake'],track,r['spot'],why))
def apply(root,preset,log):
    if preset=='none':
        log.append('no changes (repack test)')
    elif preset=='open':
        for me,a in overrides(root):
            for p in a.iter():
                if p.tag=='Property' and p.get('Type') in ('block','overtake') and p.get('Value')=='Disable':
                    p.set('Value','Default'); log.append('%s %s-%s: %s Disable -> Default'%(me.get('Name'),me.get('Start'),me.get('End'),p.get('Type')))
    elif preset=='pressure':
        ml=root.children[0]; tmpl=None
        for me,a in list(overrides(root)):
            props=[p for p in a.iter() if p.tag=='Property']
            keep=[p for p in props if p.get('Type') not in ('block','overtake') and p.get('Value') not in ('Default','')]
            if not keep:
                ml.children.remove(me); log.append('removed %s %s-%s'%(me.get('Name'),me.get('Start'),me.get('End')))
            else:
                for p in props:
                    if p.get('Type') in ('block','overtake') and p.get('Value')=='Disable':
                        p.set('Value','Default'); log.append('%s %s-%s: %s Disable -> Default (zone kept for blue flags)'%(me.get('Name'),me.get('Start'),me.get('End'),p.get('Type')))
        me=bxml.E('MarkupElement',[('Name','ai_override_lap'),('Start','0.00'),('End','0.9999'),('SplineName','maintrack')])
        at=bxml.E('Attributes'); a=bxml.E('Attribute',[('Type','ai_override')]); ps=bxml.E('Properties')
        for k,v in (('block','Pressure'),('overtake','Pressure'),('blue_flag','Default')):
            ps.children.append(bxml.E('Property',[('Type',k),('Value',v)]))
        a.children.append(ps); at.children.append(a); me.children.append(at); ml.children.append(me)
        log.append('added ai_override_lap 0.00-0.9999 block=Pressure overtake=Pressure')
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
        erp,name,raw=load(game,t); root,tail=bxml.loads(raw); assert bxml.dumps(root,tail)==raw
        global TRACK; TRACK=t
        log=[]; apply(root,preset,log)
        if REMOVE_LOCKUPS and preset!='none': remove_lockups(root,log)
        new=bxml.dumps(root,tail)
        base=os.path.join(out,t+'_common.trackmarkup')
        open(base+'.bxml','wb').write(new); open(base+'.xml','w').write(bxml.toxml(root))
        try:
            import erp_patch; open(base+'.zst','wb').write(erp_patch.zcompress(new))  # lets install run without zstd
        except Exception as e: print('note: no .zst written (%s)'%e)
        rel=os.path.relpath(erp,game).replace(os.sep,'/')
        summary.append('%s\t%s\t%s\t%d changes'%(t,rel,name,len(log)))
        open(os.path.join(out,t+'_changes.txt'),'w').write('\n'.join(log)+'\n')
    open(os.path.join(out,'manifest.tsv'),'w').write('\n'.join(summary)+'\n'); print('\n'.join(summary))
