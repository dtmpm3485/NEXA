import subprocess as sp
import random,tempfile
from pathlib import Path
rng=random.Random(30)
with tempfile.TemporaryDirectory() as d:
    src=Path(d)/'hot.nx'
    for i in range(160):
        op=rng.choice(['+','-','*','/','%','==','!=','<','>','<=','>='])
        k=rng.randint(1,132)
        src.write_text(f'''let x = {rng.randint(-300,300)}
let n = 0
while n < {rng.randint(129,3000)} {{
    x = (x {op} {k}) + n * 13
    n = n + 1
}}
say(x)
say(n)
''')
        def run(*args):
            return sp.run(['./nexa',src,*args],capture_output=True,timeout=2,check=True)
        a=run('--trace-jit')
        b=run('--no-jit')
        assert a.stdout==b.stdout,(i,src.read_text(),a,b)
        if i==0:print('First trace:',a.stderr or 'VM fallback')
print('160 JIT/VM comparisons passed')
