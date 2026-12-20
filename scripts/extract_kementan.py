#!/usr/bin/env python3
"""Extract the exact Kementan 2026 recap layout; reconcile report totals.
Source is the user-provided recap (secondary source), not independently verified."""
import argparse,subprocess,re,json,pathlib
ROW=re.compile(r'^\s*(.*?)\s{2,}(SMA/SMK|D3|D4|D4/S1|S1|S2|S3|Profesi)\s{2,}(Umum|Cumlaude|Disabilitas|Papua)\s+(\d+)\s*$')
UNIT=re.compile(r'^\s*(\S.*?)\s{5,}(\d+)\s*$')
PARENT=re.compile(r'^\s*(.*?)\s+-\s+([\d.,]+)\s+orang\s*$')
def extract(text):
 s=text.split('5. Rincian per unit penempatan',1)[1];parent='';unit='';rows=[];cur=None;education=False
 for line in s.splitlines():
  l=line.strip()
  if not l or 'Rekapan formasi CPNS' in l or re.match(r'Hal\.\s+\d+',l):continue
  m=ROW.match(line)
  if m:
   job,level,category,q=m.groups();cur=dict(id=30001+len(rows),inst='Kementerian Pertanian',job=job.strip(),unit=' | '.join(x for x in [parent,unit] if x),q=int(q),dataset='kementan',education='',level=level,category=category,origin='Rekap formasi Kementan 2026 (sumber sekunder; belum verifikasi resmi)')
   rows.append(cur);education=False;continue
  m=PARENT.match(line)
  if m:parent=m[1];unit='';education=False;continue
  if l.startswith('Jurusan:') and cur:
   cur['education']=l[len('Jurusan:'):].strip();education=True;continue
  m=UNIT.match(line)
  if m and m[1].upper()==m[1] and not re.search(r'\d\s+\d',m[1]):
   unit=m[1];education=False;continue
  if education and cur and not l.startswith('Dikelompokkan'):cur['education']+=' '+l
 if len(rows)!=1013 or sum(r['q'] for r in rows)!=2364:raise ValueError('Rekonsiliasi jumlah formasi dan kuota gagal')
 if any(not r['education'] or not r['unit'] for r in rows):raise ValueError('Kualifikasi atau penempatan tidak lengkap')
 return rows
def main():
 p=argparse.ArgumentParser();p.add_argument('--pdf',required=True);p.add_argument('--out',required=True);a=p.parse_args()
 t=subprocess.check_output(['pdftotext','-layout',a.pdf,'-']).decode('utf8','replace')
 r=extract(t)
 out=pathlib.Path(a.out);out.write_text(json.dumps(r,ensure_ascii=False,separators=(',',':')));print(len(r),sum(x['q'] for x in r),'seats')
if __name__=='__main__':main()
