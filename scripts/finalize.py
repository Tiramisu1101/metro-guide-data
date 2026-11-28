import json,re,os,glob
HERE=os.path.dirname(os.path.abspath(__file__))
O=os.path.join(HERE,'..','build')
DATA=os.path.join(HERE,'..','data')
import hashlib
REN={'City of Valencia':'Валенсия','Greater Mexico City':'Мехико','Seville city':'Севилья','Мадрид-сити':'Мадрид',
'Нью-Йоркская агломерация':'Нью-Йорк','Агломерация Рио-де-Жанейро':'Рио-де-Жанейро','Большой Буэнос-Айрес':'Буэнос-Айрес',
'Лионская метрополия':'Лион','Новый Тайбэй':'Тайбэй','Столичный регион':'Манила','Каукая':'Форталеза','Хайалиа':'Майами','Биньхай':'Тяньцзинь (Биньхай)'}
REN_EN={'Q244898':'Taipei','Q13580':'Manila','Q817233':'Fortaleza','Q49276':'Miami'}
DROP={'Q207030'}
cyr=re.compile('[а-яА-ЯёЁ]')
def clean(s):
    s=re.sub(r'\s*\([^)]*\)\s*$','',s).strip()
    s=re.sub(r'\s+(Station|station|MRT Station|BTS Station|metro station|Metro Station|Subway Station)$','',s).strip()
    return s
fares=json.load(open(os.path.join(HERE,'fares.json'),encoding='utf-8'))
idx=json.load(open(f'{O}/index.json',encoding='utf-8'))
new=[]
os.makedirs(f'{DATA}/cities',exist_ok=True)
versions={}
for x in idx:
    if x['id'] in DROP: continue
    d=json.load(open(f'{O}/cities/{x["id"]}.json',encoding='utf-8'))
    ru=REN.get(x['ru'],x['ru']); en=REN_EN.get(x['id'],x['en'])
    d['ru']=ru; d['en']=en
    st=[]
    for lat,lon,e,r in d['stations']:
        e2=clean(e); r2=clean(r)
        if not cyr.search(r2): r2=e2
        st.append([lat,lon,e2,r2])
    d['stations']=st
    ls=[]
    for e,r,c,net in d['lines']:
        e2=re.sub(r'\s*\([^)]*\)\s*$','',e).strip(); r2=re.sub(r'\s*\([^)]*\)\s*$','',r).strip()
        if not cyr.search(r2): r2=e2
        ls.append([e2,r2,c,net])
    d['lines']=ls
    if x['id'] in fares: d['fare']=fares[x['id']]
    txt=json.dumps(d,ensure_ascii=False,separators=(',',':'))
    # sanity: never publish a city that suddenly lost most of its stations (bad Wikidata edit)
    oldp=f'{DATA}/cities/{x["id"]}.json'
    if os.path.exists(oldp):
        old=json.load(open(oldp,encoding='utf-8'))
        if len(d['stations'])<0.7*len(old['stations']):
            print('SKIP shrink',x['id'],len(old['stations']),'->',len(d['stations'])); txt=open(oldp,encoding='utf-8').read()
    open(oldp,'w',encoding='utf-8').write(txt)
    versions[x['id']]=hashlib.sha1(txt.encode('utf-8')).hexdigest()[:12]
    new.append({'id':x['id'],'ru':ru,'en':en,'lat':x['lat'],'lon':x['lon'],'n':x['n'],'lines':x['lines'],'bbox':x['bbox'],'fare':x['id'] in fares})
new.sort(key=lambda x:x['ru'])
json.dump(new,open(f'{DATA}/index.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
json.dump({'generated':__import__('datetime').date.today().isoformat(),'cities':versions},open(f'{DATA}/versions.json','w',encoding='utf-8'),separators=(',',':'),sort_keys=True)
print(len(new))
