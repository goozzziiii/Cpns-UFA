"""Geometry-aware parsing of the 20k-page BKN Kemenag SKD 2024 layout.
Records and cache are private. For other PDF layouts inspect column geometry first.
"""
import argparse, concurrent.futures, hashlib, json, pathlib, re
import fitz
from extract import header,valid
P=pathlib.Path
ID=re.compile(r'\d{14,20}')
def context(page):
    text=page.get_text(sort=True)
    if 'Instansi' not in text or 'Jabatan' not in text:return None
    ic,inst,_=header(text,'Instansi');jc,job,_=header(text,r'Jabatan(?: Formasi)?');lc,loc,_=header(text,'Lokasi Formasi');kc,cat,q=header(text,'Jenis Formasi')
    if not all([ic,inst,jc,job,lc,kc,cat,q]):return None
    return dict(inst=inst,job=job,cohort=':'.join([ic,jc,lc,kc]),cat=cat,q=q)
def chunk(task):
    path,start,end,cache=task
    out=P(cache)/('part-%06d.json'%start)
    if out.exists():return str(out)
    d=fitz.open(path);records=[];text_pages=0;ctx=None;ctx_found=False;unmatched=0;scoreless=0
    # Find the immediately preceding context when chunk begins on a continuation page.
    for k in range(start-1,max(-1,start-3000),-1):
        ctx=context(d[k])
        if ctx:break
    for i in range(start,end):
        page=d[i];words=page.get_text('words')
        if words:text_pages+=1
        names={w[4] for w in words}
        if 'Instansi' in names and 'Jabatan' in names:
            ctx=context(page)
        if not {'TWK','TIU','TKP','Total','Keterangan'}.issubset(names):continue
        ids=[w for w in words if ID.fullmatch(w[4]) and 50<w[0]<100]
        if not ctx:
            unmatched+=len(ids);continue
        if page.rect.width<590 or page.rect.width>600:continue
        for a in ids:
            y=(a[1]+a[3])/2
            # Column center positions measured from the actual report, not guessed scores.
            band=[w for w in words if abs((w[1]+w[3])/2-y)<2 and w[0]>360]
            vals=[]
            for center in (379,417,456,496):
                cell=[w for w in band if abs((w[0]+w[2])/2-center)<9 and re.fullmatch(r'\d{1,3}',w[4])]
                if len(cell)!=1:break
                vals.append(int(cell[0][4]))
            if len(vals)!=4 or not valid(*vals):
                scoreless+=1;continue
            st=[w[4] for w in band if 525<w[0]<570]
            if not st:continue
            status=''.join(st)
            ph=hashlib.sha256(('2024:'+a[4]).encode()).hexdigest()[:24]
            records.append(dict(key=ph,stage='skd',**ctx,twk=vals[0],tiu=vals[1],tkp=vals[2],skd=vals[3],skb=None,passed=bool(re.match(r'P/L(?:[-/0-9]*)$',status)),status=status))
    tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps({'records':records,'pages':end-start,'text_pages':text_pages,'unmatched':unmatched,'scoreless':scoreless},ensure_ascii=False,separators=(',',':')));tmp.replace(out)
    return str(out)
def main():
    p=argparse.ArgumentParser();p.add_argument('--pdf',required=True);p.add_argument('--id',required=True);p.add_argument('--cache',required=True);p.add_argument('--output',required=True);p.add_argument('--jobs',type=int,default=8);p.add_argument('--chunk',type=int,default=250);a=p.parse_args()
    d=fitz.open(a.pdf);n=len(d);d.close();P(a.cache).mkdir(exist_ok=True,parents=True)
    tasks=[(a.pdf,i,min(i+a.chunk,n),a.cache) for i in range(0,n,a.chunk)]
    with concurrent.futures.ProcessPoolExecutor(max_workers=a.jobs) as pool:
        files=[]
        for f in pool.map(chunk,tasks):files.append(f);print('chunk',len(files),'/',len(tasks),flush=True)
    r=[json.loads(P(f).read_text()) for f in files];records=[x for y in r for x in y['records']]
    data=dict(id=a.id,title='Lampiran Hasil SKD CPNS 2024.pdf',group=1,sha256=hashlib.file_digest(open(a.pdf,'rb'),'sha256').hexdigest(),kind='historical_skd',pages=n,text_pages=sum(x['text_pages'] for x in r),records=records,error=None,unmatched=sum(x['unmatched'] for x in r),scoreless=sum(x['scoreless'] for x in r))
    out=P(a.output);tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')));tmp.replace(out);print('SKD rows',len(records),'unmatched',data['unmatched'],'scoreless',data['scoreless'],flush=True)
if __name__=='__main__':main()
