"""Mirror only signed Windows installers. Keep serving the last good release offline."""
import json, hashlib, subprocess, os, re, tempfile, datetime
from pathlib import Path

origin='MarcusTr98/USB-Sentry'
destination='MarcusTr98/USB-Sentry-Download'
def gh(*cmd):
    return subprocess.check_output(['gh',*cmd])
def releases(repo):
    rows=json.loads(gh('api','--paginate','--slurp',f'repos/{repo}/releases?per_page=100'))
    return {r['tag_name']:r for page in rows for r in page if not r['draft'] and re.fullmatch(r'v2\.\d{1,4}\.\d{1,4}-preview\.\d{1,4}',r['tag_name'])}
def number(tag):return tuple(map(int,re.findall('[0-9]+',tag)))
def download(repo,tag,filename):
    return gh('release','download',tag,'-R',repo,'-p',filename,'-O','-')
def verify(tag,raw):
    data=json.loads(raw)
    assert data['Tag']==tag and re.fullmatch('[a-f0-9]{64}',data['Sha256'])
    import base64
    with tempfile.NamedTemporaryFile() as sig:
        sig.write(base64.b64decode(data['Signature'],validate=True));sig.flush()
        subprocess.run(['openssl','dgst','-sha256','-verify','public.pem','-signature',sig.name],
            input=(tag+'\n'+data['Sha256']+'\n').encode(),check=True)
    return data
def asset(row):
    return next(a for a in row['assets'] if a['name']=='Setup.exe')
public=releases(destination)
try:
    source=releases(origin)
except subprocess.CalledProcessError:
    if not public:raise
    source={}
candidates=[t for t,r in source.items() if any(a['name']=='version.json' for a in r['assets'])]
if candidates:
    tag=max(candidates,key=number)
    if not public or number(tag)>number(max(public,key=number)):
        raw=download(origin,tag,'version.json')
        meta=verify(tag,raw)
        exe=download(origin,tag,'Setup.exe')
        digest=hashlib.sha256(exe).hexdigest()
        if digest!=meta['Sha256']: raise ValueError('Installer mismatch')
        with tempfile.TemporaryDirectory() as tmp:
            files=[]
            for name,content in [('Setup.exe',exe),('version.json',raw),('Setup.exe.sha256',(digest+'  Setup.exe\n').encode())]:
                p=Path(tmp)/name;p.write_bytes(content);files.append(str(p))
            gh('release','create',tag,*files,'-R',destination,'--prerelease','--title','USB Sentry '+tag,'--notes',
               'Bản thử nghiệm Windows x64. Chọn Setup.exe. Windows Home chỉ giám sát theo mặc định. Chưa ký Authenticode.')
        public=releases(destination)
tag=max(public,key=number)
meta=verify(tag,download(destination,tag,'version.json'))
if asset(public[tag]).get('digest')!='sha256:'+meta['Sha256']: raise ValueError('Invalid public installer')
today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).date().isoformat()
stats={k:asset(v)['download_count'] for k,v in sorted(public.items(),key=lambda x:number(x[0]),reverse=True)}
path=Path('site/stats.json')
previous=json.loads(path.read_text()) if path.exists() else {}
history=previous.get('history',{})
history[today]=sum(stats.values())
path.write_text(json.dumps(dict(tag=tag,size=asset(public[tag])['size'],counts=stats,history=history),indent=2)+'\n')
Path('site/version.json').write_text(json.dumps(meta,indent=2)+'\n')
