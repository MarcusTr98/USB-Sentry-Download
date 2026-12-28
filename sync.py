"""Build the website feed from verified public releases only."""
import json, subprocess, re, datetime
from verify import verify, number, TAG
from pathlib import Path
from history import update_history

destination='MarcusTr98/USB-Sentry-Download'
def gh(*cmd):
    return subprocess.check_output(['gh',*cmd])
def releases(repo):
    rows=json.loads(gh('api','--paginate','--slurp',f'repos/{repo}/releases?per_page=100'))
    return {r['tag_name']:r for page in rows for r in page if not r['draft'] and TAG.fullmatch(r['tag_name'])}
def download(repo,tag,filename):
    return gh('release','download',tag,'-R',repo,'-p',filename,'-O','-')
def asset(row):
    return next(a for a in row['assets'] if a['name']=='Setup.exe')
public=releases(destination)
tag=max(public,key=number)
meta=verify(tag,download(destination,tag,'version.json'))
if asset(public[tag]).get('digest')!='sha256:'+meta['Sha256']: raise ValueError('Invalid public installer')
today=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).date().isoformat()
published=datetime.datetime.fromisoformat(public[tag]['published_at'].replace('Z','+00:00')).astimezone(datetime.timezone(datetime.timedelta(hours=7))).date().isoformat()
stats={k:asset(v)['download_count'] for k,v in sorted(public.items(),key=lambda x:number(x[0]),reverse=True)}
path=Path('site/stats.json')
previous=json.loads(path.read_text()) if path.exists() else {}
history=previous.get('history',{})
history[today]=sum(stats.values())
path.write_text(json.dumps(dict(tag=tag,published=published,size=asset(public[tag])['size'],counts=stats,history=history),indent=2)+'\n')
Path('site/version.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')

# Keep the static fallback current for visitors without JavaScript.
html=Path('site/index.html')
text=html.read_text()
text=TAG.sub(tag, text)
rows=update_history(public, meta, lambda t: download(destination,t,'version.json'))
start='<!-- release-list -->'
end='<!-- /release-list -->'
text=text[:text.index(start)+len(start)]+'\n'+rows+'\n'+text[text.index(end):]
text=re.sub(r'(<a id="version"[^>]+>)[^<]+', lambda m: m[1]+tag.replace('-preview.', ' thử nghiệm '), text)
text=re.sub(r'<time id="published"[^>]+>[^<]+', f'<time id="published" datetime="{published}">' + '/'.join(reversed(published.split('-'))), text)
size=f"{asset(public[tag])['size']/1e6:.1f}".replace('.', ',')
text=re.sub(r'<span id="size">[^<]+', f'<span id="size">{size} MB', text)
html.write_text(text)
