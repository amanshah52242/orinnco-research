import json,re
A='/tmp/an/';src=open(A+'assemble.py').read()
ns={'re':re};exec(src[src.index("TOE={"):src.index("MAT={")],ns);nm=ns['nm']
d=json.load(open(A+'3d-anatomy/public/data/definitions.json'));l=json.load(open(A+'3d-anatomy/public/data/lexicon.json'))
ix=json.load(open(A+'index.json'));names={p[0] for k,v in ix['packs'].items() if k.startswith('human') for p in v['p']}
o={}
for k in set(d)|set(l):
    n,_=nm(k)
    if n not in names:continue
    t=d.get(k,'');u=re.search(r'https?://\S+',t);t=re.sub(r'https?://\S+','',t);t=re.sub(r'={2,}\s*([^=]+?)\s*={2,}',r'\1:',t);t=re.sub(r'\s+',' ',t).strip()
    if len(t)>420:
        c=t[:420];i=c.rfind('. ');t=c[:i+1] if i>120 else c+'…'
    e=o.setdefault(n,{})
    if t:e['d']=t
    if u:e['u']=u[0]
    if l.get(k,{}).get('la'):e['la']=l[k]['la']
json.dump(dict(sorted(o.items())),open('/home/claude/orinnco-research/docs/body/data/wiki.json','w'),ensure_ascii=False,separators=(',',':'));print(len(o))
