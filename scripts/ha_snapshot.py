"""Print current heat-pump state from Home Assistant (entities listed in config.json -> ha_entities)."""
import json,urllib.request
from common import env,config
e=env(); want=set(config()['ha_entities'])
req=urllib.request.Request(e['HA_URL']+'/api/states',headers={'Authorization':'Bearer '+e['HA_TOKEN']})
for s in json.load(urllib.request.urlopen(req,timeout=30)):
    if s['entity_id'] in want: print(s['entity_id'],s['state'],s['attributes'].get('unit_of_measurement',''))
