"""Content-addressed, per-user build cache for the bundled compiler driver."""
import os, sys, shutil, hashlib, subprocess, tempfile, platform, stat
from pathlib import Path
src,out,kind,mode=sys.argv[1:]
cmd=['c++','-x','c++','-std=c++17','-O3',src,'-pthread','-ldl'] if kind=='cpp' else ['cc','-std=c11','-O3',src]
if mode=='size':
    cmd[cmd.index('-O3')]='-Os'
    if sys.platform!='darwin':cmd.append('-s')
def key():
    compiler=Path(shutil.which(cmd[0]) or cmd[0]).resolve()
    digest=hashlib.sha256()
    for part in (b'NEXA10',kind.encode(),mode.encode(),str(compiler).encode(),str(compiler.stat().st_mtime_ns).encode(),
                 str(platform.uname()).encode(),repr([os.getenv(x) for x in ('PATH','CPATH','CPLUS_INCLUDE_PATH','C_INCLUDE_PATH','LIBRARY_PATH','GCC_EXEC_PREFIX','COMPILER_PATH')]).encode(),Path(src).read_bytes()):
        digest.update(len(part).to_bytes(8,'big'));digest.update(part)
    return digest.hexdigest()
cache=None
try:
    root=Path.home()/'.cache'/'nexa-build-v10'
    root.mkdir(parents=True,mode=0o700,exist_ok=True)
    st=root.lstat()
    if stat.S_ISDIR(st.st_mode) and st.st_uid==os.getuid() and not st.st_mode&0o077:
        cache=root/key()
        if cache.is_file():
            shutil.copy(cache,out)
            sys.exit(0)
except (OSError,RuntimeError):
    cache=None
rc=subprocess.call(cmd+['-o',out])
if rc:sys.exit(rc)
if cache:
    try:
        with tempfile.TemporaryDirectory(dir=root) as d:
            tmp=Path(d)/'app'
            shutil.copy(out,tmp)
            tmp.replace(cache)
        files=[p for p in root.iterdir() if p.is_file() and len(p.name)==64]
        for old in sorted(files,key=lambda p:p.stat().st_mtime)[:-64]:old.unlink()
    except OSError:pass
