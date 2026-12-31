import subprocess as sp
import tempfile
from pathlib import Path
from time import perf_counter
from statistics import median

cases = [
    ('say(2+3*4) say((2+3)*4)', '14\n20'),
    ('say(-7/3) say(-7%3)', '-2\n-1'),
    ('let x=3 if x>5 {say(0)} else {let x=7 say(x)} say(x)', '7\n3'),
    ('say(f(6)) fn f(x){if x<=1{return 1} return x*f(x-1)}', '720'),
    ('let a=0 repeat 3 {repeat 4 {a=a+1}} repeat -1 {a=0} say(a)', '12'),
    ('say(9223372036854775807+1)', '-9223372036854775808'),
    ('let x=8 say("値={x} %") // comment', '値=8 %'),
    ('say(1/0)', '!除算エラー'),
    ('fn f(){return f()} say(f())', '!呼び出し上限'),
    ('say(z)', '!未定義'),
    ('fn f(x){return x} say(f())', '!引数'),
    ('let x=1 let x=2', '!変数の重複'),
    ('repeat 2 {', '!末尾'),
    ('return 1', '!関数内'),
    (Path('examples/fib.nx').read_text(), '6765'),
    (Path('examples/hello.nx').read_text(), '\n'.join(f'合計は {i*10}' for i in range(1,6))),
]
def run(*args):
    return sp.run(args,capture_output=True,text=True,timeout=60,input="こんにちは\n")

with tempfile.TemporaryDirectory(dir='.') as d:
    src=Path(d)/'test.nx'
    cases.extend([
        ('let who: string = input() say("Hi {who}")', 'Hi こんにちは'),
        ('let a = [2,3] let b=a b[0]=9 say(a) say(b[0])', '[2, 3]\n9'),
        ('let d={"b":3} d["a"]=[1,2] say(d["a"][1]) say(len(d))','2\n2'),
        ('let x: bool=false if x {say(0)} else {say(true)}', 'true'),
        ('fn avg(a:f64,b:f64)->f64{return (a+b)/2} say(avg(2.5,3.5))', '3'),
        ('let n:i64=2 n="bad"', '!型が違います'),
        ('let v=[0] say(v[-1])','0'),
        ('let v=[0] say(v[-2])','!配列の範囲外'),
        ('let d={} say(d["bad"])','!キーがありません'),
        ('say(1.0/0.0)','!除算エラー'),
        ('let s="hi" say(1<2) say(s+str(42))','1\nhi42'),
        ('let x=0 while x<5 {x=x+1 if x%2==0 {say(x)}}','2\n4'),
        ('let x=0 repeat 0 {x=1} say(x)','0'),
        ('fn unused(x){return x} say(42)','42'),
        ('fn twice(x:i64)->i64{return x*2} say(twice(3))','6'),
        ('fn id(x:i64){return x} say(id("bad"))','!型が違います'),
        ('fn bad()->string{return 3} say(bad())','!型が違います'),
        ('let a=[1] repeat 5 {a[0]=a[0]+1} say(a[0])','6'),
        ('let x=0.25 repeat 3 {x=x*2} say(x)','2'),
        ('let x = 0 while x < 10 { x=x+1 } say(x==10)','1'),
        ('let x: i64=0 repeat 100 {x=x+1} say(x)','100'),
        ('let n=2 say(n%0)','!除算エラー'),
        ('let a=0 let b=1 repeat 20 {let t=a+b a=b b=t} say(a)','6765'),
    ])
    (Path(d)/'math.nx').write_text(Path('examples/math.nx').read_text())
    cases.append(('import "math.nx" '+Path('examples/data.nx').read_text(),'Hello, NEXA!\n9.5\n3'))
    cases.append((Path('examples/io.nx').read_text().replace('nexa-output.txt',str(Path(d)/'file.txt')),'こんにちは'))
    cases.extend([
        (Path('examples/shared.nx').read_text(),'1048576\nnew'),
        (Path('examples/deep.nx').read_text(),'1000'),
        ('let d={"x":1} let b=d b["x"]=4 say(d["x"]) say(b["x"])','1\n4'),
        ('let a=array(5,"abc") let b=a b[0]="other" say(a[0]) say(len(b))','abc\n5'),
        ('say(array(-1,0))','!配列サイズ'),
        ('let x="hi" let y=x repeat 500 {x=x+"!"} say(y) say(len(x))','hi\n502'),
        ('let a="A" let b="B" say("{a}{b} {a} {b}")','AB A B'),
        ('fn plus(a,b){return a+b} let x=0 repeat 10000{x=plus(x,1)} say(x)','10000'),
        ('let x=0 repeat 2000 {x=x+(3*4)} say(x)','24000'),
        ('if 0 {say(1/0)} say(42)','42'),
        ('let x=1000 while x>0 {x=x-1} say(x)','0'),
        ('let a=[1] a[0]=a say(a[0][0])','1'),
    ])
    for i,(source,want) in enumerate(cases):
        src.write_text(source)
        app=Path(d)/str(i)
        vm=run('./nexa',src)
        native=run('./nexa','build',src,'-o',app)
        if not native.returncode:
            native=run(app)
        for result in [vm,native]:
            if want.startswith('!'):
                assert result.returncode==1 and want[1:] in result.stderr,(i,result)
            else:
                assert result.returncode==0 and result.stdout==want+'\n',(i,result)
        assert vm.stderr==native.stderr,(vm,native)
    print(len(cases),'cases passed')
    bench='examples/speed.nx'
    binary=Path(d)/'speed'
    run('./nexa','build',bench,'-o',binary).check_returncode()
    for command in [('./nexa',bench),(binary,)]:
        times=[]
        for _ in range(7):
            start=perf_counter()
            r=run(*command)
            times.append((perf_counter()-start)*1000)
            assert r.returncode==0 and r.stdout=='479999278\n'
        print(command,median(times),'ms')
