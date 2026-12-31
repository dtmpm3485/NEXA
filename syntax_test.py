"""Check v0.7 syntax in the VM, generated executables, and error paths."""
from pathlib import Path
import tempfile,subprocess as sp,os
exe=Path('nexa').resolve()
def run(*cmd,ok=True,stdin=''):
    result=sp.run(cmd,capture_output=True,text=True,input=stdin,timeout=120)
    assert result.returncode==(0 if ok else 1),(cmd,result)
    return result
cases=[
('let x=1 x++ x+=8 x-=2 x*=3 x/=4 x%=4 x-- say(x)','1'),
('let a=[2,3] a[0]++ a[1]*=4 let d={x:8} d.x/=2 d.x-- say(a,d.x)','[3, 12] 3'),
('let x=0 for i in 0..10 {x+=i} say(x)','45'),
('let x=0 for i in 1..=10 {x+=i} say(x)','55'),
('for i in 5..3 {say(i)} for i in 0..0 {say(i)} say("end")','end'),
('for i in 9223372036854775807..=9223372036854775807 {say(i)}','9223372036854775807'),
('let x=0 repeat 4 {x++ continue x++} say(x)','4'),
('let x=0 while true {x++ if x<5 {continue} break} say(x)','5'),
('let count=0 for i in 0..5 {for j in 0..5 {if j==1 {continue} if j==3 {break} count++}} say(count)','10'),
('let a=[1,2] for i,n in a {a.push(i+n)} say(a)','[1, 2, 1, 3]'),
('let s="" for k in {b:2,a:1} {s+=k} say(s)','ab'),
('let x=0 repeat 4 {try {x++ if x==1 {continue} break} catch e {say("bad")}} try {throw "ok"} catch e {say(e)} say(x)','ok\n2'),
('if false {say(1)} else if 2>1 {say(2)} else {say(3)}','2'),
('say(false && (1/0),true || (1/0),!false,!0,!!1)','false true true true true'),
('say(false || true && false, 2+3*2==8 && !false)','false true'),
('say(null, null==null, null!=0, null==false, null=="" )','null 1 1 0 0'),
('say(0 ?? 5, false ?? true, null ?? null ?? "a", 4 ?? (1/0))','0 false a 4'),
('let x={u:{name:"a"}} say(x?.u?.name, x?.other?.id ?? 123, null?[1/0])','a 123 null'),
('let a=[2,3] say(a?[1], a?[20] ?? 8, a?.[0])','3 8 2'),
('let a=[] say(a.pop()) say(a.push(1)) let b=a b.push(2) say(a,b,b.pop(),b.len())','null\n1\n[1] [1, 2] 2 1'),
('let s=0 repeat 100 {chance 0% {s+=100} else {s++} chance 100% {s++}} say(s)','200'),
('let p=50 chance (2*p)% {say("ok")} else {say("no")}','ok'),
('try {chance 101% {say(1)}} catch e {say("high")} try {chance -1% {say(1)}} catch e {say("low")}','high\nlow'),
('let k=2 match k {1=>say("A"), 2 | 3=>{say("B")}, _=>say("C")}','B'),
('let g=match 73 {0..60=>"D",60..=79=>"C",_=>"B"} say(g)','C'),
('say(match null {0=>"bad",null=>"none",_=>"bad"}) say(match "z" {"a"=>7})','none\nnull'),
('let n=1 match n {1=>{n+=4} _=>{n--}} say(n)','5'),
('let f=x=>x*2 say(f(7)) let sum=(x,y)=>x+y say(sum(3,5))','14\n8'),
('let base=3 let f=x=>base*x base=9 say(f(4))','12'),
('let f=(x:i64)=>{if x<0 {return -x} return x} say(f(-5))','5'),
('let f=x=>y=>x+y let g=f(9) say(g(7),f(3)(4))','16 7'),
('fn apply(f,x)=>f(x) say(apply(n=>n*n,8))','64'),
('let a=[1,2,3,4,5,] let b=a.filter(n=>n%2==1).map(n=>n*10) say(b,a)','[10, 30, 50] [1, 2, 3, 4, 5]'),
('let f=()=>42 say(f()) say(((x)=>x+1)(2))','42\n3'),
('let list=[] for i in 0..3 {list.push(()=>i)} say(list[0](),list[1](),list[2]())','0 1 2'),
('let a=[2,4] say("total={a[0]+a[1]} {{ok}}")','total=6 {ok}'),
('let x=9 const y=x if true {let y=1 y++ say(y)} say(y)','2\n9'),
('async fn go(x){let f=n=>n+x return f(5)} say(await go(4))','9'),
('try {let f=a=>a say(f())} catch e {say("arity")}','arity'),
('class P {let age:i64 fn value(self){return self.age}} let p=P(3) p.age++ let a=[] a.push(p.value()) say(a)','[4]'),
('let n=0 const a=[] say(a.len()) say(n)','0\n0'),
('fn add(a,b)=>a+b say(add(5,2))','7'),
('let d={value:null} d.value=42 say(d.value)','42'),
('let labels=["A","B"] for i,v in labels {say("{i}:{v}")}','0:A\n1:B'),
('let a=[] repeat 10 {a.push(a.len())} say(a.pop())','9'),
('let x=0 for i in 0..100000 {x++} say(x)','100000'),
]
invalid=['const x=1 x=2','const x=1 x++','const d={a:1} d.a+=1','const a=[] a.push(2)','const a=[1] a.pop()','const a=[1] a[0]--','break','continue','for i in 1..5 {i++}','chance 30 {}','let x=match 3 {_=>1,2=>4}','repeat 1 {let f=()=>{break}}','let f=(x,x)=>x','let a=1 a&&=3','let x=2 say(x++)','for x in 1.. {say(x)}']
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder);src=root/'test.nx';app=root/'app'
    def both(source,want,stdin=''):
        app.unlink(missing_ok=True);src.write_text(source)
        run(exe,'build',src,'-o',app)
        for command in [(exe,src),(app,)]:
            r=run(*command,stdin=stdin)
            assert r.stdout==want,(r,want)
    for i,(source,want) in enumerate(cases):
        src.write_text(source)
        out=run(exe,src)
        assert out.stdout==want+'\n',(i,source,out.stdout,want)
    for text in invalid:
        src.write_text(text)
        run(exe,'check',src,ok=False)
    print('VM',len(cases),'negative',len(invalid),flush=True)
    both('\n'.join('if true {'+s+'}' for s,_ in cases if 'fn ' not in s and 'class ' not in s),
         ''.join(v+'\n' for s,v in cases if 'fn ' not in s and 'class ' not in s))
    for i in [31,37,39,41]:
        source,want=cases[i]
        both(source,want+'\n')
    both('import "pkg:json" as json let data=json.parse("[null,false,0]") say(json.stringify(data)) say(data[0] ?? 42)','[null,false,0]\n42\n')
    both('let n=input("name: ") say("Hi {n}")','name: Hi NEXA\n','NEXA\n')
    src.write_text('let k=0 repeat 50000 {chance 20% {k++}} say(k)')
    hits=int(run(exe,src).stdout);assert 9000<hits<11000
    print('20% hits:',hits,'/ 50000')
    src.write_text(Path('examples/battle.nx').read_text())
    app.unlink();run(exe,'build',src,'-o',app)
    for command in [(exe,src),(app,)]:
        out=run(*command,stdin='AUTOCAT\nNEXA\n').stdout
        assert '残りHP 0' in out and '優勝は' in out
    print('Syntax and battle tests passed')
