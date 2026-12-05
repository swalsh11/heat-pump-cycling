"""Compare short cycling between settings periods at matched outdoor temperature.
Periods come from config.json -> periods (oldest first, each with a UTC 'from'); uses all data/ files.
Outdoor temperature is taken from Home Assistant history when data/ha_od_*.json exists (see fetch_ha_outdoor.py).
Usage: compare.py [bin_width_C=2]"""
import sys,datetime as dt
from collections import defaultdict
from common import config,merged,ffill,outdoor_on
CFG=config(); W=float(sys.argv[1]) if len(sys.argv)>1 else 2
pw=merged('em_pw'); dh=ffill(merged('em_dhw'))
dhd=dict(zip([t for t,_ in merged('em_dhw')],dh))
od=outdoor_on([t for t,_ in pw])
U=lambda s:int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp()*1000)
P=sorted((U(p['from']),p['name']) for p in CFG['periods'])
def period(t):
    n=None
    for s,name in P:
        if t>=s:n=name
    return n
runs=[];st=None;dhwnow=0
for i,(t,v) in enumerate(pw):
    d=dhd.get(t); dhwnow=d if d is not None else dhwnow
    on=v is not None and v>CFG['compressor_on_w']
    if on and st is None: st=(t,dhwnow,od[i])
    if not on and st is not None and v is not None:
        if not st[1] and st[2] is not None and period(st[0]): runs.append((period(st[0]),st[2],(t-st[0])/60000))
        st=None
# hours observed per period/bin (space heating time = all time; use clock hours to give starts per 24 h)
hrs=defaultdict(float)
for i,(t,v) in enumerate(pw):
    if v is None or od[i] is None or not period(t): continue
    hrs[(period(t),int(od[i]//W*W))]+=30/3600
agg=defaultdict(list)
for p,o,d in runs: agg[(p,int(o//W*W))].append(d)
names=[n for _,n in P]
print('outdoor  period                  hours  starts/24h  short%%  mean-run(min)')
for b in sorted({k[1] for k in agg}):
    for n in names:
        v=agg.get((n,b)); 
        if not v or hrs[(n,b)]<4: continue
        print('%3d-%2d   %-22s %5.0f  %9.1f  %5.0f%%  %8.1f'%(b,b+W,n,hrs[(n,b)],len(v)/hrs[(n,b)]*24,100*sum(x<=CFG['short_run_min'] for x in v)/len(v),sum(v)/len(v)))
