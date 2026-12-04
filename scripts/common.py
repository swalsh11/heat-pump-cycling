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
