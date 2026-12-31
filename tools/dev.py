"""Project commands. The formatter only changes indentation outside strings."""
from pathlib import Path
import sys,subprocess as sp,json,re,os
def fmt(text):
    lines=[];level=0
    for line in text.splitlines():
        line=line.strip()
        code=re.sub(r'"(?:[^"\\]|\\.)*"|//.*','',line)
        offset=int(code.startswith('}'))
        lines.append('    '*max(level-offset,0)+line if line else '')
        level+=code.count('{')-code.count('}')
        if level<0:raise ValueError('余分な閉じ括弧')
    if level:raise ValueError('閉じ括弧がありません')
    return '\n'.join(lines).rstrip()+'\n'
def main(exe,cmd,args):
    if cmd=='new':
        if len(args)!=1:raise ValueError('nexa new PROJECT')
        p=Path(args[0]);p.mkdir()
        (p/'tests').mkdir()
        (p/'main.nx').write_text('print("Hello, NEXA!")\n')
        (p/'tests'/'basic.nx').write_text('if 2 + 2 != 4 { throw "assertion failed" }\n')
        (p/'nexa.json').write_text(json.dumps(dict(name=p.name,version='0.1.0',dependencies={}),indent=2)+'\n')
        (p/'.gitignore').write_text('.nexa/\nmain\n')
        print(p);return
    if cmd=='extras':
        packages=json.loads((exe.parent/'tools/extras.json').read_text())
        if not args:
            print(' '.join(sorted(packages)));return
        names=[packages[k] for k in args]
        if "fastapi" in args:names.append("uvicorn")
        base=Path.home()/'.local/share/nexa'
        path=base/('py%d.%d'%sys.version_info[:2])
        base.mkdir(parents=True,exist_ok=True)
        sp.run([sys.executable,'-I','-m','pip','install','--target',path,'--upgrade',*names],check=True)
        return
    files=[Path(a) for a in args] if args else [p for p in Path('.').rglob('*.nx') if not any(i.startswith('.') for i in p.parts)]
    if cmd=='test' and not args:
        files=[p for p in files if 'tests' in p.parts or p.name.endswith('_test.nx')]
    if not files:raise ValueError('該当する .nx ファイルがありません')
    failed=0
    for p in sorted(files):
        if cmd=='fmt':
            old=p.read_text();new=fmt(old)
            if old!=new:p.write_text(new)
        else:
            result=sp.run([exe,'run',p]);failed+=bool(result.returncode)
            print('FAIL' if result.returncode else 'PASS',p)
    if failed:raise ValueError(f'{failed} 件失敗')
