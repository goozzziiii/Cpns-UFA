#!/usr/bin/env python3
"""Optional local Drive downloader. Run only with OAuth consent and access rights.
Store all credentials, source manifest, and downloaded files OUTSIDE the public repo."""
import argparse,json,pathlib,os
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
P=pathlib.Path
SCOPES=['https://www.googleapis.com/auth/drive.readonly']
def main():
 p=argparse.ArgumentParser();p.add_argument('--manifest',required=True);p.add_argument('--client-secret',required=True);p.add_argument('--token',required=True);p.add_argument('--raw',required=True);a=p.parse_args()
 token=P(a.token);token.parent.mkdir(parents=True,exist_ok=True);creds=Credentials.from_authorized_user_file(str(token),SCOPES) if token.exists() else None
 if not creds or not creds.valid:
  if creds and creds.expired and creds.refresh_token:creds.refresh(Request())
  else:creds=InstalledAppFlow.from_client_secrets_file(a.client_secret,SCOPES).run_local_server(port=0)
  token.write_text(creds.to_json());os.chmod(token,0o600)
 service=build('drive','v3',credentials=creds);raw=P(a.raw);raw.mkdir(parents=True,exist_ok=True)
 failures=[]
 manifest=json.loads(P(a.manifest).read_text())
 for x in manifest:
  suffix='.xlsx' if x['mime'].endswith('spreadsheetml.sheet') else '.pdf'
  if x['mime'] not in ('application/pdf','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'):continue
  dest=raw/(x['id']+suffix);tmp=dest.with_suffix('.part')
  if dest.exists() and dest.stat().st_size==int(x['size']):continue
  try:
   request=service.files().get_media(fileId=x['id'],supportsAllDrives=True)
   with tmp.open('wb') as stream:
    download=MediaIoBaseDownload(stream,request,chunksize=8*1024*1024)
    done=False
    while not done:_,done=download.next_chunk(num_retries=3)
   if tmp.stat().st_size!=int(x['size']):raise ValueError('Source size changed; review snapshot.')
   tmp.replace(dest); print('OK',x['title'],flush=True)
  except Exception as e:failures.append((x['title'],type(e).__name__));print('FAILED',x['title'],type(e).__name__,flush=True)
 if failures:raise SystemExit('Some sources failed. Check access/snapshot; do not treat as complete.')
if __name__=='__main__':main()
