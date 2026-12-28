"""Promote only signed Windows installers. Never execute files from the transfer."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from verify import number, verify

repo = 'MarcusTr98/USB-Sentry-Download'
files = ['Setup.exe', 'Setup.exe.sha256', 'version.json']


def gh(*args):
    return subprocess.check_output(['gh', *args], text=True)


def check(folder, tag):
    if sorted(p.name for p in folder.iterdir()) != sorted(files):
        raise ValueError('Unexpected files in transfer')
    meta = verify(tag, (folder / 'version.json').read_bytes())
    hashes = {name: 'sha256:' + hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in files}
    if hashes['Setup.exe'] != 'sha256:' + meta['Sha256']:
        raise ValueError('Installer hash mismatch')
    if (folder/'Setup.exe.sha256').read_text() != meta['Sha256'] + '  Setup.exe\n':
        raise ValueError('Checksum file mismatch')
    return hashes


def promote(folder, tag):
    hashes = check(folder, tag)
    pages = json.loads(gh('api', '--paginate', '--slurp', f'repos/{repo}/releases?per_page=100'))
    releases = {r['tag_name']: r for page in pages for r in page}
    if any(number(t) > number(tag) for t, r in releases.items()
           if not r['draft'] and t.startswith('v2.') and '-preview.' in t):
        print('A newer release is already public.')
        return
    release = releases.get(tag)
    if not release:
        notes = json.loads((folder/'version.json').read_text()).get('Notes', '')
        intro = '### Có gì mới?\n\n' + ''.join('- '+line+'\n' for line in notes.splitlines()) + '\n' if notes else ''
        body = dict(tag_name=tag, target_commitish='main', draft=True, prerelease=True,
                    name='USB Sentry ' + tag,
                    body=intro + 'Tải Setup.exe cho Windows 10 22H2 hoặc 11 x64. Đã kèm .NET. '
                         'Rút USB và điện thoại, thoát bản cũ trước khi cài. USB lạ có thể khóa màn hình '
                         'và ngắt mạng. Tránh dùng qua Remote Desktop. Bản thử nghiệm chưa ký Authenticode.')
        release = json.loads(subprocess.check_output(
            ['gh','api',f'repos/{repo}/releases','--input','-'],input=json.dumps(body).encode()))
    endpoint = f"repos/{repo}/releases/{release['id']}"
    if release['draft']:
        if release['target_commitish'] != 'main':
            raise ValueError('Unexpected release target')
        gh('release', 'upload', tag, *(str(folder/name) for name in files), '-R', repo, '--clobber')
    assets = json.loads(gh('api', endpoint))['assets']
    if len(assets) != len(files) or {a['name']: a['digest'] for a in assets} != hashes:
        raise ValueError('GitHub release assets do not match verified files')
    if release['draft']:
        gh('api', endpoint, '--method', 'PATCH', '-F', 'draft=false')
    # Run from main, the only branch authorized for the Pages environment.
    gh('workflow', 'run', 'pages.yml', '--ref', 'main', '-R', repo)


if __name__ == '__main__':
    promote(Path('transfer'), sys.argv[1])
