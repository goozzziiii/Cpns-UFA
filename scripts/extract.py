#!/usr/bin/env python3
"""Extract verified score rows from BKN layout-text PDFs; publish aggregates only.
Requires pdftotext (Poppler), Python 3.10+. Raw data and caches MUST remain private.
"""
import argparse, concurrent.futures, hashlib, json, math, pathlib, re, statistics, subprocess, os, collections
P=pathlib.Path
NUM=r'\d+(?:[.,]\d+)?'
PERSON=re.compile(r'^[ \t]*(?:\d{1,6}[ \t]+)?(\d{14,20})[ \t]+',re.M)
TAIL=re.compile(r'(?<!\S)(\d{1,3})\s+(\d{1,3})\s+(\d{1,3})\s+(\d{1,3})(?=\s|$)')
def norm(s):return ' '.join(re.sub(r'[^A-Z0-9]+',' ',s.upper()).split())
def header(page, key):
    m=re.search(r'^\s*'+key+r'[ \t]*:[ \t]*([\w-]+)[ \t]+(?:-[ \t]+)?(.*?)(?:[ \t]{2,}(\d+)[ \t]*)?$',page,re.M|re.I)
    return (m[1],m[2].strip(),int(m[3]) if m[3] else None) if m else ('','',None)
def typed(x):
    try:return float(x.replace(',','.'))
    except: return None
def valid(a,b,c,t):return 0<=a<=150 and 0<=b<=175 and 0<=c<=225 and a+b+c==t and t<=550
def grade(status):return bool(re.search(r'(?:^|[/ ])L(?:$|[-/0-9 ])',status))
def parse_page(p,src):
    if not re.search(r'PENGADAAN CPNS\s+2024|CASN\s+2024',p,re.I):return []
    if 'REKAP HASIL' in p:return []
    final=bool(re.search(r'HASIL INTEGRASI SKD DAN SKB',p,re.I))
    skd=bool(re.search(r'HASIL (?:SELEKSI KOMPETENSI DASAR|SKD)',p,re.I)) and not final
    if not (final or skd):return []
    ic,inst,_=header(p,'Instansi'); jc,job,_=header(p,r'Jabatan(?: Formasi)?'); lc,loc,q=header(p,'Lokasi Formasi'); kc,cat,kq=header(p,'Jenis Formasi')
    if not ic or not jc or not lc or not kc or not inst or not job:return []
    q=kq or q
    if not q or q<1:return []
    # Keep only identifiers hashed; no personal details or raw rows returned.
    out=[]; persons=list(PERSON.finditer(p))
    for i,m in enumerate(persons):
        block=p[m.start():persons[i+1].start() if i+1<len(persons) else len(p)]
        first=block.splitlines()[0]; score=None; skb=None; status=''; passed=None
        if final and '(RINCIAN)' in p:
            v=[re.search(label+r'[^\n]*?\s{2,}(\d{1,3})(?=\s|$)',block,re.I) for label in [r'\(TWK\)',r'\(TIU\)',r'\(TKP\)']]
            if all(v):
                a,b,c=[int(x[1]) for x in v]; t=a+b+c
                # On the TIU row the report prints the original total and weighted SKD.
                nums=re.findall(NUM,v[1].string[v[1].end():].split('\n')[0]); 
                if not nums or int(float(nums[0].replace(',','.')))!=t:continue
                fm=re.search(r'Seleksi Kompetensi Bidang \(SKB\)\s*-\s*60%\s{2,}('+NUM+r')\s{2,}([^\n]+)',block,re.I)
                if fm:
                    f=typed(fm[1]); status=fm[2].strip().split()[0]; skb=(f-t/550*40)/.6 if f is not None else None
                score=(a,b,c,t)
        else:
            # Plain table: look only after participant identifier; validate exact additive score.
            for line in block.splitlines()[:5]:
                for v in TAIL.finditer(line):
                    a,b,c,t=map(int,v.groups())
                    if not valid(a,b,c,t):continue
                    rest=line[v.end():].strip().split()
                    if final:
                        if len(rest)<5:continue
                        vals=[typed(x) for x in rest[:4]]
                        if any(x is None for x in vals):continue
                        w,skb0,s,f=vals
                        if abs(w-t/550*40)>.025 or abs(s-skb0*.6)>.025 or abs(f-w-s)>.04 or not 0<=skb0<=100:continue
                        skb=skb0;status=rest[4]
                    else:
                        if not rest:continue
                        status=rest[0]
                        if not re.match(r'^(?:P(?:/L)?|TL|TH|TMS|K|L|SKD|[-])(?:[/\w-]*)$',status,re.I):continue
                    score=(a,b,c,t); break
                if score:break
        if not score or not valid(*score):continue
        if final and (skb is None or not -.05<=skb<=100.05):continue
        if final:skb=max(0,min(100,skb))
        ph=hashlib.sha256(('2024:'+m[1]).encode()).hexdigest()[:24]
        out.append(dict(key=ph,stage='final' if final else 'skd',inst=inst,job=job,cohort=':'.join([ic,jc,lc,kc]),cat=cat,q=q,twk=score[0],tiu=score[1],tkp=score[2],skd=score[3],skb=skb,passed=grade(status) if final else bool(re.match(r'P/L(?:[-/0-9]*)$',status)),status=status))
    return out
def classify(text):
    t=text.upper()
    if 'HASIL INTEGRASI SKD DAN SKB' in t:return 'historical_final'
    if 'HASIL SELEKSI KOMPETENSI DASAR' in t or 'HASIL SKD' in t:return 'historical_skd'
    if 'PERATURAN' in t and ('NOMOR' in t or 'MENTERI' in t):return 'regulatory'
    if 'PENGADAAN' in t or 'FORMASI' in t or 'KUALIFIKASI' in t:return 'formation_or_announcement'
    return 'unclassified'
def extract_one(src,raw,cache):
    f=raw/(src['id']+'.pdf'); out=cache/(src['id']+'.json')
    if not f.exists():return None
    if out.exists():
        try:return json.loads(out.read_text())
        except:pass
    # Read each file via Poppler; fail closed on malformed/unparseable documents.
    digest=hashlib.sha256()
    with f.open('rb') as fp:
        for block in iter(lambda:fp.read(1<<20),b''):digest.update(block)
    try:
        res=subprocess.run(['pdftotext','-layout',str(f),'-'],capture_output=True,check=True,timeout=180)
        pages=res.stdout.decode('utf-8','replace').split('\f'); result=[]; ntext=sum(bool(x.strip()) for x in pages)
        for p in pages:
            result+=parse_page(p,src)
        kind=classify(' '.join(pages[:12]))
        if result:kind='historical_'+('final' if any(r['stage']=='final' for r in result) else 'skd')
        item=dict(id=src['id'],title=src['title'],group=src['group'],sha256=digest.hexdigest(),kind=kind,pages=len(pages)-int(not pages[-1]),text_pages=ntext,records=result,error=None)
    except Exception as e:item=dict(id=src['id'],title=src['title'],group=src['group'],sha256=digest.hexdigest(),kind='error',pages=0,text_pages=0,records=[],error=type(e).__name__)
    tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(item,ensure_ascii=False,separators=(',',':')));tmp.replace(out);return item

def quantile(a,p):
    a=sorted(a);i=(len(a)-1)*p;j=int(i);return round(a[j]+(a[min(j+1,len(a)-1)]-a[j])*(i-j),3)
def summary(a):
    if not a:return None
    return dict(n=len(a),mean=round(statistics.mean(a),3),sd=round(statistics.stdev(a),3) if len(a)>1 else 0,p10=quantile(a,.1),p25=quantile(a,.25),p50=quantile(a,.5),p75=quantile(a,.75),p90=quantile(a,.9))
def aggregate(results,manifest):
    digests=set(); records={}; files=[]; conflicts=set()
    for f in sorted(results,key=lambda x:x['id']):
        dup=f['sha256'] in digests;digests.add(f['sha256'])
        files.append(dict(title=f['title'],group=f['group'],kind=f['kind'],pages=f['pages'],text_pages=f['text_pages'],records=len(f['records']),duplicate=dup,error=f['error']))
        if dup:continue
        for r in f['records']:
            key=(r['stage'],r['key'])
            if key in conflicts:continue
            if key in records and records[key]!=r:
                old=records[key]
                if all(old[k]==r[k] for k in ('stage','cohort','twk','tiu','tkp','skd','passed')) and (old['skb']==r['skb'] or old['skb'] is not None and r['skb'] is not None and abs(old['skb']-r['skb'])<=.05):continue
                conflicts.add(key);records.pop(key,None)
            else:records[key]=r
    groups=collections.defaultdict(list);cohorts=collections.defaultdict(list)
    for r in records.values():
        groups[(r['stage'],r['inst'],'')].append(r)
        groups[(r['stage'],r['inst'],r['job'])].append(r)
        cohorts[(r['stage'],r['cohort'])].append(r)
    def metrics(rr):
        out={k:summary([r[k] for r in rr if r[k] is not None]) for k in ('skd','twk','tiu','tkp','skb')}
        pairs=[(r['skd'],r['skb']) for r in rr if r['skb'] is not None]
        out['correlation']=round(statistics.correlation(*zip(*pairs)),4) if len(pairs)>2 and len(set(x[0] for x in pairs))>1 and len(set(x[1] for x in pairs))>1 else None
        out['n']=len(rr)
        # General category only, default reference PG for SKD. Preserve actual SKB qualification separately.
        gen=[r for r in rr if 'UMUM' in r['cat'].upper()]
        qual=[r['skd'] for r in gen if r['twk']>=65 and r['tiu']>=80 and r['tkp']>=166]
        out['qualified_skd']=summary(qual);out['qualified_rate']=round(len(qual)/len(gen),5) if gen else None
        out['general_n']=len(gen)
        out['pass_rate']=round(sum(r['passed'] for r in rr)/len(rr),5)
        return out
    # Suppress small cohorts to avoid exposing information about individual applicants.
    profiles=[]
    for k,rr in sorted(groups.items()):
        if len(rr)<20:continue
        general=[r for r in rr if 'UMUM' in r['cat'].upper()]
        profiles.append(dict(stage=k[0],inst=k[1],job=k[2],**metrics(rr),general=metrics(general) if len(general)>=20 else None))
    cohorts_stats=[]
    for k,rr in cohorts.items():
        if len(rr)<10:continue
        r=rr[0]; qs={x['q'] for x in rr}
        if len(qs)!=1:continue
        passers=[x['skd'] for x in rr if x['passed']]
        cohorts_stats.append(dict(stage=k[0],inst=r['inst'],job=r['job'],category=r['cat'],n=len(rr),quota=r['q'],ratio=round(len(rr)/r['q'],3),cutoff=min(passers) if k[0]=='skd' and len(passers)>=5 else None))
    counts=collections.Counter(r['stage'] for r in records.values()); broad={}
    for stage in ('skd','final'):
        rr=[r for r in records.values() if r['stage']==stage]
        if rr:broad[stage]=metrics(rr)
    return dict(schema=1,source_year=2024,scope='Partial verified extraction; final = SKB-stage participants only, not all applicants',documents_total=len(manifest),source_bytes=sum(x['size'] for x in manifest),documents_read=len(results),unique_documents=len(digests),duplicate_documents=len(results)-len(digests),conflicted_records=len(conflicts),records=dict(counts),profiles=profiles,cohorts=cohorts_stats,global_stats=broad,documents=files)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--manifest',required=True);ap.add_argument('--raw',required=True);ap.add_argument('--cache',required=True);ap.add_argument('--out',required=True);ap.add_argument('--jobs',type=int,default=5);args=ap.parse_args()
    m=json.loads(P(args.manifest).read_text());raw=P(args.raw);cache=P(args.cache);cache.mkdir(parents=True,exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as ex:
        results=[r for r in ex.map(lambda s:extract_one(s,raw,cache),m) if r]
    data=aggregate(results,m);o=P(args.out);o.parent.mkdir(parents=True,exist_ok=True);tmp=o.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')));tmp.replace(o)
    print(json.dumps({k:data[k] for k in ('documents_total','documents_read','unique_documents','duplicate_documents','conflicted_records','records')}),flush=True)
if __name__=='__main__':main()
