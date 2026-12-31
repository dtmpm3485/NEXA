"""Regression tests for task isolation, bounded scheduling, and exception unwinding."""
import os,subprocess as sp,tempfile,statistics,time
from pathlib import Path
nexa=Path('nexa').resolve()
def run(cmd,workers=3,ok=True):
    r=sp.run(cmd,capture_output=True,text=True,timeout=90,env={**os.environ,'NEXA_THREADS':str(workers)})
    assert (r.returncode==0)==ok,(cmd,r)
    return r
program='''
async fn slow(x) {sleep_ms(100) return x*2}
async fn nested(x) {return 1 + await slow(x)}
async fn edit(a) {a[0]=99 return a}
async fn broken() {throw "failed"}
fn bad(x) {return 100/x}
fn inner() {try {return 42} catch e {return 0}}
let a = [1,2]
let b = edit(a)
let jobs = [slow(3),slow(1),slow(2)]
say(await_all(jobs))
say(await jobs[0])
say(done(jobs[2]))
say(await nested(3))
say(await b)
say(a)
try {say(5+bad(0))} catch e {say(e)}
try {let task=broken() say(await task)} catch e {say("caught")}
try {try {throw "first"} catch ex {throw "second"}} catch e {say(e)}
try {say(inner()) throw "outer"} catch e {say(e)}
try {say(await 1)} catch e {say("not task")}
try {sleep_ms(-1)} catch e {say("bad ms")}
try {let x=[1] say(x[4])} catch e {say("bounds")}
say(worker_id())
'''
want='[6, 2, 4]\n6\ntrue\n7\n[99, 2]\n[1, 2]\n除算エラー\ncaught\nsecond\n42\nouter\nnot task\nbad ms\nbounds\n0\n'
with tempfile.TemporaryDirectory() as d:
    p=Path(d);src=p/'main.nx';app=p/'app'
    def buildrun(text):
        src.write_text(text);app.unlink(missing_ok=True)
        run([nexa,'build',src,'-o',app])
        return [[nexa,src],[app]]
    for cmd in buildrun(program):
        for threads in (1,3):
            r=run(cmd,threads)
            assert r.stdout==want,(r.stdout,want)
    for cmd in buildrun('''import "pkg:strings" as txt
async fn upper(s){return txt.upper(s)}
say(await_all([upper("x"),upper("abc"),upper("nexa")]))
'''):
        assert run(cmd).stdout=='[X, ABC, NEXA]\n'
    for cmd in buildrun('''async fn work(){sleep_ms(150) return worker_id()}
say(await_all([work(),work(),work()]))'''):
        times=[]
        for n in (1,3):
            results=[]
            for _ in range(3):
                t=time.perf_counter(); r=run(cmd,n);results.append((time.perf_counter()-t)*1000)
                assert sorted(map(int,r.stdout.strip('[]\n').split(',')))==([1,1,1] if n==1 else [1,2,3])
            times.append(round(statistics.median(results),2))
        print('One / three workers (ms)',times,flush=True)
    src.write_text('async fn f(n){if n==0{return 1} return await f(n-1)} say(await f(70))')
    assert '非同期呼び出し上限' in run([nexa,src],1,False).stderr
    src.write_text('async fn f(){return 1} let i=0 repeat 1000 {i=i+await f()} say(i)')
    assert run([nexa,src]).stdout=='1000\n'
    assert 'NEXA_THREADS' in run([nexa,src],0,False).stderr
    src.write_text('async fn f(){sleep_ms(50) return 3} await f() say(1)')
    assert run([nexa,src]).stdout=='1\n'
    src.write_text('try {say(1)}')
    assert 'catch' in run([nexa,'check',src],3,False).stderr
    print('Task and exception tests passed')
