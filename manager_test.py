import subprocess as sp
from pathlib import Path
import tempfile,shutil,json,os,sys
exe=Path('nexa').resolve()
checks=0
with tempfile.TemporaryDirectory() as d:
    root=Path(d);proj=root/'project';proj.mkdir()
    def run(*args,ok=True):
        global checks
        r=sp.run([exe,*args],cwd=proj,text=True,capture_output=True,timeout=60)
        assert (r.returncode==0)==ok,(args,r)
        checks+=1
        return r.stdout
    def lock():return json.loads((proj/'nexa.lock').read_text())['packages']
    def package(n,v,depends=None):
        path=root/(n+v);path.mkdir(exist_ok=True)
        (path/'main.nx').write_text('fn value(){return 9}')
        (path/'nexa.json').write_text(json.dumps(dict(name=n,version=v,dependencies=depends or {})))
        return path
    run('init')
    run('install','discord')
    assert set(lock())=={'discord','http','json','websocket','url'}
    assert 'websocket@1.2.0' in run('tree')
    before=(proj/'nexa.lock').read_bytes()
    run('install','discord@2.0.0',ok=False)
    assert before==(proj/'nexa.lock').read_bytes()
    run('verify')
    lib=proj/'.nexa/packages/json/main.nx'
    lib.write_text('broken')
    run('verify',ok=False)
    run('restore','--frozen')
    run('verify')
    run('install','json@^1.0.0')
    run('remove','discord')
    assert set(lock())=={'json'}
    run('remove','json')
    assert not lock()
    main=proj/'app.nx';main.write_text('import "pkg:discord" as d import "pkg:json" as j say(j.stringify(d.payload("Hello")))')
    run('app.nx','--frozen',ok=False)
    run('app.nx','--no-install',ok=False)
    assert json.loads(run('app.nx'))['content']=='Hello'
    assert 'json' in json.loads((proj/'nexa.json').read_text())['dependencies']
    run('app.nx','--no-install')
    run('remove','discord')
    assert set(lock())=={'json'}
    shutil.rmtree(proj/'.nexa/packages')
    run('restore','--frozen')
    base=package('base','1.0.0')
    run('install','--path',base)
    run('remove','base')
    run('install','--path',package('base','1.2.0'))
    run('remove','base')
    run('install','--path',package('parent','1.0.0',{'base':'>=1.0.0 <2.0.0'}))
    assert lock()['base']['version']=='1.2.0'
    run('install','--path',package('sibling','1.0.0',{'base':'~1.0.0'}))
    assert lock()['base']['version']=='1.0.0'
    run('install','--path',package('bad','1.0.0',{'base':'^2.0.0'}),ok=False)
    run('install','--path',package('cycle','1.0.0',{'cycle':'*'}),ok=False)
    assert 'cycle' not in lock() and 'bad' not in lock()
    run('remove','sibling')
    run('update','base')
    assert lock()['base']['version']=='1.2.0'
    run('remove','parent');assert list(lock())==['json']
    run('install','--path',base)
    shutil.rmtree(proj/'.nexa')
    run('restore','--frozen','--fetch')
    run('verify')
    main.write_text('import "pkg:base" as b say(b.value())')
    assert run(main)=='9\n'
    meta=base/'nexa.json'; m=json.loads(meta.read_text());m['version']='1.0.1';meta.write_text(json.dumps(m))
    run('update','base');assert lock()['base']['version']=='1.0.1'
    run('install','--github','invalid_url',ok=False)
    run('verify')
    run('install',*[x.name for x in Path('registry').iterdir() if x.is_dir()])
    assert len(lock())==1+len(list(Path('registry').iterdir()))
    print(checks,'package commands passed')
