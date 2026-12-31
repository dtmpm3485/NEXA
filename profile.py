"""Median wall milliseconds and peak resident KiB for a fresh Linux process."""
import subprocess as sp
import statistics
import sys
import tempfile
from pathlib import Path

cases={'speed':'479999278','count':'10000000','function':'2000000','fib':'6765',
       'deep':'1000','shared':'1048576\nnew','append':'120000'}
programs=sys.argv[1:] or ['./nexa']
with tempfile.TemporaryDirectory(dir='.') as d:
    measure=Path(d)/'measure'
    sp.run(['cc','-O2','measure.c','-o',measure],check=True)
    for name,expected in cases.items():
        stats={p:[] for p in programs}
        for i in range(32):
            for p in programs[::(-1)**i]:
                result=sp.run([measure,p,'examples/'+name+'.nx'],capture_output=True,
                              timeout=20,check=True,text=True)
                assert result.stdout.strip()==expected
                if i:stats[p].append(tuple(map(float,result.stderr.split())))
        print(name,[(p,*(round(statistics.median(col),3) for col in zip(*rows)))
                    for p,rows in stats.items()],flush=True)
