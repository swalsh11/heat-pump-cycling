"""Fetch emoncms feeds. Usage: fetch_emoncms.py START END [feed ...]   (YYYY-MM-DD, UTC; feed names from config.json)  -> data/em_<feed>_<START>_<END>.json"""
import sys,json,datetime as dt,urllib.request
from common import ROOT,env,config
CFG=config()['emoncms']; FEEDS=CFG['feeds']; BASE=CFG['url']
key=env()['EMONCMS_KEY']
s=dt.datetime.fromisoformat(sys.argv[1]).replace(tzinfo=dt.timezone.utc); e=dt.datetime.fromisoformat(sys.argv[2]).replace(tzinfo=dt.timezone.utc)
only=sys.argv[3:]
for n,i in FEEDS.items():
    if only and n not in only: continue
    out=[];t=s
    while t<e:
        t2=min(t+dt.timedelta(days=5),e)
        u=f'{BASE}/feed/data.json?id={i}&start={int(t.timestamp()*1000)}&end={int(t2.timestamp()*1000)}&interval=30&apikey={key}'
        for a in range(4):
            try: out+=json.load(urllib.request.urlopen(u,timeout=60)); break
            except Exception as ex:
                if a==3: raise
        t=t2
    (ROOT/'data'/f'em_{n}_{sys.argv[1]}_{sys.argv[2]}.json').write_text(json.dumps(out)); print(n,len(out))
