"""Compare release fast paths to distinct builds and to v0.8 when supplied."""
import random, sys, tempfile, subprocess as sp
from pathlib import Path
rng=random.Random(905)
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/'fast.nx'
    def run(*args):
        return sp.check_output(args,text=True,timeout=20)
    for i in range(100):
        start=rng.choice([0,1,127,128,2**63-3])
        k=rng.randint(1,500)
        delta=rng.choice([0,1,127,128,2**31,2**62])
        count=rng.randrange(2,8)
        src.write_text(f'''let x={start} let n=0 let s="Hi" let b=s
repeat {k} {{ x+={delta} if x>0 {{ n++ }} }}
repeat {count} {{ s+=s s+=b }}
print(x,n,s,b)''')
        x=start; n=0; s='Hi'
        for j in range(k):
            x=((x+delta+2**63)%2**64)-2**63
            n+=x>0
        for j in range(count):s=s+s+'Hi'
        expected=f'{x} {n} {s} Hi\n'
        for exe in ['./nexa',*sys.argv[1:]]:
            assert run(exe,src)==expected,(exe,i)
    for d in [0,1,127,128,1024]:
        src.write_text(f'''fn unused() => "not called"
fn plus(a:i64,b:i64) -> i64 {{ return a+b }}
fn fib(n:i64) -> i64 {{
 if n<2 {{return n}}
 return plus(fib(n-1),fib(n-2))
}}
print(fib(15)+{d})''')
        app=Path(tmp)/str(d)
        run('./nexa','build',src,'-o',app)
        assert run('./nexa',src)==run(app)==str(610+d)+'\n'
    print('100 integer and string cases plus 5 mixed function builds passed')
