"""Loop through every additional package. Pass --full for Python extras."""
from pathlib import Path
import tempfile,os,sys,subprocess as sp,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'tools'))
from extensions import TABLE
cases={
'stats':'mean([1,2,3]) == 2','decimal':'add("0.1","0.2") == "0.3"','fractions':'reduce(2,4) == "1/2"',
'geometry':'hypot(3,4) == 5','combinatorics':'choose(5,2) == 10','calendar':'leap(2024)',
'date':'add("2024-02-28",1) == "2024-02-29"','path':'suffix("a.txt") == ".txt"','glob':'match("a.txt","*.txt")',
'html':'text("<p>Hi</p>") == "Hi"','ini':'parse("[a]\\nx=1").a.x == "1"','toml':'parse("x=1").x == 1',
'unicode':'category("A") == "Lu"','textwrap':'wrap("a b",1).len == 2','diff':'lines("a","b").len == 2',
'colors':'rgb(0,1,1).first == 255','emoji':'lookup("GRINNING FACE") == "😀"','counter':'counts(["a","a"]).a == 2',
'heap':'largest(2,[1,3,2]).first == 3','bisect':'left([1,3,5],2) == 1','system':'cores() >= 1',
'gzip':'decompress(gzip.compress("圧縮")) == "圧縮"','zip':'valid("missing.zip") == false',
'mime':'type("a.txt") == "text/plain"','telegram':'payload(123,"test").text == "test"',
'flask':'get("/hello","world") == "world"','fastapi':'schema("/hello","data").paths.keys.first == "/hello"',
'numpy':'dot([1,2],[3,4]) == 11','pandas':'columns([{a:1}]).first == "a"',
'pillow':'create("sample.png",10,10,"red") && pillow.size("sample.png").first == 10',
'pygame':'image("sprite.png",10,10,"blue") && pygame.collide([0,0,2,2],[1,1,2,2])',
'mysql':'version().len > 0','yaml':'parse("x: 1").x == 1','excel':'save("data.xlsx",[[1,2]])',
'plot':'line("plot.png",[1,3,2])','scipy':'norm([3,4]) == 5',
'gui':'functions().len > 0','browser':'functions().len > 0','audio':'functions().len > 0'}
assert set(cases)<=set(TABLE)  # TABLEには標準ライブラリ分も含まれる
opts=json.loads((root/'tools/extras.json').read_text())
with tempfile.TemporaryDirectory() as d:
    src=Path(d)/'libs.nx';app=Path(d)/'app'
    picks=[k for k in cases if k not in opts or '--full' in sys.argv]
    src.write_text(''.join('import '+k+'\n' for k in picks)+''.join('if !('+k+'.'+cases[k]+') {throw "'+k+'"}\n' for k in picks)+'print("ok")')
    def run(*args):
        r=sp.run(args,cwd=d,text=True,capture_output=True,timeout=150,env=dict(os.environ,MPLBACKEND='Agg',PYGAME_HIDE_SUPPORT_PROMPT='1'))
        assert r.returncode==0,r
        return r.stdout
    assert run(root/'nexa',src).strip()=='ok'
    run(root/'nexa','build',src,'-o',app)
    assert run(app).strip()=='ok'
    print(len(picks),'new package tests passed in VM and executable')
