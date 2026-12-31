from pathlib import Path
import subprocess,tempfile,os
root=Path.cwd()
nexa=root/'nexa'
def run(*args,ok=True,allow=''):
    r=subprocess.run(args,text=True,capture_output=True,timeout=90,env={**os.environ,'NEXA_PYTHON_CALLS':allow,'DISCORD_BOT_TOKEN':''})
    assert (r.returncode==0)==ok,(args,r)
    return r
with tempfile.TemporaryDirectory() as d:
    folder=Path(d);src=folder/'main.nx';app=folder/'app'
    (folder/'actors.nx').write_text('class Base {let x:i64 fn twice(self){return self.x*2}} class Item : Base {fn plus(self,y:i64){return self.twice()+y}}')
    for text,out in [
        ((root/'examples/class.nx').read_text(),'A = 25\nB = 100'),
        ('import "actors.nx" as a let obj=a.Item(10) say(obj.plus(3))','23'),
        ('''class C {let x:i64 fn plus(self,y){return self.x+y}}
async fn use(obj){return obj.plus(11)}
let obj=C(31) say(await use(obj))
try {let bad=C("bad")} catch err {say("caught")}
''','42\ncaught'),
        ((root/'demos/python.nx').read_text(),'25')]:
        src.write_text(text)
        app.unlink(missing_ok=True)
        run(nexa,'build',src,'-o',app)
        for cmd in [[nexa,src],[app]]:
            assert run(*cmd,allow='statistics.mean').stdout.strip()==out
    assert 'NEXA_PYTHON_CALLS' in run(nexa,src,ok=False).stderr
    for name in ['register','slash']:
        src.write_text((root/f'demos/{name}.nx').read_text())
        run(nexa,'check',src)
    for text in ['class X : Missing {}','class C {let x let x}', 'class C {fn oops(a){return 1}}', 'class Foo {let n', 'class D {} class D {}']:
        src.write_text(text)
        assert run(nexa,'check',src,ok=False).returncode==1
    print('Class, inheritance, async method calls, Python permissions, slash syntax and invalid declarations passed')
