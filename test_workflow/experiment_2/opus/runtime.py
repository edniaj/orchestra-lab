"""Freeze a project-only Tryton application and run it using existing Windows check slots."""
from pathlib import Path
from hashlib import sha256
import base64
import importlib.metadata
import json
import os
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SITE = ROOT/'.benchmarks'/'opus-env'/'Lib'/'site-packages'
sys.path.insert(0, str(HERE.parent))
import local_check as sandbox

STATE = ROOT/'.benchmarks'/'opus-cache'
MANIFEST = STATE/'build.json'
INDEX = STATE/'sources.json'


def digest(data):
    return sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf8')


def package_files():
    versions = {}
    files = {}
    for d in importlib.metadata.distributions(path=[str(SITE)]):
        name = d.metadata['Name'].lower().replace('_','-')
        if name in {'pip', 'wheel', 'setuptools'}:
            continue
        versions[name] = d.version
        for entry in d.files or ():
            path = Path(entry)
            if '..' in path.parts or path.is_absolute() or '__pycache__' in path.parts:
                continue
            if path.suffix in {'.pyc','.pyo'} or 'locale' in path.parts:
                continue
            if entry.hash is None or entry.hash.mode != 'sha256':
                continue
            src = SITE/path
            if src.is_symlink() or not src.resolve().is_relative_to(SITE.resolve()):
                raise ValueError(path)
            files[path.as_posix()] = base64.urlsafe_b64decode(entry.hash.value+'==').hex()
    if versions.get('trytond') != '7.0.64':
        raise ValueError('Install the pinned Tryton stack into .benchmarks/opus-env first')
    return versions, files


def install():
    versions, files = package_files()
    req = ''.join(f'{k}=={v}\n' for k, v in sorted(versions.items()))
    lock = HERE/'requirements.lock'
    if lock.exists() and lock.read_text()!=req:
        raise ValueError('Unexpected package set')
    image = digest(canonical(files))
    cache = sandbox.LAB / ('grade-opus-' + image[:16])
    state = STATE
    state.mkdir(exist_ok=True)
    if cache.exists():
        if not (cache/'COMPLETE').exists() or (cache/'COMPLETE').read_text()!=image:
            raise ValueError('Incomplete image. Inspect the incomplete private cache before staging again.')
    else:
        cache.mkdir()
        # Only a new empty copy is made readable to the existing test principals.
        readers=[]
        for i in range(sandbox.CAPACITY):
            with sandbox.identity(i) as sid:
                readers.append(sandbox.sid_string(sid))
        sandbox.allow_read(cache,readers)
    sources = {}
    counts = {}
    for rel, expected in sorted(files.items()):
        dst = cache / rel
        data = dst.read_bytes() if dst.exists() else (SITE/rel).read_bytes()
        if digest(data)!=expected:
            raise ValueError('Wheel file mismatch: '+rel)
        if not dst.exists():
            dst.parent.mkdir(exist_ok=True,parents=True)
            dst.write_bytes(data)
        if rel.startswith('trytond/') and dst.suffix in {'.py','.xml','.rst','.cfg','.txt','.ini','.csv','.md'}:
            try:
                text = data.decode('utf8')
            except UnicodeDecodeError:
                continue
            if '\0' in text:
                continue
            sources[rel] = text
            kind = 'tests' if {'tests','test'} & set(Path(rel).parts) else dst.suffix
            counts[kind]=counts.get(kind,0)+len(text.splitlines())
    (cache/'COMPLETE').write_text(image)
    INDEX.write_bytes(canonical(sources))
    lock.write_text(req, encoding='utf8', newline='\n')
    info = dict(package_digest=image, versions=versions, source_digest=digest(INDEX.read_bytes()),
                tryton_text_files=len(sources), physical_lines=counts,
                runtime_digest=digest((sandbox.RUNTIME/'receipt.json').read_bytes()))
    (HERE/'product.json').write_bytes(json.dumps(info,indent=2,sort_keys=True).encode()+b'\n')
    MANIFEST.write_bytes(canonical({**info, 'staged':str(cache),'files':files}))
    print(len(versions),'packages',len(files),'staged files',len(sources),'Tryton text files',counts)


def verify(full=False):
    info=json.loads(MANIFEST.read_bytes())
    pin=json.loads((HERE/'product.json').read_bytes())
    if any(info[k]!=v for k,v in pin.items()) or digest(canonical(info['files']))!=pin['package_digest']:
        raise ValueError('Different application package set')
    package = sandbox.LAB/('grade-opus-'+pin['package_digest'][:16])
    if Path(info['staged'])!=package or (package/'COMPLETE').read_text()!=pin['package_digest']:
        raise ValueError('Different staged image')
    if digest((sandbox.RUNTIME/'receipt.json').read_bytes())!=pin['runtime_digest']:
        raise ValueError('Interpreter changed')
    if full:
        if digest(INDEX.read_bytes())!=pin['source_digest']:
            raise ValueError('Source catalog changed')
        original = json.loads((sandbox.RUNTIME/'receipt.json').read_bytes())['files']
        for folder,expected in [(package,info['files']),(sandbox.RUNTIME,original)]:
            for name,h in expected.items():
                if digest((folder/name).read_bytes())!=h:
                    raise ValueError(name)
    return package


if __name__=='__main__':
    if sys.argv[1:]==['--stage']:
        install()
    print('Verified', verify(full=True))
