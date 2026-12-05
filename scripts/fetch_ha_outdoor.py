"""Fetch outdoor temperature history from Home Assistant. Usage: fetch_ha_outdoor.py START END  (YYYY-MM-DD, UTC)
Entity comes from config.json -> ha_outdoor_entity. Saved to data/ha_od_START_END.json as [ms, value]."""
import sys,json,datetime as dt,urllib.request
from common import ROOT,env,config
e=env(); ent=config()['ha_outdoor_entity']
s=dt.datetime.fromisoformat(sys.argv[1]); end=dt.datetime.fromisoformat(sys.argv[2]); out=[]
while s<end:
    u=f"{e['HA_URL']}/api/history/period/{s:%Y-%m-%dT00:00:00}+00:00?end_time={s:%Y-%m-%dT23:59:59}%2B00:00&filter_entity_id={ent}&minimal_response&no_attributes"
    d=json.load(urllib.request.urlopen(urllib.request.Request(u.replace('+00:00','%2B00:00',1),headers={'Authorization':'Bearer '+e['HA_TOKEN']}),timeout=60))
    for r in (d[0] if d else []):
        try: out.append([int(dt.datetime.fromisoformat(r['last_changed']).timestamp()*1000),float(r['state'])])
        except (ValueError,KeyError): pass
    s+=dt.timedelta(days=1)
(ROOT/'data'/f'ha_od_{sys.argv[1]}_{sys.argv[2]}.json').write_text(json.dumps(out)); print(len(out),'points')
