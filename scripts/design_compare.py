"""Measured heat output and COP against the manufacturer's design (ecodesign) curve, by outdoor temperature.
Design values are interpolated linearly in outdoor temperature between the declared test points, and in leaving-water
temperature between the W35 and W55 curves using the measured mean flow temperature in each bin.
Only space-heating samples with the compressor running are compared (DHW excluded). Heat comes from the heat-meter
feed (flow rate x delta-T), so absolute values carry the flow-sensor uncertainty - compare shapes first.
Needs data/: em_pw, em_hp, em_dhw, em_ft (fetch_emoncms.py) and ideally ha_od (fetch_ha_outdoor.py).
Usage: design_compare.py [bin_width_C=2] [START_ISO]"""
import sys,json,bisect
from collections import defaultdict
from common import ROOT,config,merged,ffill,outdoor_on
CFG=config(); W=float(sys.argv[1]) if len(sys.argv)>1 else 2
T0=int(__import__('datetime').datetime.fromisoformat(sys.argv[2] if len(sys.argv)>2 else '2000-01-01').replace(tzinfo=__import__('datetime').timezone.utc).timestamp()*1000)
_df=ROOT/CFG.get('design_file','design/ebla06e3v3_ecodesign.json')
try: _raw=json.load(open(_df))
except (OSError,ValueError) as e: sys.exit(f'cannot read design_file {_df}: {e}')
D=_raw.get('points') if isinstance(_raw,dict) else None
if not D or 'W35' not in D or len(D['W35'])<4: sys.exit(f'{_df}: needs points.W35 with at least 4 outdoor temperatures (see design/README.md)')
if 'W55' not in D:
    print('note: no W55 points in design file; estimating W55 COP as 0.65 x W35')
    D['W55']={k:{'pdh_kw':v['pdh_kw'],'cop':v['cop']*0.65} for k,v in D['W35'].items()}
def curve(w,key,t):
    pts=sorted([(float(k),v[key]) for k,v in D[w].items()])
    xs=[p[0] for p in pts]
    if t<=xs[0]: return pts[0][1]
    if t>=xs[-1]: return pts[-1][1]
    i=bisect.bisect_right(xs,t)-1; (x0,y0),(x1,y1)=pts[i],pts[i+1]
    return y0+(y1-y0)*(t-x0)/(x1-x0)
def design(t,lwt,key):
    f=min(1,max(0,(lwt-35)/20)); return curve('W35',key,t)*(1-f)+curve('W55',key,t)*f
pw=dict(merged('em_pw')); hp=dict(merged('em_hp')); ft=dict(merged('em_ft'))
dh=merged('em_dhw'); dhd=dict(zip([t for t,_ in dh],ffill(dh)))
ts=sorted(t for t in pw if t>=T0 and pw[t] is not None and hp.get(t) is not None and ft.get(t) is not None)
od=dict(zip(ts,outdoor_on(ts)))
A=defaultdict(lambda:[0,0.0,0.0,0.0,0.0])  # n, heat, elec, flowT, outdoor
for t in ts:
    o=od[t]
    if o is None or pw[t]<CFG['compressor_on_w'] or dhd.get(t): continue
    a=A[int(o//W*W)]; a[0]+=1;a[1]+=max(hp[t],0);a[2]+=pw[t];a[3]+=ft[t];a[4]+=o
print('Space heating, compressor running. Design = ecodesign curve at the same outdoor temp and mean flow temp.')
print('outdoor   hours  flowT  heat kW (meas/design)  elec kW (meas/design)  COP (meas/design)  meas/design COP')
for b in sorted(A):
    n,h,e,f,o=A[b]
    if n<360: continue          # < 3 h
    h/=n;e/=n;f/=n;o/=n
    dp=design(o,f,'pdh_kw'); dc=design(o,f,'cop')
    print('%3d-%2d  %6.1f  %5.1f   %5.2f / %5.2f        %5.2f / %5.2f       %5.2f / %5.2f      %4.0f%%'%(b,b+W,n/120,f,h/1000,dp,e/1000,dp/dc,h/e,dc,100*(h/e)/dc))
