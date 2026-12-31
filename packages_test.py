import tempfile, subprocess as sp
from pathlib import Path

def run(*args):
    return sp.run(args,text=True,capture_output=True,timeout=90)

with tempfile.TemporaryDirectory(dir='.') as folder:
    root=Path(folder)
    inc=root/'custom libs'
    inc.mkdir()
    source=root/'test.nx'
    (inc/'sample.c').write_text("""
#include <stdint.h>
int64_t answer(void){return 42;}
int64_t twice(int64_t a){return a*2;}
int64_t add3(int64_t a,int64_t b,int64_t c){return a+b+c;}
int64_t add4(int64_t a,int64_t b,int64_t c,int64_t d){return a+b+c+d;}
double half(double a){return a/2.0;}
""")
    run('cc','-fPIC','-shared',inc/'sample.c','-o',inc/'sample.so').check_returncode()
    (inc/'testlib.nx').write_text("""
extern "sample.so" fn answer()->i64
extern "sample.so" fn twice(i64)->i64
extern "sample.so" fn add3(i64,i64,i64)->i64
extern "sample.so" fn add4(i64,i64,i64,i64)->i64
extern "sample.so" fn half(f64)->f64
extern "sample.so" fn absent()->i64
""")
    cases=[
        ('import "pkg:testlib" as t say(t.answer()) say(t.twice(8)) say(t.add3(1,2,3)) say(t.add4(1,2,3,4)) say(t.half(5.0))','42\n16\n6\n10\n2.5'),
        ('import "pkg:testlib" as t let x=1 repeat 10 {x=t.twice(x)} say(x)','1024'),
        ('import "pkg:testlib" as t say(t.half(5))','!型が違います'),
        ('import "pkg:testlib" as t say(t.absent())','!外部シンボル'),
        ('extern "missing.so" fn bad()->i64 say(bad())','!共有ライブラリを開けません'),
        ('extern "x" fn bad(i64)->f64','!統一'),
        ('extern "x" fn bad(i64,i64,i64,i64,i64)->i64','!上限'),
        ('import "pkg:missing" as p','!パッケージが見つかりません'),
        ('import "pkg:../outside" as p','!パッケージ名'),
        ('import "pkg:testlib" as t say(t.twice())','!引数'),
        ('import "pkg:testlib" as t say(t.half(1.0)+t.half(2.0))','1.5'),
    ]
    for i,(text,expected) in enumerate(cases):
        source.write_text(text)
        app=root/str(i)
        vm=run('./nexa',source,'-I',inc)
        built=run('./nexa','build',source,'-I',inc,'-o',app)
        if built.returncode==0:built=run(app)
        for r in (vm,built):
            if expected.startswith('!'):
                assert r.returncode==1 and expected[1:] in r.stderr,(i,r)
            else:assert r.returncode==0 and r.stdout.strip()==expected,(i,r)
    assert run('./nexa','examples/package.nx').stdout=='42\n'
    print(len(cases)+1,'library checks passed')
