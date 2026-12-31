import os,socket,subprocess,tempfile,time,urllib.request
from pathlib import Path
nx=Path('nexa').resolve()
with tempfile.TemporaryDirectory() as d:
    for name in ['flask','fastapi']:
        with socket.socket() as s:
            s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        f=Path(d)/'server.nx'
        f.write_text(f'import {name}\n{name}.serve({port},"/test",{{ok:1}})')
        with subprocess.Popen([nx,f],cwd=d,start_new_session=True,stdout=subprocess.DEVNULL,stderr=None) as p:
            try:
                for _ in range(120):
                    if p.poll()!=None:raise RuntimeError(name)
                    try:
                        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f'http://127.0.0.1:{port}/test',timeout=2) as res:
                            import json
                            assert json.load(res)=={'ok':1}
                            print(name,'GET passed')
                            break
                    except OSError:time.sleep(.1)
                else:raise RuntimeError('Timeout')
            finally:
                if p.poll()==None:os.killpg(p.pid,15)
