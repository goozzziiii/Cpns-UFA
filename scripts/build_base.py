"""Generate public formation assets from V10 HTML and optional curated workbook."""
import argparse,json,re,pathlib,ast
p=argparse.ArgumentParser();p.add_argument('--html',required=True);p.add_argument('--workbook');p.add_argument('--kementan-json');p.add_argument('--out',default='data/formations.js');a=p.parse_args()
s=pathlib.Path(a.html).read_text()
base=json.loads(re.search(r'const rows=(\[.*?\]),market=',s,re.S).group(1))
market=ast.literal_eval(re.search(r',market=(\[.*?\]);',s,re.S).group(1))
for r in base:r.update(dataset='kimia',education='S1 Kimia / umum (cakupan V10; prodi lengkap belum diverifikasi)',origin='Database V10')
extra=[]
if a.workbook:
 import openpyxl
 w=openpyxl.load_workbook(a.workbook,read_only=True,data_only=True)
 aliases={'KEMENDIKBUD':'Kementerian Pendidikan Dasar dan Menengah','KEMENDIKSAINTEK':'Kementerian Pendidikan Tinggi, Sains, dan Teknologi','KEMENPENSAINTEK':'Kementerian Pendidikan Tinggi, Sains, dan Teknologi','KEMENHUT':'Kementerian Kehutanan','KEMENHAM':'Kementerian Hak Asasi Manusia','KEMEN HUKUM':'Kementerian Hukum','BPK':'BPK','KKP':'Kementerian Kelautan dan Perikanan','BKKBN':'BKKBN'}
 inst=None;seen=set()
 for row in w.worksheets[0].iter_rows(values_only=True):
  if len(row)<6:continue
  if row[1] and isinstance(row[1],str):inst=aliases.get(row[1].strip().upper(),row[1].strip())
  if not inst or not (row[2] and row[3] and row[4]) or not isinstance(row[5],(int,float)) or row[5]<1 or row[5]%1:continue
  job,unit,edu=[' '.join(str(x).split()) for x in row[2:5]]
  key=(inst,job.upper(),unit.upper(),edu.upper(),int(row[5]))
  if key in seen:continue
  seen.add(key)
  extra.append(dict(id=10001+len(extra),inst=inst,job=job,unit=unit,q=int(row[5]),dataset='workbook',education=edu,origin='Workbook perencanaan (belum verifikasi resmi)'))
if a.kementan_json:extra+=json.loads(pathlib.Path(a.kementan_json).read_text())
out=pathlib.Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
out.write_text('const FORMATIONS = '+json.dumps(base+extra,ensure_ascii=False,separators=(',',':'))+';\nconst MARKET = '+json.dumps(market,ensure_ascii=False,separators=(',',':'))+';\n')
print('Base:',len(base),'Workbook:',len(extra))
