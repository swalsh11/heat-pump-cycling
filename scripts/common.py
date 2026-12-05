import json,pathlib
ROOT=pathlib.Path(__file__).resolve().parent.parent
def env():
    e={}
    for l in (ROOT/'.env').read_text().splitlines():
        if '=' in l and not l.startswith('#'): k,v=l.split('=',1); e[k]=v
    return e
def config():
    p=ROOT/'config.json'
    if not p.exists(): raise SystemExit('config.json missing: copy config.example.json and edit it (see README)')
    return json.load(open(p))
def changelog_dates():
    p=ROOT/'changelog.md'
    return [l[:10] for l in p.read_text().splitlines() if l[:2]=='20'] if p.exists() else []

import glob,bisect
def merged(prefix):
    """Merge every data/<prefix>_*.json (list of [ms,value]) into one sorted list."""
    m={}
    for f in glob.glob(str(ROOT/'data'/f'{prefix}_*.json')):
        for t,v in json.load(open(f)):
            if v is not None or t not in m: m[t]=v
    return sorted(m.items())
def ffill(a):
    o=[];l=None
    for t,v in a:
        if v is not None:l=v
        o.append(l)
    return o
def outdoor_on(ts):
    """Outdoor temperature aligned to timestamps ts (ms). Uses Home Assistant history (data/ha_od_*.json)
    when present - it updates far more often than the emoncms feed - else the emoncms 'od' feed."""
    src=merged('ha_od') or merged('em_od')
    keys=[t for t,_ in src]; vals=ffill(src)
    out=[]
    for t in ts:
        i=bisect.bisect_right(keys,t)-1
        out.append(vals[i] if i>=0 else None)
    return out
