"""Compare race logger runs: averages per track and label (e.g. stock vs open), plus totals.
usage: python compare_runs.py [logs dir]   -> prints a table and writes logs/comparison.md"""
import json,glob,os,sys
here=os.path.dirname(os.path.abspath(__file__)); logs=sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(here),'logs')
M=[('contacts_AI_AI','AI-AI contacts (damage)'),('contacts_AI_player','AI-you contacts (damage)'),('collision_penalties_AI_AI','AI-AI collision penalties'),
   ('collision_penalties','All collision penalties'),('overtakes_after_lap1','Overtakes after lap 1'),('overtakes_AI_AI','AI-AI overtakes'),
   ('battles_1lap','Battles lasting a lap'),('side_by_side_seconds','Side-by-side seconds'),('solo_damage','Solo damage (walls, kerbs)'),('retirements','Retirements'),
   # logger v3: AI-only versions (anything involving the player car left out) and flashback count
   ('overtakes_after_lap1_AI_AI','AI-AI overtakes after lap 1'),('battles_1lap_AI_AI','AI-AI battles lasting a lap'),
   ('side_by_side_seconds_AI_AI','AI-AI side-by-side seconds'),('solo_damage_AI','AI solo damage'),('flashbacks','Flashbacks (player)'),
   # logger v4: lap-time pace (seconds); used to see what the AI Difficulty slider does to AI speed
   ('ai_lap_median_s','AI median lap (s)'),('ai_lap_best_s','AI best lap (s)'),('ai_driver_median_spread_s','AI pace spread, slowest-fastest driver (s)'),
   ('ai_driver_median_stdev_s','AI pace stdev between drivers (s)'),
   # logger v5: passes that are not just pit-stop position changes
   ('overtakes_real_AI_AI','AI-AI passes on track (no pit stops, after lap 1)'),('contacts_AI_AI_lap1','AI-AI contacts on lap 1')]
runs={}
for f in glob.glob(os.path.join(logs,'*_summary.json')):
    s=json.load(open(f)); lab=s.get('label','?')
    if lab in ('loadtest','test'): continue
    runs.setdefault(lab,{}).setdefault(s.get('track','?'),[]).append(s)
labels=sorted(runs,key=lambda l:('stock' not in l,l))
if not labels: print('No runs yet in',logs); sys.exit()
tracks=sorted({t for l in runs for t in runs[l]})
V2={'battles_1lap','side_by_side_seconds'}  # changed definition in logger v2; older runs left out
V4={'ai_lap_median_s','ai_lap_best_s','ai_driver_median_spread_s','ai_driver_median_stdev_s'}  # only logger v4+ records lap times
V5={'overtakes_real_AI_AI','contacts_AI_AI_lap1'}  # only logger v5+
def avg(lst,k):
    if k in V2: lst=[x for x in lst if x.get('logger_version',1)>=2]
    if k in V4|V5: lst=[x for x in lst if x.get(k) is not None]
    v=[x.get(k,0) for x in lst]; return sum(v)/len(v) if v else None
out=['# Race logger comparison','','Values are averages per race. Runs per label and track: '+', '.join('%s %s=%d'%(l,t,len(runs[l].get(t,[]))) for l in labels for t in tracks),'']
for scope in tracks+['ALL TRACKS']:
    out.append('## '+scope); out.append('| Measure | '+' | '.join(labels)+(' | change' if len(labels)>1 else '')+' |'); out.append('|---'*(len(labels)+1+(len(labels)>1))+'|')
    for k,name in M:
        vals=[]
        for l in labels:
            lst=[x for t in runs[l] for x in runs[l][t]] if scope=='ALL TRACKS' else runs[l].get(scope,[])
            vals.append(avg(lst,k))
        cells=['-' if v is None else '%.1f'%v for v in vals]
        ch=''
        if len(labels)>1 and vals[0] not in (None,0) and vals[-1] is not None: ch=' | %+.0f%%'%((vals[-1]-vals[0])/vals[0]*100)
        elif len(labels)>1: ch=' | '
        out.append('| %s | %s%s |'%(name,' | '.join(cells),ch))
    out.append('')
txt='\n'.join(out); print(txt); open(os.path.join(logs,'comparison.md'),'w',encoding='utf-8').write(txt)
