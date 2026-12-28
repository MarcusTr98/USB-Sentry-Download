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


def verify(tag, raw):
    number(tag)
    data = json.loads(raw)
    if set(data) != {'Tag', 'Sha256', 'Signature'} or data['Tag'] != tag or not re.fullmatch('[a-f0-9]{64}', data['Sha256']):
        raise ValueError('Invalid metadata')
    with tempfile.NamedTemporaryFile() as signature:
        signature.write(base64.b64decode(data['Signature'], validate=True))
        signature.flush()
        subprocess.run(['openssl', 'dgst', '-sha256', '-verify', 'public.pem',
                        '-signature', signature.name],
                       input=(tag+'\n'+data['Sha256']+'\n').encode(), check=True)
    return data
