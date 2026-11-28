"""Download raw metro data from Wikidata into ./raw (CSV)."""
import csv, io, os, sys, time, urllib.parse, urllib.request
RAW = os.path.join(os.path.dirname(__file__), '..', 'raw')
UA = 'MetroGuideDataBot/1.0 (personal open-data project)'
CLS = 'wd:Q928830'

def q(query, tries=5):
    url = 'https://query.wikidata.org/sparql?' + urllib.parse.urlencode({'query': query})
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'Accept': 'text/csv', 'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read().decode('utf-8')
        except Exception as e:
            print('retry', i, e, file=sys.stderr); time.sleep(30 * (i + 1))
    raise SystemExit('Wikidata query failed')

def save(name, text):
    open(os.path.join(RAW, name), 'w', encoding='utf-8').write(text)
    print(name, text.count('\n'), 'rows')

os.makedirs(RAW, exist_ok=True)
ST = f'?s wdt:P31 ?c . ?c wdt:P279* {CLS} .'
save('edges.csv', q(f'SELECT ?s ?adj ?line WHERE {{ ?s p:P197 ?st . ?st ps:P197 ?adj . OPTIONAL {{ ?st pq:P81 ?line }} {ST} }}'))
save('stations.csv', q(f'SELECT ?s ?coord ?en ?ru WHERE {{ {ST} ?s wdt:P197 [] . ?s wdt:P625 ?coord . OPTIONAL {{ ?s rdfs:label ?en FILTER(lang(?en)="en") }} OPTIONAL {{ ?s rdfs:label ?ru FILTER(lang(?ru)="ru") }} }}'))
save('stline.csv', q(f'SELECT ?s ?line WHERE {{ {ST} ?s wdt:P197 [] . ?s wdt:P81 ?line }}'))
save('status.csv', q(f'SELECT ?x ?state ?start WHERE {{ {{ ?x wdt:P31 ?c . ?c wdt:P279* {CLS} . ?x wdt:P197 [] . }} UNION {{ ?s wdt:P31 ?c2 . ?c2 wdt:P279* {CLS} . ?s wdt:P81 ?x . }} OPTIONAL {{ ?x wdt:P5817 ?state }} OPTIONAL {{ ?x wdt:P729 ?start }} FILTER(BOUND(?state) || BOUND(?start)) }}'))
save('cities.csv', q('SELECT ?c ?coord ?pop ?en ?ru WHERE { ?c wdt:P1082 ?pop . FILTER(?pop > 200000) ?c wdt:P31/wdt:P279* wd:Q515 . ?c wdt:P625 ?coord . OPTIONAL { ?c rdfs:label ?en FILTER(lang(?en)="en") } OPTIONAL { ?c rdfs:label ?ru FILTER(lang(?ru)="ru") } }'))
lines = set()
for fn in ('edges.csv', 'stline.csv'):
    for r in csv.DictReader(open(os.path.join(RAW, fn), encoding='utf-8')):
        if r['line']: lines.add(r['line'].rsplit('/', 1)[1])
ids = sorted(lines); out = []
for i in range(0, len(ids), 400):
    chunk = ' '.join('wd:' + x for x in ids[i:i + 400])
    t = q(f'SELECT ?l ?en ?ru ?color ?net ?inst WHERE {{ VALUES ?l {{ {chunk} }} OPTIONAL {{ ?l rdfs:label ?en FILTER(lang(?en)="en") }} OPTIONAL {{ ?l rdfs:label ?ru FILTER(lang(?ru)="ru") }} OPTIONAL {{ ?l wdt:P465 ?color }} OPTIONAL {{ ?l wdt:P16 ?net }} OPTIONAL {{ ?l wdt:P31 ?inst }} }}').splitlines()
    out += t if i == 0 else t[1:]
save('lineinfo.csv', '\n'.join(out) + '\n')
