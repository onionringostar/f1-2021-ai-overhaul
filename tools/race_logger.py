"""F1 2021 race logger for AI behaviour testing. Python 3, standard library only.
Turn on UDP telemetry in game (Settings > Telemetry Settings: UDP On, Port 20777, Format 2021,
Send Rate 20Hz or more, Broadcast Off, IP 127.0.0.1). Then run:  python race_logger.py [label]
It writes logs/<time>_<track>_<label>_events.csv and _summary.json when the race ends (or Ctrl+C).

What it measures (all inferred from telemetry, the game has no collision event in 2021):
  contact      = a car's wing/floor/sidepod/diffuser damage jumps while another car is within 6 m
  solo_damage  = damage jump with no car within 6 m (barrier, kerb, debris)
  overtake     = two cars swap race position on track (neither in the pit lane)
  side_by_side = seconds two cars above 108 km/h spend overlapped (under 4 m apart along the track, 6 m apart in space)
  battle       = adjacent cars within 0.5 s for at least one full lap after lap 1 (per pair, per stint)
  retirement   = RTMT event
  real pass (logger v5) = AI-AI overtake after lap 1 with neither car in the pits on that lap or the laps next to it, so
                 places that change hands through pit stops are left out (overtakes_real_AI_AI)
  pace (logger v4) = completed lap times per car from the lap-data packet. AI laps 2+ with no pit visit are used (lap 1 is a
                 standing start). Summary gets ai_lap_median_s, ai_lap_best_s, ai_driver_median_spread_s (slowest minus fastest
                 AI driver median) and ai_driver_median_stdev_s, so AI pace can be compared between difficulty levels.
"""
import socket, struct, sys, time, json, csv, os, math
HDR=struct.Struct('<HBBBBQfIBB'); LAP=struct.Struct('<IIHHfffBBBBBBBBBBBBBBHHB'); DMG=struct.Struct('<4f4B4B15B')
MOT=struct.Struct('<ffffff6h6f'); PART=struct.Struct('<BBBBBBB48sB')
TRACKS={0:'melbourne',1:'paul_ricard',2:'shanghai',3:'bahrain',4:'catalunya',5:'monaco',6:'montreal',7:'silverstone',8:'hockenheim',9:'hungaroring',10:'spa',11:'monza',12:'singapore',13:'suzuka',14:'abu_dhabi',15:'texas',16:'brazil',17:'austria',18:'sochi',19:'mexico',20:'baku',21:'sakhir_short',22:'silverstone_short',23:'texas_short',24:'suzuka_short',25:'hanoi',26:'zandvoort',27:'imola',28:'portimao',29:'jeddah'}
def dec(b):
    try: return b.decode('utf-8')
    except UnicodeDecodeError: return b.decode('latin-1')
CONTACT_M=6.0; DMG_STEP=2; BATTLE_GAP_S=0.5
class Logger:
    def __init__(s,label):
        s.label=label; s.events=[]; s.names={}; s.ai={}; s.pos={}; s.lap={}; s.pit={}; s.dist={}
        s.xyz={}; s.vel={}; s.dmg={}; s.laps=[]; s.pitted=set(); s.track='unknown'; s.t=0; s.sbs={}; s.close={}; s.battles={}; s.active=set(); s.done=False
    def name(s,i): return s.names.get(i,'car%d'%i)
    def kind(s,a,b):
        h=[not s.ai.get(x,1) for x in (a,b)]; return 'AI-player' if any(h) else 'AI-AI'
    def ev(s,typ,a,b=None,info=''):
        row={'time':round(s.t,2),'lap':s.lap.get(a,0),'type':typ,'car':s.name(a),'other':s.name(b) if b is not None else '','pairing':s.kind(a,b) if b is not None else '','info':info}
        s.events.append(row); print(row)
    def nearest(s,i):
        if i not in s.xyz: return None,1e9
        best=(None,1e9)
        for j,p in s.xyz.items():
            if j==i or j not in s.active: continue
            d=math.dist(p,s.xyz[i]); best=min(best,(j,d),key=lambda x:x[1])
        return best
    def handle(s,data):
        if len(data)<24: return
        fmt,maj,minr,ver,pid,uid,st,frame,pc,pc2=HDR.unpack_from(data,0); o=24
        if fmt!=2021: return
        if st<1.0 and s.t>5: return  # post-race/podium packets restart session time at 0: not a flashback, ignore
        if st<s.t-1.0 and s.t>5: s.rewind(st)
        s.t=st; s.tmax=max(getattr(s,'tmax',0),st)
        if st-getattr(s,'sbs_snap_t',-9)>=1.0: s.sbs_snap_t=st; s.sbs_hist=[h for h in getattr(s,'sbs_hist',[]) if h[0]<=st]+[(st,dict(s.sbs))]
        if pid==1 and len(data)>=24+11:
            s.track=TRACKS.get(struct.unpack_from('<b',data,24+7)[0],'unknown'); LAPLEN[s.track]=struct.unpack_from('<H',data,24+4)[0] or 5000
        elif pid==4:
            n=data[o]; o+=1
            for i in range(22):
                a,drv,net,team,my,num,nat,nm,tel=PART.unpack_from(data,o+i*56); s.ai[i]=a; s.names[i]=dec(nm.split(b'\0')[0]) or 'car%d'%i
            s.active={i for i in range(n)}
        elif pid==0:
            for i in range(22):
                v=MOT.unpack_from(data,o+i*60); s.xyz[i]=v[0:3]; s.vel[i]=math.hypot(*v[3:6])
        elif pid==2:
            new={}
            for i in range(22):
                f=LAP.unpack_from(data,o+i*43)
                if i not in s.active: continue
                if f[9]: s.pitted.add((i,f[8]))
                prevlap=s.lap.get(i)
                if prevlap is not None and f[8]==prevlap+1 and f[0]>0:  # lap prevlap just finished, f[0] is its time
                    s.laps.append((i,prevlap,f[0],round(s.t,2),(i,prevlap) in s.pitted))
                s.dist[i]=f[5]; new[i]=f[7]; s.lap[i]=f[8]; s.pit[i]=f[9]
            s.positions(new)
        elif pid==10:
            for i in range(22):
                if i not in s.active: continue
                f=DMG.unpack_from(data,o+i*39); body=f[12]+f[13]+f[14]+f[15]+f[16]+f[17]
                prev=s.dmg.get(i)
                if prev is not None and body-prev>=DMG_STEP:
                    j,d=s.nearest(i)
                    if d<=CONTACT_M: s.ev('contact',i,j,'damage +%d, %.1f m'%(body-prev,d))
                    else: s.ev('solo_damage',i,None,'damage +%d'%(body-prev))
                s.dmg[i]=body
        elif pid==3:
            code=data[o:o+4].decode(errors='replace')
            if code=='RTMT': s.ev('retirement',data[o+4])
            elif code=='PENA':
                pt,inf,veh,oth=data[o+4:o+8]
                if inf in (3,4): s.ev('collision_penalty',veh,oth if oth<22 else None,'infringement %d'%inf)
            elif code=='SEND': s.done=True
    def rewind(s,st):
        """A flashback (or restart) moved session time back: everything logged after st no longer happened."""
        dropped=[e for e in s.events if e['time']>st]
        s.events=[e for e in s.events if e['time']<=st]
        s.dropped_events=getattr(s,'dropped_events',[])+[dict(e,info='%s [dropped by rewind %.1f->%.1f]'%(e.get('info') or '',s.t,st)) for e in dropped]
        s.flashbacks=getattr(s,'flashbacks',0)+1
        snap=[h for h in getattr(s,'sbs_hist',[]) if h[0]<=st]
        s.sbs=dict(snap[-1][1]) if snap else {}
        s.sbs_hist=snap
        s.close={k:v for k,v in s.close.items() if v[0]<=st}
        s.battles={k:v for k,v in s.battles.items() if v<=st}
        s.pos={}; s.dmg={}; s.last_lap_t=st
        s.laps=[l for l in s.laps if l[3]<=st]
        print('  flashback: session time %.1f -> %.1f, dropped %d events'%(s.t,st,len(dropped)))
        s.rewinds=getattr(s,'rewinds',[])+[{'from':round(s.t,1),'to':round(st,1),'dropped':len(dropped)}]
    def human(s,i): return i is not None and not s.ai.get(i,1)
    def positions(s,new):
        for i,p in new.items():
            old=s.pos.get(i)
            if old and p<old and not s.pit.get(i):
                for j,q in new.items():
                    if j!=i and s.pos.get(j)==p and q==old and not s.pit.get(j):
                        back=[e for e in s.events[-40:] if e['type']=='overtake' and e['car']==s.name(j) and e['other']==s.name(i) and s.t-e['time']<3.0]
                        if back: s.events.remove(back[-1]); print('  (position swap reversed within 3 s, not counted)')
                        else: s.ev('overtake',i,j,'P%d->P%d'%(old,p))
        s.pos.update(new)
        dt=min(s.t-getattr(s,'last_lap_t',s.t),0.5); s.last_lap_t=s.t
        order=sorted(new,key=lambda i:new[i])
        for a,b in zip(order,order[1:]):  # a ahead of b
            if s.pit.get(a) or s.pit.get(b): continue
            gapm=s.dist.get(a,0)-s.dist.get(b,0); spd=max(s.vel.get(b,1),10)
            key=(min(a,b),max(a,b))
            if 0<=gapm and gapm/spd<BATTLE_GAP_S and s.lap.get(b,0)>1:
                st=s.close.setdefault(key,[s.t,s.dist.get(b,0)])
                if s.dist.get(b,0)-st[1]>=self_lap(s) and key not in s.battles: s.battles[key]=s.t; s.ev('battle_1lap',b,a)
            else:
                if key in s.close:
                    st=s.close.pop(key); s.battles.pop(key,None)
            if dt>0 and 0<=gapm<4 and s.vel.get(a,0)>30 and s.vel.get(b,0)>30 and a in s.xyz and b in s.xyz and math.dist(s.xyz[a],s.xyz[b])<6:
                s.sbs[key]=s.sbs.get(key,0)+dt
    def pace(s):
        """Lap-time summary. Only AI laps 2+ without a pit visit count; the player is reported separately."""
        import statistics as st
        by={}
        for i,lap,ms,_,pit in s.laps:
            if lap>=2 and not pit and ms>0: by.setdefault(i,[]).append(ms/1000.0)
        ai=[i for i in by if not s.human(i) and s.ai.get(i,1)]
        allai=[x for i in ai for x in by[i]]
        meds={i:st.median(by[i]) for i in ai if len(by[i])>=2}
        hum=[x for i in by if s.human(i) for x in by[i]]
        r={'ai_laps_counted':len(allai),'ai_lap_median_s':round(st.median(allai),3) if allai else None,
           'ai_lap_best_s':round(min(allai),3) if allai else None,
           'ai_driver_median_spread_s':round(max(meds.values())-min(meds.values()),3) if len(meds)>=2 else None,
           'ai_driver_median_stdev_s':round(st.pstdev(meds.values()),3) if len(meds)>=2 else None,
           'ai_driver_medians_s':{s.name(i):round(v,3) for i,v in sorted(meds.items(),key=lambda kv:kv[1])},
           'player_lap_median_s':round(st.median(hum),3) if hum else None}
        return r
    def real_passes(s):
        pits={(s.name(i),l+d) for i,l in s.pitted for d in (-1,0,1)}
        return sum(1 for e in s.events if e['type']=='overtake' and e['lap']>1 and e['pairing']=='AI-AI'
                   and (e['car'],e['lap']) not in pits and (e['other'],e['lap']) not in pits)
    def summary(s):
        c=lambda t,k=None:sum(1 for e in s.events if e['type']==t and (k is None or e['pairing']==k))
        return {'track':s.track,'label':s.label,'race_time_s':round(getattr(s,'tmax',s.t)),'contacts_AI_AI':c('contact','AI-AI'),'contacts_AI_player':c('contact','AI-player'),
                'solo_damage':c('solo_damage'),'overtakes':c('overtake'),'overtakes_after_lap1':sum(1 for e in s.events if e['type']=='overtake' and e['lap']>1),'overtakes_AI_AI':c('overtake','AI-AI'),'battles_1lap':c('battle_1lap'),
                'side_by_side_seconds':round(sum(s.sbs.values()),1),'retirements':c('retirement'),'collision_penalties':c('collision_penalty'),'collision_penalties_AI_AI':c('collision_penalty','AI-AI'),'laps':max(s.lap.values() or [0]),
                # AI-only versions (anything involving the player car left out) and player-involved counts
                'overtakes_after_lap1_AI_AI':sum(1 for e in s.events if e['type']=='overtake' and e['lap']>1 and e['pairing']=='AI-AI'),
                'overtakes_real_AI_AI':s.real_passes(),
                'contacts_AI_AI_lap1':sum(1 for e in s.events if e['type']=='contact' and e['lap']<=1 and e['pairing']=='AI-AI'),
                'battles_1lap_AI_AI':c('battle_1lap','AI-AI'),
                'side_by_side_seconds_AI_AI':round(sum(v for k,v in s.sbs.items() if not (s.human(k[0]) or s.human(k[1]))),1),
                'solo_damage_AI':sum(1 for e in s.events if e['type']=='solo_damage' and e['car'] not in {s.name(i) for i in s.ai if s.human(i)}),
                'player_involved':{t:c(t,'AI-player') for t in ('overtake','contact','collision_penalty','battle_1lap')},
                'flashbacks':getattr(s,'flashbacks',0),'rewinds':getattr(s,'rewinds',[]),**s.pace(),'logger_version':5}
LAPLEN={}
def self_lap(s): return LAPLEN.get(s.track,5000)

def who_holds(port):
    """Windows only: list processes bound to the UDP port."""
    try:
        import subprocess
        out=subprocess.run(['netstat','-ano','-p','UDP'],capture_output=True,text=True).stdout
        pids={l.split()[-1] for l in out.splitlines() if (':%d '%port) in l}
        names=[]
        for pid in pids:
            t=subprocess.run(['tasklist','/FI','PID eq %s'%pid,'/FO','CSV','/NH'],capture_output=True,text=True).stdout.strip()
            names.append('%s (PID %s)'%(t.split(',')[0].strip('"') if t else '?',pid))
        return names
    except Exception: return []
def open_socket(port):
    sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try:
        sock.bind(('0.0.0.0',port))
    except OSError:
        print()
        print('Port %d is already in use, so the logger cannot hear the game.'%port)
        held=who_holds(port)
        if held: print('It is held by: '+', '.join(held))
        print('Most likely an older logger window is still open, or another telemetry app (SimHub, Crew Chief, etc.).')
        print('Close it and run COLLECT_DATA.bat again.')
        print('If you want to keep the other app, set its UDP forward to port 20778 and run the logger with:  set F1_PORT=20778')
        return None
    sock.settimeout(1.0); return sock
def main():
    label=sys.argv[1] if len(sys.argv)>1 else 'run'; port=int(os.environ.get('F1_PORT','20777'))
    sock=open_socket(port)
    if sock is None: return
    L=Logger(label); print('listening on UDP',port,'- start the race. Ctrl+C to stop.')
    try:
        while not L.done:
            try: L.handle(sock.recv(2048))
            except socket.timeout: pass
    except KeyboardInterrupt: pass
    out=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'logs'); os.makedirs(out,exist_ok=True)
    base=os.path.join(out,'%s_%s_%s'%(time.strftime('%Y%m%d_%H%M'),L.track,label))
    with open(base+'_events.csv','w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=['time','lap','type','car','other','pairing','info']); w.writeheader(); w.writerows(L.events)
    if getattr(L,'dropped_events',None):  # events removed by flashbacks, kept for checking (same base name, so the kit copies it)
        with open(base+'_dropped_events.csv','w',newline='',encoding='utf-8-sig') as f:
            w=csv.DictWriter(f,fieldnames=['time','lap','type','car','other','pairing','info']); w.writeheader(); w.writerows(L.dropped_events)
    json.dump(L.summary(),open(base+'_summary.json','w'),indent=1); print(json.dumps(L.summary(),indent=1)); print('saved',base)
if __name__=='__main__': main()
