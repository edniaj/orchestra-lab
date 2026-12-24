"""Rebuild the exact Django runtime catalog, then verify on every new plan."""
from pathlib import Path
import json
import sys
import re

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'opus'))
import runtime

STATE=runtime.ROOT/'.benchmarks/tryton-v3'
DJANGO=STATE/'django.json'
INDEX=STATE/'catalog.json'
PIN=HERE/'catalog.lock.json'


def build():
    STATE.mkdir(exist_ok=True,parents=True)
    packages=runtime.sandbox.RUNTIME
    manifest=json.loads((packages/'receipt.json').read_bytes())
    repo=runtime.ROOT/'.benchmarks/django-5.2.8'
    verified={}
    for path,checksum in sorted(manifest['files'].items()):
        if path.startswith('packages/django/') and path.endswith('.py'):
            data=(packages/path).read_bytes()
            name=path[len('packages/'):]
            if runtime.digest(data)!=checksum:
                raise ValueError('Changed runtime source '+name)
            text=data.decode('utf8')
            if (repo/name).read_text(encoding='utf8')!=text.replace('\r\n','\n'):
                raise ValueError('Runtime disagrees with checkout '+name)
            verified[name]=text
    if not verified or 'VERSION = (5, 2, 8,' not in verified['django/__init__.py']:
        raise ValueError('Unexpected Django version')
    python_count=len(verified)
    for sub,suffix in [('docs','rst'),('tests','py')]:
        for file in sorted((repo/sub).rglob('*.'+suffix)):
            if file.is_symlink() or not file.resolve().is_relative_to(repo.resolve()):
                raise ValueError(file)
            key='django_checkout/'+file.relative_to(repo).as_posix()
            if len(key)>=170 or not re.fullmatch(r'(?:[a-zA-Z0-9_-]+/)+[a-zA-Z0-9_.-]+',key):
                continue
            try:
                text=file.read_text(encoding='utf8')
            except UnicodeDecodeError:
                continue
            if '\x00' not in text:
                verified[key]=text
    combined=json.loads(runtime.INDEX.read_bytes())
    metrics={'django_python_files':python_count,'django_checkout_tests_docs':len(verified)-python_count,
             'tryton_files':len(combined),'tryton_package':runtime.digest(runtime.INDEX.read_bytes())}
    combined.update(verified)
    data=runtime.canonical(combined)
    metrics.update(catalog_sha256=runtime.digest(data),catalog_bytes=len(data))
    if PIN.exists() and json.loads(PIN.read_bytes())!=metrics:
        raise ValueError('Catalog drift')
    if not PIN.exists():
        PIN.write_text(json.dumps(metrics,indent=2)+'\n',encoding='utf8')
    INDEX.write_bytes(data)
    print(metrics)


if __name__=='__main__':
    build()
