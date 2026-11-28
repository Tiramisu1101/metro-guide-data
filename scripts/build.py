import csv, collections, math, json, re, os
import sys
HERE=os.path.dirname(os.path.abspath(__file__))
D=os.path.join(HERE,'..','raw')
OUT=os.path.join(HERE,'..','build')
TODAY=__import__('datetime').date.today().isoformat()
Q=lambda u:u.rsplit('/',1)[-1] if u else ''
INCL={'Q15079663','Q107343049','Q1192191','Q15145537','Q105967897','Q145179','Q639030','Q106793561','Q60442637','Q187934','Q1199344','Q4826456','Q207842','Q1601555','Q160047','Q5503','Q39600690','Q2125658','Q1731711','Q520381'}
EXCL={'Q357685','Q28043022','Q64728694','Q124834336','Q858485'}
lines={}
linst=collections.defaultdict(set)
for r in csv.DictReader(open(f'{D}/lineinfo.csv',encoding='utf-8')):
    l=Q(r['l'])
    if not l: continue
    L=lines.setdefault(l,{'en':'','ru':'','color':'','net':''})
    for k in ('en','ru','color'):
        if r[k] and not L[k]: L[k]=r[k]
    if r['net'] and not L['net']: L['net']=Q(r['net'])
    if r['inst']: linst[l].add(Q(r['inst']))
states=collections.defaultdict(set);future=set()
for r in csv.DictReader(open(f'{D}/status.csv',encoding='utf-8')):
    x=Q(r['x'])
    if r['state']: states[x].add(Q(r['state']))
    if r['start'] and r['start'][:10]>TODAY: future.add(x)
closed={x for x,v in states.items() if 'Q55654238' not in v}|future
good={l for l in lines if (linst[l]&INCL) and not (linst[l]&EXCL) and l not in closed}
st={}
for r in csv.DictReader(open(f'{D}/stations.csv',encoding='utf-8')):
    s=Q(r['s']); m=re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)',r['coord'])
    if not m or s in st: continue
    st[s]={'lon':float(m[1]),'lat':float(m[2]),'en':r['en'],'ru':r['ru']}
sl=collections.defaultdict(set)
for r in csv.DictReader(open(f'{D}/stline.csv',encoding='utf-8')):
    sl[Q(r['s'])].add(Q(r['line']))
def hav(a,b):
    R=6371.0;p1,p2=math.radians(a['lat']),math.radians(b['lat'])
    dp=p2-p1;dl=math.radians(b['lon']-a['lon'])
    h=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))
edges={}
for r in csv.DictReader(open(f'{D}/edges.csv',encoding='utf-8')):
    a,b,l=Q(r['s']),Q(r['adj']),Q(r['line'])
    if a not in st or b not in st or a==b or a in closed or b in closed: continue
    if not l:
        common=(sl[a]&sl[b])&good
        if len(common)==1: l=next(iter(common))
        else: continue
    if l not in good: continue
    d=hav(st[a],st[b])
    if d>15: continue
    k=(min(a,b),max(a,b),l)
    edges[k]=d
used=set()
for a,b,l in edges: used|={a,b}
# transfers by proximity
import itertools
grid=collections.defaultdict(list)
for s in used:
    grid[(round(st[s]['lat']*200),round(st[s]['lon']*200))].append(s)
stlines=collections.defaultdict(set)
for a,b,l in edges: stlines[a].add(l); stlines[b].add(l)
transfers={}
for s in used:
    gy,gx=round(st[s]['lat']*200),round(st[s]['lon']*200)
    for dy in(-1,0,1):
        for dx in(-1,0,1):
            for t in grid[(gy+dy,gx+dx)]:
                if t<=s: continue
                d=hav(st[s],st[t])
                if d<0.5 and not (stlines[s]&stlines[t]) or d<0.12:
                    transfers[(s,t)]=d
# components
par={s:s for s in used}
def f(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
for a,b,l in edges: par[f(a)]=f(b)
for a,b in transfers: par[f(a)]=f(b)
comp=collections.defaultdict(set)
for s in used: comp[f(s)].add(s)
cities=[]
seen=set()
for r in csv.DictReader(open(f'{D}/cities.csv',encoding='utf-8')):
    c=Q(r['c'])
    if c in seen: continue
    seen.add(c)
    m=re.match(r'Point\(([-\d.eE]+) ([-\d.eE]+)\)',r['coord'])
    if not m: continue
    try: pop=float(r['pop'])
    except: continue
    cities.append({'id':c,'lon':float(m[1]),'lat':float(m[2]),'pop':pop,'en':r['en'],'ru':r['ru']})
def name_for(cent):
    best=None
    for c in cities:
        d=hav(cent,c)
        if d<35:
            score=c['pop']/(1+d/5)
            if not best or score>best[0]: best=(score,c)
    return best[1] if best else None
groups=collections.defaultdict(set)
for k,ss in comp.items():
    if len(ss)<4: continue
    cent={'lat':sum(st[s]['lat'] for s in ss)/len(ss),'lon':sum(st[s]['lon'] for s in ss)/len(ss)}
    c=name_for(cent)
    if not c: continue
    groups[c['id']]|=ss
cityinfo={c['id']:c for c in cities}
out=[]
os.makedirs(os.path.join(OUT,'cities'),exist_ok=True)
for cid,ss in groups.items():
    c=cityinfo[cid]
    ls=sorted({l for a,b,l in edges if a in ss})
    if len(ss)<6: continue
    sts=sorted(ss)
    idx={s:i for i,s in enumerate(sts)}
    lidx={l:i for i,l in enumerate(ls)}
    data={'id':cid,'en':c['en'],'ru':c['ru'] or c['en'],
      'stations':[[round(st[s]['lat'],6),round(st[s]['lon'],6),st[s]['en'] or st[s]['ru'] or s,st[s]['ru'] or st[s]['en'] or s] for s in sts],
      'lines':[[lines[l]['en'] or l,lines[l]['ru'] or lines[l]['en'] or l,lines[l]['color'] or '',lines[l]['net']] for l in ls],
      'edges':sorted([idx[a],idx[b],lidx[l],round(d,3)] for (a,b,l),d in edges.items() if a in ss),
      'transfers':sorted([idx[a],idx[b],round(d,3)] for (a,b),d in transfers.items() if a in ss and b in ss)}
    lat=[x[0] for x in data['stations']];lon=[x[1] for x in data['stations']]
    data['bbox']=[min(lat),min(lon),max(lat),max(lon)]
    json.dump(data,open(os.path.join(OUT,'cities',cid+'.json'),'w'),ensure_ascii=False,separators=(',',':'))
    out.append({'id':cid,'en':c['en'],'ru':c['ru'] or c['en'],'lat':c['lat'],'lon':c['lon'],'n':len(sts),'lines':len(ls),'bbox':data['bbox']})
out.sort(key=lambda x:x['ru'])
json.dump(out,open(os.path.join(OUT,'index.json'),'w'),ensure_ascii=False,indent=0)
print(len(out),'cities', sum(x['n'] for x in out),'stations')
