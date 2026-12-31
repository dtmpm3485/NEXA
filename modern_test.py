from pathlib import Path
import os,tempfile,subprocess as sp
root=Path(__file__).resolve().parent
nx=root/'nexa'
with tempfile.TemporaryDirectory() as folder:
    d=Path(folder)
    def run(*cmd,ok=True,stdin='',cwd=None):
        result=sp.run(cmd,text=True,capture_output=True,cwd=cwd or d,input=stdin,timeout=150)
        assert (result.returncode==0)==ok,result
        return result.stdout
    run(nx,'new','project')
    proj=d/'project'
    assert run(nx,'run',cwd=proj)=='Hello, NEXA!\n'
    run(nx,'check',cwd=proj)
    run(nx,'test',cwd=proj)
    run(nx,'build','--size',cwd=proj)
    assert run(proj/'main')=='Hello, NEXA!\n'
    (proj/'main.nx').write_text('repeat 1 {\nprint("} // {{" )  \n}\n')
    run(nx,'fmt',cwd=proj)
    assert (proj/'main.nx').read_text().splitlines()[1].startswith('    print')
    console=run(nx,'repl',stdin='n = 10\nprint(n)\nn += 3\nfn twice(x)=>x*2\ntwice(n)\nbad\nn\n:quit\n')
    assert console=='10\n26\n13\n',console
    cases=[
    ('print(42 if true else 1/0, 1/0 if false else 9)','42 9'),
    ('fn add(a,b=3)=>a+b print(add(7),add(b=10,a=1))','10 11'),
    ('fn rest(x,*args)=>x+args.sum print(rest(2,3,4))','9'),
    ('print(late()) fn late(a=3)=>a*2','6'),
    ('let a,b=2,3 a,b=b,a print(a,b)','3 2'),
    ('let value:auto=3 value=4 try {value="x"} catch e {print(value)}','4'),
    ('print([n*n for n in 1..=5 if n%2==1])','[1, 9, 25]'),
    ('print([n+1 for n in [1,2,3]])','[2, 3, 4]'),
    ('s="あいうえお" print(s[1:-1],s[::-2])','いうえ おうあ'),
    ('print([1,2,3,4][1::2])','[2, 4]'),
    ('print("abc"*2,"こんにちは".base64)','abcabc 44GT44KT44Gr44Gh44Gv'),
    ('print(1024.bytes,3600.duration)','1 KiB 01:00:00'),
    ('a=[5,1,1,2] print(a.sort.unique,a)','[1, 2, 5] [5, 1, 1, 2]')]
    src=d/'modern.nx'
    # Function names are unique in this combined program.
    src.write_text('\n'.join(c for c,_ in cases))
    expected=''.join(e+'\n' for _,e in cases)
    actual=run(nx,src);assert actual==expected,(actual,expected)
    for flags in (['--release'],['--size']):
        target=d/flags[0][2:];run(nx,'build',src,*flags,'-o',target)
        assert run(target)==expected
    src.write_text('let a:auto=5 print(a if a>3 else 0, "NEXA"[:2], [3,2,1].sort)')
    run(nx,'build',src,'-o',d/'direct')
    assert run(d/'direct')==run(nx,src)=='5 NE [1, 2, 3]\n'
    for code in ['a,b=1','a,a=1,2','print("a"[::0])','let n:auto=1 n="s"','fn f(a)=>a print(f(x=2))','fn g(x=1,y)=>x','fn g(*xs,x)=>x','fn f(a)=>a print(f(1,a=2))']:
        src.write_text(code);run(nx,src,ok=False)
    print('CLI, REPL, modern syntax, invalid input and both build modes passed')
