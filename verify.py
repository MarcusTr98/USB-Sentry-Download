"""Shared release checks for incoming binaries and the public Pages feed."""
import base64
import json
import re
import subprocess
import tempfile

TAG = re.compile(r'v2\.\d{1,4}\.\d{1,4}-preview\.\d{1,4}')


def number(tag):
    if not TAG.fullmatch(tag):
        raise ValueError('Invalid release tag')
    return tuple(map(int, re.findall('[0-9]+', tag)))


def check_signature(payload, encoded):
    with tempfile.NamedTemporaryFile() as signature:
        signature.write(base64.b64decode(encoded, validate=True))
        signature.flush()
        subprocess.run(['openssl', 'dgst', '-sha256', '-verify', 'public.pem',
                        '-signature', signature.name],
                       input=payload.encode(), check=True, stdout=subprocess.DEVNULL)


def verify(tag, raw):
    number(tag)
    if len(raw) > 8192:
        raise ValueError('Metadata exceeds client limit')
    data = json.loads(raw)
    fields = {'Tag', 'Sha256', 'Signature'}
    if set(data) not in (fields, fields | {'Notes', 'NotesSignature'}) or data['Tag'] != tag or not re.fullmatch('[a-f0-9]{64}', data['Sha256']):
        raise ValueError('Invalid metadata')
    payload = tag+'\n'+data['Sha256']+'\n'
    check_signature(payload, data['Signature'])
    if 'Notes' in data:
        notes = data['Notes']
        lines = notes.split('\n')
        if len(lines) > 5 or not all(0 < len(s) <= 160 and s.strip() == s and s.isprintable() for s in lines):
            raise ValueError('Invalid release notes')
        check_signature(payload + notes + '\n', data['NotesSignature'])
    return data
