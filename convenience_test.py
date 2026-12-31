"""0.8 syntax and conversions. Compare both engines, including diagnostics."""
import subprocess as sp
import os
from pathlib import Path
from tempfile import TemporaryDirectory

exe=Path('nexa').resolve()
cases=[
('print("A",1) say("B",2) print()', 'A 1\nB 2\n'),
('let n=255 let n=n.hex print(n,n.type,n.int)', '0xff string 255'),
('let 変数名 = 255 let 変数名 = 変数名.hex print(変数名)', '0xff'),
('let 金額=1_500 print("税込{(金額*1.1).round}円")','税込1650円'),
('let 日本語={名前:"花",年齢:20} 日本語.年齢++ print(日本語.名前,日本語.年齢)', '花 21'),
('let 値=[1,2,3] print(値.map(数 => 数.hex).join(","))','0x1,0x2,0x3'),
('print(0xff,0XFF,0B1010,0o77,1_000,1_234.5_0)','255 255 10 63 1000 1234.5'),
('print(255.hex,255.hex(),15.hex(4),(-10).hex,0.hex)', '0xff 0xff 0x000f -0xa 0x0'),
('print(255.bin,15.bin(8),(-8).oct(3))','0b11111111 0b00001111 -0o010'),
('print(hex(255),bin(5,8),oct(64),int("ff",16))','0xff 0b00000101 0o100 255'),
('print("0xFF".int,"  -0b101 ".int,"ff".int(16),"z".int(36))','255 -5 255 35'),
('print("-9223372036854775808".int.hex.int,0x7fff_ffff_ffff_ffff.hex)', '-9223372036854775808 0x7fffffffffffffff'),
('print(false.int,true.int,(3.9).int,(-2.7).int,"0.125".float)','0 1 3 -2 0.125'),
('print(true.str,0.bool,1.bool,"false".bool,"1".bool,null.bool)','true false true false true false'),
('print(1.type,2.0.type,"a".type,null.type,true.type,[].type,{}.type)','i64 f64 string null bool array dict'),
('print("ab".len,"あ".len,"あ".length,"猫🐈".length,"".empty)','2 3 1 2 true'),
('print(" neXa ".trim.upper,"ABC".lower(),"a-b-c".replace("-","/"))','NEXA abc a/b/c'),
('print("a,,b,".split(",").join("|"),"abc".contains("b"),"abc".startsWith("a"),"abc".endsWith("z"))','a||b| true true false'),
('print([2,3,4].sum,[].sum,[].first ?? 42,[1,2].last,[].empty,[2,3].contains(3))','9 0 42 2 true true'),
('print({a:1,b:2}.keys,{x:1}.values,{a:1}.contains("a"))','[a, b] [1] true'),
('let d={hex:7,len:99,upper:"field"} print(d.hex,d.len,d.len(),d.upper,d?.bin ?? 3)','7 99 3 field 3'),
('print((-7).abs,(-1.5).round,(-1.1).floor,(-1.1).ceil)','7 -2 -2 -1'),
('print(null?.hex ?? "none", " 15 ".trim.int.hex(4))','none 0x000f'),
('write("A") printf("%s %04X %08b %o %.2f %%\\n","B",15,3,8,1.2) print("C")','AB 000F 00000011 10 1.20 %\nC'),
('write("result.txt","saved") print(read("result.txt"))','saved'),
('let n=15 let old=()=>n let n=n.hex print(n,old())','0xf 15'),
('print(input("n=").trim.int.hex)','n=0xff'),
('let x=0x10 for i in 0..5 {x+=i} print(x.hex)', '0x1a'),
('print("0o77".int.hex.upper,"0XFF".int.bin.int)','0X3F 255'),
('print(0xff.hex.int(16), 0b1010.hex(4),0o12.int)','255 0x000a 10'),
]
for bad in ['"ff".int','"1.0a".float','"9223372036854775808".int','"1".int(1)','"gg".int(16)','"2".int(2)','3.hex(-1)','1.bin(1025)','"x".split("")','"foo".bool','"x".hex','(-9223372036854775807-1).abs','"".int']:
    cases.append(('try {print('+bad+')} catch e {print("caught")}','caught'))
for bad in ['printf("%d","x")','printf("%q",1)','printf("%d")','printf("x",1)','printf("%99999d",9)']:
    cases.append(('try {'+bad+'} catch e {print("caught")}','caught'))
invalid=['0x','0b102','0o8','0x_FF','1__2','0x12_','9223372036854775808','1.hex(1,2)','"a".trim(1)','"a".split()']
with TemporaryDirectory() as d:
    root=Path(d);src=root/'a.nx';app=root/'a'
    def run(*args,ok=True):
        r=sp.run(args,timeout=120,cwd=root,input=' 255 \n',text=True,capture_output=True,env={**os.environ,'NO_COLOR':'1'})
        assert r.returncode==(0 if ok else 1),(args,r)
        return r
    def both(code,want):
        src.write_text(code)
        app.unlink(missing_ok=True)
        run(exe,'build',src,'-o',app)
        for cmd in [[exe,src],[app]]:
            r=run(*cmd)
            assert r.stdout==want,(r.stdout,want)
    for i,(code,want) in enumerate(cases):
        src.write_text(code)
        r=run(exe,src)
        assert r.stdout==want+'\n',(i,code,r)
    for bad in invalid:
        src.write_text('print('+bad+')')
        run(exe,'check',src,ok=False)
    for bad in ['let x=1 let x=2','const x=1 let x=x.hex','let x=1 let x=x+1']:
        src.write_text(bad);run(exe,'check',src,ok=False)
    both('\n'.join('if true {'+s+'}' for s,_ in cases),''.join(w+'\n' for _,w in cases))
    both('fn 二倍(x)=>x*2 class User {let age:i64 fn years(self){return self.age}} let a=User(21) print(二倍(a.years()).hex(4))','0x002a\n')
    both('async fn f(n){return n.hex} print(await f(255))','0xff\n')
    src.write_text('debug(1)\nwarn("warning")\nerror("oops")\nprint("ok")')
    app.unlink();run(exe,'build',src,'-o',app)
    for cmd in [[exe,src],[app]]:
        r=run(*cmd)
        assert r.stdout=='ok\n' and r.stderr=='[DEBUG 1行目] i64=1\n[WARN 2行目] warning\n[ERROR 3行目] oops\n',r
    print(len(cases),'output/conversion cases,',len(invalid)+3,'invalid cases, class, async and diagnostic tests passed')
