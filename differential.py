"""Exercise register lowering, stack fusion, and dynamic arithmetic on identical cases."""
import random
import subprocess as sp
import tempfile
from pathlib import Path

rng=random.Random(20261230)
def expression(depth):
    if depth==0 or rng.randrange(4)==0:
        return rng.choice(['x','y','i',str(rng.randrange(1,10))])
    op=rng.choice(['+','-','*','%','<','>=','==','!='])
    rhs=str(rng.randrange(1,13)) if op=='%' else expression(depth-1)
    return '('+expression(depth-1)+op+rhs+')'

with tempfile.TemporaryDirectory() as d:
    src=Path(d)/'main.nx'
    for _ in range(200):
        a,b=expression(3),expression(3)
        text=f'''let x=2 let y=1 let i=0
while i<5 {{
   if i%2==0 {{ x={a} }} else {{ y={b} }}
   i=i+1
   say(x) say(y)
}}'''
        results=[]
        for prefix in ['', 'fn unused(a){return a}', 'let dynamicFlag=true']:
            src.write_text(prefix+'\n'+text)
            results.append(sp.check_output(['./nexa',src],timeout=3))
        assert len(set(results))==1,(text,results)
print('200 differential cases passed')
