"""Publish only aggregate data from private extraction cache and audited manifest."""
import argparse,json, hashlib, pathlib, re, fitz
from extract import aggregate,classify
P=pathlib.Path
p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--raw',required=True);p.add_argument('--cache',required=True);p.add_argument('--out',default='data');a=p.parse_args()
manifest=json.loads(P(a.manifest).read_text());raw=P(a.raw);cache=P(a.cache)
results=[]
for x in manifest:
 f=raw/(x['id']+('.xlsx' if x['mime'].endswith('spreadsheetml.sheet') else '.pdf'))
 path=cache/(x['id']+'.json')
 if path.exists():item=json.loads(path.read_text())
 else:item=dict(id=x['id'],title=x['title'],group=x['group'],kind='unclassified',pages=0,text_pages=0,records=[],error=None,sha256='')
 if not f.exists():continue
 if not item['sha256']:item['sha256']=hashlib.file_digest(open(f,'rb'),'sha256').hexdigest()
 # Audit type with document evidence; exclude non-CPNS selection.
 if f.suffix=='.xlsx':
  item.update(title='Workbook perencanaan formasi',kind='curated_workbook',pages=0,text_pages=0,error=None)
 else:
  try:
   d=fitz.open(f);first=' '.join(d[i].get_text() for i in range(min(3,len(d)))).upper()
   if not item['pages']:item['pages']=len(d)
   if not item['text_pages']:item['text_pages']=sum(bool(d[i].get_text().strip()) for i in range(min(3,len(d))))
   if 'PHTC KDKMP DAN KNMP' in first:
    item.update(kind='non_cpns_cat',records=[],error=None)
   elif item['records']:pass
   elif 'JADWAL CPNS' in x['title'].upper():item.update(kind='schedule',error=None)
   elif 'DOA-PEJUANG' in x['title'].upper():item.update(kind='supplemental',error=None)
   elif 'KEPUTUSAN MENTERI' in first[:2000] or 'PERATURAN' in x['title'].upper() or 'PERMENKES' in x['title'].upper():item['kind']='regulatory'
   elif '2026' in first and ('CPNS' in first or 'PENGADAAN' in first or 'FORMASI' in first):item['kind']='formation_or_announcement'
   d.close()
  except Exception as e:item['error']=item['error'] or type(e).__name__
 results.append(item)
data=aggregate(results,manifest)
data['large_skd_audit']={k:next((f.get(k,0) for f in results if f['title']=='Lampiran Hasil SKD CPNS 2024.pdf'),0) for k in ('unmatched','scoreless')}
data['coverage_note']='All supplied file headers inventoried and inspected; historical parsing is partial. Incomplete rows and non-CPNS CAT excluded. Historical records are participant-stage records. No raw participant data in public release.'
out=P(a.out);out.mkdir(parents=True,exist_ok=True)
encoded=json.dumps(data,ensure_ascii=False,separators=(',',':'))
(out/'history.json').write_text(encoded);(out/'history.js').write_text('const HISTORY = '+encoded+';\n')
print({k:data[k] for k in ('documents_total','documents_read','unique_documents','duplicate_documents','conflicted_records','records')})
print('profiles',len(data['profiles']),'cohorts',len(data['cohorts']),'SKD audit',data['large_skd_audit'])
