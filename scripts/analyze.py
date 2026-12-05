"""Short-cycling report from emoncms data. Usage: analyze.py START END
Compressor 'run' = power above compressor_on_w (config.json). Hot-water runs excluded from space-heating stats.
Prints: daily table, and short-run share by 3-hour block, with change-log dates marked."""
import sys,json,datetime as dt
from collections import defaultdict
from common import ROOT,config,changelog_dates,outdoor_on
S,E=sys.argv[1],sys.argv[2]; CFG=config()
L=lambda n:json.load(open(ROOT/'data'/f'em_{n}_{S}_{E}.json'))
def ff(a):
    o=[];l=None
    for t,v in a:
        if v is not None:l=v
        o.append(l)
    return o
pw,dhw=L('pw'),ff(L('dhw')); od=outdoor_on([t for t,_ in pw])
runs=[];st=None
for i,(t,v) in enumerate(pw):
    on=v is not None and v>CFG['compressor_on_w']
    if on and st is None: st=(t,dhw[i],od[i])
    if not on and st is not None and v is not None:
        runs.append((st[0],(t-st[0])/60000,st[1],st[2]));st=None
day=defaultdict(list); blk=defaultdict(lambda:[0,0]); odd=defaultdict(list)
for t,d,dh,o in runs:
    if dh: continue
    x=dt.datetime.fromtimestamp(t/1000,dt.timezone.utc); k=x.date().isoformat()
    day[k].append(d); b=blk[x.hour//3*3]; b[0]+=1; b[1]+=d<=CFG['short_run_min']
for t,v in zip(pw,od):
    if v is not None: odd[dt.datetime.fromtimestamp(t[0]/1000,dt.timezone.utc).date().isoformat()].append(v)
chg=changelog_dates()
print('date        outdoor starts  short  mean-run  note')
for k in sorted(day):
    r=day[k]; o=odd.get(k,[0])
    print(k,'%6.1f'%(sum(o)/len(o)),'%6d'%len(r),'%5d'%sum(x<=CFG['short_run_min'] for x in r),'%8.1f'%(sum(r)/len(r)),' <-- change' if k in chg else '')
print('\n3h block  starts  %short')
for h in sorted(blk): print('%02d-%02d  %7d  %5.0f%%'%(h,h+3,blk[h][0],100*blk[h][1]/blk[h][0]))
