import os, subprocess as sp, tempfile, threading, time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer

class Server(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write("成功".encode())
    def do_POST(self):
        body=self.rfile.read(int(self.headers['Content-Length']))
        self.send_response(201)
        self.end_headers()
        self.wfile.write(body)
    def log_message(self,*args): pass

with tempfile.TemporaryDirectory() as tmp, HTTPServer(('127.0.0.1',0),Server) as server:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    d=Path(tmp);src=d/'main.nx';app=d/'result'
    def run(*args,ok=True):
        r=sp.run(args,input='NEXA\n',text=True,capture_output=True,timeout=120,
                 env=dict(os.environ,HOME=tmp,NO_PROXY='127.0.0.1'))
        assert (r.returncode==0)==ok,r
        return r
    src.write_text('''import requests
fn plus(x,y) => x+y
fn unused() {return "unused"}
name = input("名前?")
age = 17
age = age+1
print("{name} {age}")
n = 0
repeat 5 {n+=1}
for i in 1..10 {n+=i}
print(n)
chance 0% {print(0)} else chance 100% {print(1)} else {print(2)}
result = [1,2,3,4,5]
    |> filter(x => x>2)
    |> map(x => x*2)
    |> sum()
print(result, result |> plus(2))
print("hello".reverse, "あ😊".reverse, 1000.comma, (-1234567).comma, 3.14159.round(2))
print(random(9,9),now()>0)
sleep(0.02)
res = requests.get("http://127.0.0.1:PORT")
print(res.status_code,res.text)
url = "http://127.0.0.1:PORT"
print(requests.post(url,"abc").text)
print(requests.post_json(url,[123]).text)
print(requests.request("POST",url,"def",{}).status_code)
s = "AB"
copy = s
s += s
s += copy
print(s, copy)
x = 0
repeat 3 { x += 2 }
if x > 5 {print(x)}
print([1,2,3].reverse.first)
'''.replace('PORT',str(server.server_port)))
    expected='名前?NEXA 18\n50\n1\n24 26\nolleh 😊あ 1,000 -1,234,567 3.14\n9 1\n200 成功\nabc\n[123]\n201\nABABAB AB\n6\n3\n'
    run('./nexa','check',src,'--no-install',ok=False)
    actual=run('./nexa',src).stdout;assert actual==expected,repr(actual)
    assert {p.name for p in (d/'.nexa/packages').iterdir()} >= {'requests','http','json','url'}
    run('./nexa','check',src,'--frozen')
    for i in range(2):
        start=time.monotonic()
        run('./nexa','build',src,'-o',app)
        print('build ms',round(1000*(time.monotonic()-start)))
        assert run(app).stdout==expected
        app.unlink()
    src.write_text('print(123)')
    run('./nexa','build',src,'-o',app)
    assert run(app).stdout=='123\n'
    app.unlink()
    run('./nexa','build',src,'-o',app,'--no-cache')
    assert run(app).stdout=='123\n'
    for bad in ['const n=1 n=2','if true {x=1} print(x)','sleep(-1)','print(random(2,1))','print(1.2.round(16))','print(1 |> sum())','x += 1']:
        src.write_text(bad);run('./nexa',src,ok=False)
    src.write_text('name="test"\nprint(nmae)')
    error=run('./nexa',src,ok=False).stderr
    assert '「name」' in error and '2行目' in error and '^' in error,error
    server.shutdown()
    print('v0.9 tests passed')
