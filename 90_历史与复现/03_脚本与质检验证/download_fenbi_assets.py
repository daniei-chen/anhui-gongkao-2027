from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import json, hashlib, mimetypes, urllib.parse, requests, sys
root=Path('.')
data=json.loads((root/'fenbi_error_pages_complete.json').read_text(encoding='utf8'))
urls=[]
for page in data['pages']:
  for q in page['questions']:
    for u in q.get('images',[])+q.get('materialImages',[]):
      if u not in urls: urls.append(u)
assets=root/'fenbi_error_assets'; assets.mkdir(exist_ok=True)
session=requests.Session(); session.headers.update({'User-Agent':'Mozilla/5.0'})
def fetch(url):
  h=hashlib.sha1(url.encode()).hexdigest()[:16]
  try:
    r=session.get(url,timeout=25)
    r.raise_for_status()
    ctype=r.headers.get('Content-Type','').split(';')[0].strip().lower()
    ext={'image/png':'.png','image/jpeg':'.jpg','image/gif':'.gif','image/webp':'.webp','image/svg+xml':'.svg'}.get(ctype)
    if not ext:
      ext=Path(urllib.parse.urlparse(url).path).suffix
      if not ext or len(ext)>8: ext=mimetypes.guess_extension(ctype or '') or '.bin'
    name=h+ext
    path=assets/name
    if not path.exists() or path.stat().st_size==0: path.write_bytes(r.content)
    return {'url':url,'local_path':f'fenbi_error_assets/{name}','content_type':ctype,'bytes':len(r.content),'status':r.status_code}
  except Exception as e:
    return {'url':url,'local_path':None,'error':repr(e),'status':getattr(locals().get('r',None),'status_code',None)}
results=[]
with ThreadPoolExecutor(max_workers=12) as ex:
  futs={ex.submit(fetch,u):u for u in urls}
  for i,f in enumerate(as_completed(futs),1):
    results.append(f.result())
    if i%100==0: print('downloaded',i,'/',len(urls))
results.sort(key=lambda x: urls.index(x['url']))
(root/'fenbi_asset_manifest.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
failed=[x for x in results if not x.get('local_path')]
print('total',len(results),'ok',len(results)-len(failed),'failed',len(failed),'bytes',sum(x.get('bytes',0) for x in results))
if failed: print(json.dumps(failed[:10],ensure_ascii=False,indent=2))
