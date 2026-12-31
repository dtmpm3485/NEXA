"""Offline integration tests. Only loopback and in-memory Discord fixtures."""
import socketserver
import json,subprocess,threading,tempfile,sys,os,time,queue,shutil
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from unittest.mock import patch
sys.path.insert(0,str(Path('tools').resolve()))
import worker as w
from websockets.sync.server import serve
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200);self.end_headers();self.wfile.write(b'local')
    def do_POST(self):
        data=self.rfile.read(int(self.headers['Content-Length']))
        self.send_response(200);self.end_headers();self.wfile.write(data)
    def log_message(self,*args):pass
def echo(ws):
    ws.send(ws.recv())
class StreamEcho(socketserver.BaseRequestHandler):
    def handle(self):self.request.sendall(self.request.recv(100))
class DatagramEcho(socketserver.BaseRequestHandler):
    def handle(self):
        data,conn=self.request;conn.sendto(data,self.client_address)
tcp=socketserver.TCPServer(('127.0.0.1',0),StreamEcho)
udp=socketserver.UDPServer(('127.0.0.1',0),DatagramEcho)
http=ThreadingHTTPServer(('127.0.0.1',0),Handler)
with serve(echo,'127.0.0.1',0) as ws, tempfile.TemporaryDirectory() as d:
    for srv in [http,ws,tcp,udp]:threading.Thread(target=srv.serve_forever,daemon=True).start()
    root=Path(d)
    def run(*args,ok=True):
        r=subprocess.run(args,timeout=90,capture_output=True,text=True,env={**os.environ,'NO_PROXY':'127.0.0.1','DISCORD_BOT_TOKEN':'','NEXA_PYTHON_CALLS':'statistics.mean'})
        assert (r.returncode==0)==ok,r
        return r.stdout
    f=root/'main.nx'
    names=sorted(w.API)
    imports=''.join(f'import "pkg:{n}" as {n}\n' for n in names)
    f.write_text(imports+'''
say(python.call("statistics.mean", [[2,4]]))
say(discord.payload("ok").content)
say(strings.upper("nexa"))
say(sqlite.query(":memory:", "SELECT 42 as v", [])[0].v)
say(json.parse(json.stringify([1,2,3]))[1])
say(regex.matches("ab","abc"))
say(base64.decode(base64.encode("日本語")))
say(env.get("NEXA_MISSING_TEST", "ok"))
say(len(hash.sha256("test")))
say(csv.parse("a,b")[0][1])
say(convert.integer("23"))
say(random.integer(5,5))
say(math.sqrt(9))
say(collections.sort([4,1])[0])
say(len(uuid.v4()))
say(time.now() > 0)
say(url.decode(url.encode("a b")))
say(fs.exists("nexa.cpp"))
say(http.get("http://127.0.0.1:HTTP_PORT").body)
say(http.post_json("http://127.0.0.1:HTTP_PORT",[1]).body)
let conn = websocket.open("ws://127.0.0.1:WS_PORT")
websocket.send(conn,"echo")
say(websocket.recv(conn))
websocket.close(conn)
let t = tcp.connect("127.0.0.1", TCP_PORT)
tcp.send(t,"stream")
say(tcp.recv(t,100))
tcp.close(t)
let u = udp.connect("127.0.0.1", UDP_PORT)
udp.send(u,"packet")
say(udp.recv(u))
udp.close(u)
'''.replace('TCP_PORT',str(tcp.server_address[1])).replace('UDP_PORT',str(udp.server_address[1])).replace('HTTP_PORT',str(http.server_port)).replace('WS_PORT',str(ws.socket.getsockname()[1])))
    expected='3\nok\nNEXA\n42\n2\ntrue\n日本語\nok\n64\nb\n23\n5\n3\n1\n36\n1\na b\ntrue\nlocal\n[1]\necho\nstream\npacket\n'
    out=run('./nexa',f)
    assert out==expected,(out,expected)
    run('./nexa','build',f,'--frozen','-o',root/'app')
    assert run(root/'app')==expected
    shutil.copyfile('demos/bot.nx',f)
    run('./nexa','check',f)
    run('./nexa',f,ok=False)
    http.shutdown();ws.shutdown();tcp.shutdown();udp.shutdown()
    print('All',len(names),'packages passed in VM and built executable')
class Fake:
    def __init__(self):
        self.q=queue.Queue()
        self.q.put({'op':10,'d':{'heartbeat_interval':40}})
        self.pulses=0
    def recv(self,timeout):
        try:return json.dumps(self.q.get(timeout=timeout))
        except queue.Empty:raise TimeoutError
    def send(self,packet):
        data=json.loads(packet)
        if data['op']==2:
            assert data['d']['intents']==33281
            for bot in [True,False]:
                self.q.put({'op':0,'s':1,'t':'MESSAGE_CREATE','d':{'content':'bot' if bot else '!ping','author':{'id':'1','bot':bot},'id':'2','channel_id':'3'}})
        elif data['op']==1:self.pulses+=1;self.q.put({'op':11})
    def close(self):pass
with patch.dict(os.environ,{'DISCORD_BOT_TOKEN':'offline-fixture'}):
    stub=Fake();gw=w.Gateway(33281,lambda *args,**kwargs:stub)
    assert gw.next()['content']=='!ping'
    time.sleep(.15);gw.close();assert stub.pulses>=1
    with patch.object(w,'request',side_effect=[{'status':429,'body':'{"retry_after":0}'},{'status':200,'body':'{"id":"4"}'}]) as req:
        assert w.send('3','Pong!')['id']=='4'
        assert req.call_count==2 and req.call_args.args[1].endswith('/channels/3/messages')
        assert json.loads(req.call_args.args[2])['allowed_mentions']=={'parse':[]}
print('Discord simulation passed')
with patch.dict(os.environ,{'DISCORD_BOT_TOKEN':'offline-fixture'}):
    stub=Fake();gw=w.Gateway(33281,lambda *a,**k:stub)
    assert gw.next()['kind']=='message'
    w.gateway=gw
    stub.q.put({'op':0,'t':'INTERACTION_CREATE','d':{'type':2,'id':'123','data':{'name':'ping'},'token':'fixture-only'}})
    event=gw.next()
    assert event['kind']=='command' and event['name']=='ping' and 'token' not in event
    with patch.object(w,'request',return_value={'status':204,'body':''}) as req:
        assert w.register_slash('1','2','ping','test')
        assert req.call_args.args[1].endswith('/applications/1/guilds/2/commands')
        assert w.slash_reply(event['reply_id'],'Pong!')
        assert json.loads(req.call_args.args[2])['type']==4
        try:w.slash_reply(event['reply_id'],'again')
        except ValueError:pass
        else:raise AssertionError('duplicate reply')
    w.disconnect()
print('Slash command fixture passed')
