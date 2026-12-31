"""Git install/update/restore with a temporary local fixture. No remote traffic."""
import tempfile,subprocess,os,json,shutil
from pathlib import Path
nexa=Path('nexa').resolve()
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder);repo=root/'lib';proj=root/'app';repo.mkdir();proj.mkdir()
    env=dict(os.environ,GIT_CONFIG_COUNT='1',GIT_CONFIG_KEY_0='url.'+repo.as_uri()+'.insteadOf',
             GIT_CONFIG_VALUE_0='https://github.com/nexa-test/fixture',GIT_ALLOW_PROTOCOL='file')
    def run(*args,cwd=proj):
        return subprocess.run(args,cwd=cwd,check=True,capture_output=True,text=True,env=env,timeout=20).stdout
    def git(*args):return run('git','-c','user.email=test@example.invalid','-c','user.name=NexaTest',*args,cwd=repo)
    def publish(n):
        (repo/'main.nx').write_text('fn value(){return '+str(n)+'}')
        (repo/'nexa.json').write_text(json.dumps({'name':'fixture','version':f'1.0.{n}','dependencies':{'json':'^1.0.0'}}))
        git('add','.');git('commit','-m',str(n))
    git('init');publish(1)
    (proj/'run.nx').write_text('import "pkg:fixture" as f say(f.value())')
    run(nexa,'install','--github','nexa-test/fixture')
    assert run(nexa,'run.nx')=='1\n'
    publish(2)
    shutil.rmtree(proj/'.nexa')
    run(nexa,'restore','--frozen','--fetch')
    assert run(nexa,'run.nx')=='1\n'
    run(nexa,'update','fixture')
    assert run(nexa,'run.nx')=='2\n'
    assert run(nexa,'verify')=='OK\n'
    print('Git snapshot, frozen restore and update passed')
