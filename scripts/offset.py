"""Madoka offset = logged flow_setpoint - curve(OAT), curve in force at the time. Space heating only (DHW off, state==1).
Usage: offset.py   (uses data/ files from fetch_emoncms.py; merges overlapping ranges)"""
import json,glob,datetime as dt
from collections import defaultdict
from common import ROOT,config,outdoor_on
def load(n):
    m={}
    for f in glob.glob(str(ROOT/'data'/f'em_{n}_*.json')):
        for t,v in json.load(open(f)):
            if v is not None or t not in m: m[t]=v
    return sorted(m.items())
def ff(a):
    o=[];l=None
    for t,v in a:
        if v is not None:l=v
        o.append(l)
    return o
sp=load('sp'); ts=[t for t,_ in sp]
def aligned(n):
    d=dict(load(n)); return ff([(t,d.get(t)) for t in ts])
dh,stt,pw=aligned('dhw'),aligned('state'),aligned('pw'); od=outdoor_on(ts)
U=lambda s:int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp()*1000)  # times are UTC
CFG=config()
CURVES=[(U(c['from']),(c['cold_at_minus10'],c['warm_at_plus20'])) for c in sorted(CFG['curves'],key=lambda c:c['from'])]
def curve(t,o):
    c=[x for s,x in CURVES if t>=s][-1]; o=max(-10,min(20,o))
    return c[0]+(o+10)*(c[1]-c[0])/30
rows=[]
for i,(t,s) in enumerate(sp):
    if s is None or od[i] is None or dh[i] or stt[i]!=1: continue
    rows.append((t,s-curve(t,od[i]),od[i],pw[i]))
by=defaultdict(list)
for t,off,o,p in rows: by[dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).date().isoformat()].append(off)
print('date        n   mean   p5    p95   %|off|>=4.5  %|off|>=9.5')
for k in sorted(by):
    v=sorted(by[k]);n=len(v)
    if n<50: continue
    print(k,'%5d'%n,'%+5.1f'%(sum(v)/n),'%+5.1f'%v[int(.05*n)],'%+5.1f'%v[int(.95*n)],'%8.0f%%'%(100*sum(abs(x)>=4.5 for x in v)/n),'%10.0f%%'%(100*sum(abs(x)>=9.5 for x in v)/n))
