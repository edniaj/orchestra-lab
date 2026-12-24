"""Cold process, one application revision, private in-memory Tryton database."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import warnings

# Database, source overlays and test selection exist only for this invocation.
cfg = json.loads(Path('run.json').read_bytes())
os.environ.update(DB_NAME=':memory:', DB_CACHE=os.getcwd(), USERNAME='tryton-test',
                  TRYTOND_DATABASE__URI='sqlite://', TRYTOND_TZ='UTC')
overrides = {name[:-3].replace('/', '.'):Path(name).resolve() for name in cfg['edits']}
loaded = set()


class Patches:
    @staticmethod
    def find_spec(fullname, path=None, target=None):
        if fullname in overrides:
            loaded.add(fullname)
            return importlib.util.spec_from_file_location(fullname, overrides[fullname])


sys.meta_path.insert(0, Patches)
warnings.filterwarnings('ignore',category=UserWarning)
warnings.filterwarnings('ignore',category=DeprecationWarning)
import django
from django.conf import settings
settings.configure(INSTALLED_APPS=['handoff'],DATABASES={'default':{
    'ENGINE':'django.db.backends.sqlite3','NAME':':memory:'}},USE_TZ=True,TIME_ZONE='UTC')
django.setup()
from django.db import connection
from handoff.models import Snapshot
with connection.schema_editor() as editor:
    editor.create_model(Snapshot)
from trytond.tests import test_tryton
from trytond.pool import Pool
from trytond.transaction import Transaction
from trytond import backend
if backend.name != 'sqlite' or test_tryton.DB_NAME != ':memory:':
    raise RuntimeError('Expected ephemeral SQLite')
if not test_tryton.restore_db_cache('-'.join(cfg['db_modules'])):
    raise RuntimeError('Missing private fixture database')
with Transaction().start(':memory:', 1):
    Module = Pool().get('ir.module')
    active = sorted(m.name for m in Module.search([('state','=','activated')]))
    if not set(cfg['db_modules']) <= set(active):
        raise RuntimeError('Incomplete database image')
exec(compile(Path('check_driver.py').read_bytes(),'check_driver.py','exec'),{'__name__':'__main__'})
# The Django serializer and receiver are loaded lazily during the first delivery.
for mod in loaded:
    if mod in sys.modules and Path(sys.modules[mod].__file__).resolve() != overrides[mod]:
        raise RuntimeError('Patch not loaded')
print('MODULES='+json.dumps(dict(activated=active,loaded=sorted(loaded))),flush=True)
