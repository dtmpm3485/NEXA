import tempfile,subprocess as sp
from pathlib import Path
def invoke(*args):
    return sp.run(args,capture_output=True,text=True,timeout=60)
with tempfile.TemporaryDirectory(dir='.') as folder:
    root=Path(folder)
    src=root/'main.nx'
    def put(name,body):
        (root/name).write_text(body)
    put('one.nx','fn value(x){return x+1} fn plus(x){return value(x)}')
    put('two.nx','fn value(x){return x*2}')
    put('nest.nx','import "two.nx" as b fn value(x){return b.value(x)}')
    put('a.nx','import "b.nx"')
    put('b.nx','import "a.nx"')
    cases=[
        (Path('examples/records.nx').read_text(),'AUTOCAT\n100'),
        ('import "one.nx" as a import "two.nx" as b say(a.plus(10)) say(b.value(10))','11\n20'),
        ('import "nest.nx" as n say(n.value(6))','12'),
        ('import "one.nx" as a import "one.nx" as a say(a.value(2))','3'),
        ('struct P {x:i64,y:i64} let p=P(1,2) let b=p b.x=3 say(p.x) say(b.x)','1\n3'),
        ('struct P {x:i64} let p=P("oops")','!型が違います'),
        ('struct P {x,x}', '!フィールドの重複'),
        ('import "one.nx" as a import "two.nx" as a','!別名の重複'),
        ('import "a.nx"','!循環'),
        ('import "std:missing" as a','!標準モジュール'),
        ('import "std:math" as m say(m.square(7))','49'),
        ('import "std:array" as a say(a.contains([1,2],2))','true'),
        ('import "one.nx" as a say(a.missing(0))','!未定義'),
        ('import "one.nx" as a say(a.value())','!引数'),
    ]
    for i,(source,want) in enumerate(cases):
        src.write_text(source)
        app=root/str(i)
        vm=invoke('./nexa',src)
        native=invoke('./nexa','build',src,'-o',app)
        if native.returncode==0:native=invoke(app)
        for r in [vm,native]:
            if want.startswith('!'):assert r.returncode==1 and want[1:] in r.stderr,(i,r)
            else:assert r.returncode==0 and r.stdout.strip()==want,(i,r)
    marker=root/'marker'
    src.write_text(f'write("{marker}","test")')
    result=invoke('./nexa','check',src)
    assert result.stdout=='OK\n' and not marker.exists()
    print(len(cases)+1,'module checks passed')
