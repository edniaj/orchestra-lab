"""Run a Django check as an isolated Windows child. No login, VM or system configuration.
Only fresh lab files and the staged software copy receive per-container read access.
"""
from pathlib import Path
import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
import msvcrt
import os
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager

LAB = Path(os.environ['LOCALAPPDATA']) / 'orchestra-2412'
RUNTIME = LAB/'e2-runtime-v1'
EXE = RUNTIME/'python.exe'
CAPACITY = 8
K = c.WinDLL('kernel32', use_last_error=True)
A = c.WinDLL('advapi32', use_last_error=True)
U = c.WinDLL('userenv', use_last_error=True)
P = c.c_void_p
Z = c.c_size_t
D = w.DWORD
S = w.LPCWSTR
H = w.HANDLE


def api(dll, name, ret, *types):
    fn = getattr(dll, name)
    fn.argtypes = types
    fn.restype = ret
    return fn


def ok(value):
    if not value:
        raise c.WinError(c.get_last_error())
    return value


class Startup(c.Structure):
    _fields_ = [('cb',D),('reserved',S),('desktop',S),('title',S),
                ('coords',D*7),('flags',D),('show',w.WORD),('extra',w.WORD),('data',P),
                ('stdin',H),('stdout',H),('stderr',H),('attributes',P)]


class Proc(c.Structure):
    _fields_ = [('proc',H),('thread',H),('pid',D),('tid',D)]


class Capabilities(c.Structure):
    _fields_ = [('sid',P),('list',P),('count',D),('reserved',D)]


derive = api(U,'DeriveAppContainerSidFromAppContainerName',c.c_long,S,P)
new_profile = api(U,'CreateAppContainerProfile',c.c_long,S,S,S,P,D,P)
drop_profile = api(U,'DeleteAppContainerProfile',c.c_long,S)
free = api(A,'FreeSid',P,P)
convert = api(A,'ConvertSidToStringSidW',w.BOOL,P,P)
local_free = api(K,'LocalFree',P,P)
initialize = api(K,'InitializeProcThreadAttributeList',w.BOOL,P,D,D,P)
update = api(K,'UpdateProcThreadAttribute',w.BOOL,P,D,Z,P,Z,P,P)
delete = api(K,'DeleteProcThreadAttributeList',None,P)
create = api(K,'CreateProcessW',w.BOOL,S,P,P,P,w.BOOL,D,P,S,P,P)
wait = api(K,'WaitForSingleObject',D,H,D)
exitcode = api(K,'GetExitCodeProcess',w.BOOL,H,P)
terminate = api(K,'TerminateProcess',w.BOOL,H,D)
close = api(K,'CloseHandle',w.BOOL,H)


@contextmanager
def identity(i, temporary=False):
    sid=P()
    name='Orchestra.Django.Grader.V1.'+str(i)
    result=(new_profile(name,name,name,None,0,c.byref(sid)) if temporary else derive(name,c.byref(sid)))
    if result:
        raise RuntimeError('Cannot initialize isolated worker '+hex(result & 0xffffffff))
    try:
        yield sid
    finally:
        free(sid)
        if temporary and drop_profile(name):
            raise RuntimeError('Temporary check profile cleanup failed')


def sid_string(sid):
    text=w.LPWSTR()
    ok(convert(sid,c.byref(text)))
    try:
        return text.value
    finally:
        local_free(text)


def allow_read(folder, sids):
    if folder.is_symlink() or not folder.is_dir() or folder.resolve().parent != LAB.resolve():
        raise ValueError('Use a private runtime copy or new staging directory')
    if folder!=RUNTIME and (not folder.name.startswith('grade-') or any(folder.iterdir())):
        raise ValueError('Only empty, disposable test directories can be staged')
    cmd=[str(Path(os.environ['SYSTEMROOT'])/'System32/icacls.exe'),str(folder),'/grant:r']
    subprocess.run(cmd+['*'+sid+':(OI)(CI)(RX)' for sid in sids], check=True,
                   capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=120)


def setup():
    info=json.loads((RUNTIME/'receipt.json').read_bytes())
    for f,digest in info['files'].items():
        p=RUNTIME/f
        if not p.resolve().is_relative_to(RUNTIME.resolve()) or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise RuntimeError('Unexpected runtime file '+str(f))
    sids=[]
    for i in range(CAPACITY):
        with identity(i) as sid:
            sids.append(sid_string(sid))
    allow_read(RUNTIME,sids)
    print('Verified runtime files',len(info['files']), 'read-only slots',len(sids))


@contextmanager
def slot():
    # Locks are held by the parent only. A check lives in its own staging tree.
    until=time.monotonic()+90
    while time.monotonic()<until:
        for i in range(CAPACITY):
            with (LAB/('slot-'+str(i)+'.lck')).open('ab+') as f:
                f.seek(0)
                try:
                    msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
                except OSError:
                    continue
                try:
                    with identity(i,temporary=True) as sid, tempfile.TemporaryDirectory(prefix='grade-',dir=LAB) as td:
                        root=Path(td)
                        allow_read(root,[sid_string(sid)])
                        yield root,sid
                    return
                finally:
                    f.seek(0)
                    msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        time.sleep(.15)
    raise TimeoutError('No idle check slot')


def child(sid,tree,code,args,out,err,timeout):
    # Zero capabilities. Explicitly inherit only the three streams and forbid subprocesses.
    size=Z()
    initialize(None,3,0,c.byref(size))
    attrs=c.create_string_buffer(size.value)
    ok(initialize(attrs,3,0,c.byref(size)))
    def put(key, obj):
        ok(update(attrs,0,key,c.byref(obj),c.sizeof(obj),None,None))
    info=Proc()
    try:
        caps=Capabilities(sid,None,0,0)
        policy=D(1)
        put(0x20009,caps)
        put(0x2000e,policy)
        with open(os.devnull,'rb') as null:
            handles=(H*3)(*(msvcrt.get_osfhandle(f.fileno()) for f in (null,out,err)))
            for h in handles:
                os.set_handle_inheritable(h,True)
            try:
                put(0x20002,handles)
                cfg=Startup()
                cfg.cb=c.sizeof(cfg)
                cfg.flags=0x101
                cfg.stdin,cfg.stdout,cfg.stderr=handles
                cfg.attributes=c.addressof(attrs)
                env={k:os.environ[k] for k in ['SystemRoot','SystemDrive','USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP']}
                env.update({'PATH':str(RUNTIME),'TZ':'UTC','CASE_EVIDENCE':'-',
                     'PYTHONDONTWRITEBYTECODE':'1','PYTHONHASHSEED':'0','PYTHONUTF8':'1'})
                block=c.create_unicode_buffer(''.join(k+'='+v+'\0' for k,v in sorted(env.items(),key=lambda kv:kv[0].lower()))+'\0')
                cmd=c.create_unicode_buffer(subprocess.list2cmdline([str(EXE),'-B','-S','-X','utf8','-c',code,*args]))
                # Detached console, extended startup attributes and Unicode environment.
                ok(create(str(EXE),cmd,None,None,True,0x00080408,block,str(tree),c.byref(cfg),c.byref(info)))
            finally:
                for h in handles:
                    os.set_handle_inheritable(h,False)
        result=wait(info.proc,timeout*1000)
        if result!=0:
            terminate(info.proc,124)
            wait(info.proc,5000)
            if result==258:
                return None
            raise c.WinError(c.get_last_error())
        value=D()
        ok(exitcode(info.proc,c.byref(value)))
        return value.value
    finally:
        if info.thread:close(info.thread)
        if info.proc:close(info.proc)
        delete(attrs)


def self_test():
    with tempfile.TemporaryDirectory(dir=LAB) as td, slot() as (folder,sid):
        canary=Path(td)/'private.txt'
        canary.write_text('outside')
        (folder/'visible.txt').write_text('readable')
        with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
            code=child(sid,folder,"""
import ctypes as c, os, sys, sqlite3, django, asgiref, sqlparse, tzdata
from pathlib import Path
t=c.c_void_p()
assert c.windll.advapi32.OpenProcessToken(c.c_void_p(-1),8,c.byref(t))
check=c.c_ulong()
n=c.c_ulong()
assert c.windll.advapi32.GetTokenInformation(t,29,c.byref(check),4,c.byref(n)) and check.value==1
assert Path('visible.txt').read_text()=='readable'
for p,mode in [(Path(sys.argv[1]),'rb'),(Path('new.txt'),'wb')]:
    try: p.open(mode)
    except PermissionError: pass
    else: raise AssertionError('Unexpected file access')
print('AppContainer canary OK',django.get_version(),sqlite3.sqlite_version)
""",[str(canary)],out,err,40)
            out.seek(0);err.seek(0)
            print('exit',code,out.read().decode('utf8','replace'),err.read().decode('utf8','replace'))
            if code!=0:raise RuntimeError('Isolation self-check failed')


if __name__=='__main__':
    if sys.argv[1:]==['--setup']:setup()
    if sys.argv[1:] in (['--setup'],['--check']):self_test()
