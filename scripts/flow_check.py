"""Three-way heat check on long steady compressor runs: heat meter vs ESPAltherma-equivalent vs electricity x design COP.

Only steady samples are used: runs >= MIN_RUN min, first SKIP_MIN min and last 2 min dropped, DHW excluded,
heat > 0 and power within +-25% of the run median (drops defrost/ramps). Per outdoor bin it reports the COP
the heat meter implies, the design COP, and the flow-reading scale that would make them agree at a given
field/lab ratio (derate). Usage: flow_check.py [bin_width_C=2] [START_ISO] [MIN_RUN_MIN=30] [SKIP_MIN=10]"""
import sys,json,bisect,statistics,datetime as dtm
from collections import defaultdict
from common import ROOT,config,merged,ffill,outdoor_on
CFG=config(); W=float(sys.argv[1]) if len(sys.argv)>1 else 2
T0=int(dtm.datetime.fromisoformat(sys.argv[2] if len(sys.argv)>2 else '2000-01-01').replace(tzinfo=dtm.timezone.utc).timestamp()*1000)
MIN_RUN=float(sys.argv[3]) if len(sys.argv)>3 else 30; SKIP=float(sys.argv[4]) if len(sys.argv)>4 else 10
ESP_RATIO=1.212   # heat meter / ESPAltherma flow ratio (memory: 14,108 samples)
D=json.load(open(ROOT/CFG.get('design_file','design/ebla06e3v3_ecodesign.json')))['points']
def curve(w,key,t):
    pts=sorted([(float(k),v[key]) for k,v in D[w].items()]); xs=[p[0] for p in pts]
    if t<=xs[0]: return pts[0][1]
    if t>=xs[-1]: return pts[-1][1]
    i=bisect.bisect_right(xs,t)-1; (x0,y0),(x1,y1)=pts[i],pts[i+1]; return y0+(y1-y0)*(t-x0)/(x1-x0)
def dcop(t,lwt):
    f=min(1,max(0,(lwt-35)/20)); return curve('W35','cop',t)*(1-f)+curve('W55','cop',t)*f
pw=dict(merged('em_pw')); hp=dict(merged('em_hp')); ft=dict(merged('em_ft'))
try: eh=dict(merged('em_esp_hp'))   # ESPAltherma's own heat_output_watts feed (config feed esp_hp), if fetched
except Exception: eh={}
_ek=sorted(eh)
def esp_at(t,tol=20000):
    i=bisect.bisect_left(_ek,t); c=[_ek[j] for j in (i-1,i) if 0<=j<len(_ek) and abs(_ek[j]-t)<=tol]
    return eh[min(c,key=lambda x:abs(x-t))] if c else None
dh=merged('em_dhw'); dhd=dict(zip([t for t,_ in dh],ffill(dh)))
ts=sorted(t for t in pw if t>=T0 and pw[t] is not None and hp.get(t) is not None and ft.get(t) is not None)
od=dict(zip(ts,outdoor_on(ts)))
runs=[];cur=[]
for t in ts:
    on=pw[t]>=CFG['compressor_on_w'] and not dhd.get(t)
    if on and (not cur or t-cur[-1]<=90000): cur.append(t)
    else:
        if cur: runs.append(cur)
        cur=[t] if on else []
if cur: runs.append(cur)
A=defaultdict(lambda:[0,0.0,0.0,0.0,0.0,0,0.0,0,0.0]); DAY=defaultdict(lambda:[0.0,0.0,0])
for r in runs:
    if (r[-1]-r[0])/60000<MIN_RUN: continue
    keep=[t for t in r if r[0]+SKIP*60000<=t<=r[-1]-120000]
    if not keep: continue
    med=statistics.median(pw[t] for t in keep)
    keep=[t for t in keep if hp[t]>0 and abs(pw[t]-med)<=0.25*med and od[t] is not None]
    if not keep: continue
    for t in keep:
        o=od[t]; a=A[int(o//W*W)]; a[0]+=1;a[1]+=hp[t];a[2]+=pw[t];a[3]+=ft[t];a[4]+=o
        v=esp_at(t)
        if v is not None: a[6]+=v; a[7]+=1; a[8]+=hp[t]
    a[5]+=1
print(f'Steady runs >= {MIN_RUN:g} min (skip first {SKIP:g} min), DHW/defrost-like samples dropped.')
print('COP: M = heat meter, E = ESPAltherma heat (own feed, else M/%.3f; paired by timestamp, the feed is sparse), D = design. Scale = flow-reading factor needed for M to equal D x derate.'%ESP_RATIO)
print('outdoor   hours runs  flowT   elec kW  heat kW   COP M    COP E   COP D   M/D   E/D   scale@derate 1.00 / 0.90 / 0.85')
tot=[0,0.0,0.0,0.0]
for b in sorted(A):
    n,h,e,f,o,nr,es,ne,hpair=A[b]
    if n<120: continue
    h/=n;e/=n;f/=n;o/=n; m=h/e; d=dcop(o,f)
    ce=m*es/hpair if ne>=60 else m/ESP_RATIO   # meter COP x (ESPAltherma heat / meter heat on the paired samples); else /1.212
    print('%3d-%2d  %6.1f %4d  %5.1f   %6.2f   %6.2f   %5.2f   %5.2f   %5.2f  %4.0f%% %4.0f%%   %5.2f / %5.2f / %5.2f'%(b,b+W,n/120,nr,f,e/1000,h/1000,m,ce,d,100*m/d,100*ce/d,d/m,0.9*d/m,0.85*d/m))
