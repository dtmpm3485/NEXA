from pathlib import Path
import subprocess as sp,sys,statistics,shutil,tempfile,os
os.chdir(Path(__file__).resolve().parents[1])
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    def build(*args):sp.run(args,check=True,timeout=180)
    build('cc','-O2','measure.c','-o',d/'measure')
    build('./nexa','build','benchmarks/loop.nx','--release','-o',d/'nx')
    cmds={'NEXA':['./nexa','benchmarks/loop.nx'],'NEXA build':[d/'nx'],'Python':[sys.executable,'benchmarks/loop.py']}
    for label,compiler,source in [('C++','c++',['-O3','benchmarks/loop.cpp']),('Go','go',['build']),('Rust','rustc',['-O','benchmarks/loop.rs'])]:
        if not shutil.which(compiler):print('SKIP',label);continue
        exe=d/label
        build(compiler,*source,'-o',exe,*(['benchmarks/loop.go'] if label=='Go' else []))
        cmds[label]=[exe]
    if shutil.which('node'):cmds['JavaScript']=[shutil.which('node'),'benchmarks/loop.js']
    stats={k:[] for k in cmds}
    for i in range(12):
        for k in list(cmds)[::(-1)**i]:
            r=sp.run([d/'measure',*cmds[k]],text=True,capture_output=True,check=True,timeout=30)
            assert r.stdout.strip()=='479999278'
            if i:stats[k].append(list(map(float,r.stderr.split())))
    for k,v in stats.items():print(k,*[round(statistics.median(col),3) for col in zip(*v)])
