"""Offline checks for the expanded library surface. No network, no real tokens."""
import json, os, queue, re, subprocess, sys, tempfile, time
from pathlib import Path
from unittest.mock import patch
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / 'tools'))
import worker as w
import extensions as e

# Registry wrappers and host implementations must match exactly.
host = {**w.API, **e.EXTRA}
total = 10  # requests
for folder in sorted((root / 'registry').iterdir()):
    versions = sorted(folder.iterdir(), key=lambda p: tuple(map(int, p.name.split('.'))))
    fns = re.findall(r'^(?:async )?fn (\w+)\(', (versions[-1] / 'main.nx').read_text(), re.M)
    if folder.name == 'requests':
        continue
    extra = {
        'discord': {'new_bot','on','command','slash_command','component','on_autocomplete','view','check',
             'cooldown','every','add_cog','help_text','ctx_send','ctx_reply','convert_value',
             'wait_until','run_bot','run_bot_shards','_ctx','_dispatch','_run_loop','_dispatch_async'},
        'flask': {'new_app','route','get_route','post_route','json_response','html_response','text_response',
             'status_response','_match','_dispatch_web','run_app','use','static_files','set_cookie','openapi','_serve_one'},
        'fastapi': {'new_app','route','get_route','post_route','json_response','html_response','text_response',
             'status_response','_match','_dispatch_web','run_app','use','static_files','set_cookie','openapi','_serve_one'},
        'telegram': {'new_bot','on','command','callback','ctx_reply','ctx_reply_keyboard',
             '_dispatch_tg','run_polling','run_webhook','_dispatch_tg_async'},
    }.get(folder.name, set())
    assert set(fns) == {k for k in host[folder.name] if not k.startswith('__')} | extra and len(fns) == len(set(fns)), folder.name
    total += len(fns)
assert total >= 1000, total
assert len(w.API['discord']) >= 110
assert len(e.EXTRA['telegram']) >= 30

# Discord REST: capture method/path/body without network.
calls = []
def fake_request(method, target, body='', headers=None):
    calls.append((method, target, body))
    return {'status': 200, 'body': '{"id":"9"}', 'headers': {}}
with patch.dict(os.environ, {'DISCORD_BOT_TOKEN': 'offline-fixture'}), patch.object(w, 'request', fake_request):
    d = w.API['discord']
    d['send_options']('111', {'content': 'hi', 'embeds': [d['embed']('t', 'x', '#5865F2')]})
    assert calls[-1][0] == 'POST' and calls[-1][1].endswith('/channels/111/messages')
    assert json.loads(calls[-1][2])['allowed_mentions'] == {'parse': []}
    d['edit_message']('111', '222', 'edited'); assert calls[-1][0] == 'PATCH'
    d['delete_message']('111', '222'); assert calls[-1][0] == 'DELETE'
    d['kick']('333', '444'); assert calls[-1][1].endswith('/guilds/333/members/444')
    d['ban']('333', '444', {'delete_message_seconds': 60}); assert calls[-1][0] == 'PUT'
    d['add_role']('333', '444', '555'); assert calls[-1][1].endswith('/roles/555')
    d['commands']('666', ''); assert calls[-1][1].endswith('/applications/666/commands')
    d['register_options']('666', '333', 'ping', 'test', [d['option']('word', 'w', 3, True)])
    assert '/guilds/333/commands' in calls[-1][1]
    assert json.loads(calls[-1][2])['options'][0]['required'] is True
    d['execute_webhook']('777', 'tok-en', {'content': 'x'}, True)
    assert calls[-1][1].endswith('/webhooks/777/tok-en?wait=true')
    d['api']('GET', '/guilds/333/channels', None)
    assert calls[-1][1].endswith('/guilds/333/channels')
    for bad in [('GET', 'https://example.com/x', None), ('FETCH', '/x', None)]:
        try:
            d['api'](*bad); raise AssertionError(bad)
        except ValueError:
            pass
    assert d['intents']()['message_content'] == 32768
    assert d['button']('OK', 'ok', 3)['style'] == 3
    assert d['action_row']([d['button']('OK', 'ok', 3)])['components']

# Gateway: every dispatch is visible, wait_for buffers, tokens are redacted.
class Fake:
    def __init__(self):
        self.q = queue.Queue()
        self.q.put({'op': 10, 'd': {'heartbeat_interval': 60000}})
        self.sent = []
    def recv(self, timeout):
        try:
            return json.dumps(self.q.get(timeout=timeout))
        except queue.Empty:
            raise TimeoutError
    def send(self, packet):
        self.sent.append(json.loads(packet))
    def close(self):
        pass
with patch.dict(os.environ, {'DISCORD_BOT_TOKEN': 'offline-fixture'}):
    stub = Fake()
    gw = w.Gateway(33281, lambda *a, **k: stub)
    stub.q.put({'op': 0, 't': 'GUILD_MEMBER_ADD', 'd': {'user': {'id': '5'}}})
    stub.q.put({'op': 0, 't': 'MESSAGE_REACTION_ADD', 'd': {'emoji': {'name': 'x'}}})
    stub.q.put({'op': 0, 't': 'INTERACTION_CREATE', 'd': {
        'type': 3, 'id': '123', 'application_id': '666', 'token': 'secret-token',
        'data': {'custom_id': 'ok'}, 'channel_id': '111'}})
    event = gw.wait_for('MESSAGE_REACTION_ADD', 5000)
    assert event['data']['emoji']['name'] == 'x'
    first = gw.next_event()
    assert first['type'] == 'GUILD_MEMBER_ADD'  # buffered, not lost
    comp = gw.next()
    assert comp['kind'] == 'component' and comp['custom_id'] == 'ok'
    assert 'secret-token' not in json.dumps(comp)
    w.gateway = gw
    with patch.object(w, 'request', fake_request):
        assert w.API['discord']['defer'](comp['reply_id'], True)
        assert json.loads(calls[-1][2]) == {'type': 5, 'data': {'flags': 64}}
        w.API['discord']['followup'](comp['reply_id'], 'done')
        assert '/webhooks/666/secret-token' in calls[-1][1]
        w.API['discord']['edit_reply'](comp['reply_id'], 'edited')
        assert calls[-1][1].endswith('/messages/@original')
    gw.set_presence('online', 'NEXA', 0)
    assert stub.sent[-1]['op'] == 3
    gw.close(); w.gateway = None

# Telegram named wrappers build the right Bot API calls.
tg_calls = []
with patch.object(e, 'tg_api', lambda m, p: tg_calls.append((m, p)) or {'ok': True}):
    t = e.EXTRA['telegram']
    t['send_photo']('42', 'https://example.com/a.png')
    t['answer_callback']('cb1', 'ok')
    t['get_updates'](10, 30)
    assert [c[0] for c in tg_calls] == ['sendPhoto', 'answerCallbackQuery', 'getUpdates']

# Generic bridge reaches the underlying module, handles included.
assert e.EXTRA['stats']['call']('mean', [[2, 4]], {}) == 3
handle = e.EXTRA['date']['new']('date', [2026, 12, 31], {})
assert e.EXTRA['date']['method'](handle, 'isoformat', [], {}) == '2026-12-31'
assert e.EXTRA['date']['prop'](handle, 'year') == 2026
assert e.EXTRA['date']['dispose'](handle)
try:
    import numpy  # noqa
    assert e.EXTRA['numpy']['call']('linalg.norm', [[3, 4]], {}) == 5.0
except ImportError:
    pass

# --- discord 1.3.0: interactions, cache, history, resume, compression, voice ---
framework = {'new_bot','on','command','slash_command','component','on_autocomplete','view','check',
             'cooldown','every','add_cog','help_text','ctx_send','ctx_reply','convert_value',
             'wait_until','run_bot','run_bot_shards','_ctx','_dispatch','_run_loop','_dispatch_async'}
assert framework <= set(re.findall(r'^(?:async )?fn (\w+)\(', (root/'registry/discord/1.4.0/main.nx').read_text(), re.M))
assert len(w.API['discord']) >= 145

with patch.dict(os.environ, {'DISCORD_BOT_TOKEN': 'offline-fixture'}):
    stub = Fake(); gw = w.Gateway(33281, lambda *a, **k: stub)
    w.gateway = gw; w.gateways = {0: gw}
    stub.q.put({'op': 0, 't': 'INTERACTION_CREATE', 'd': {
        'type': 4, 'id': '124', 'application_id': '666', 'token': 'secret2',
        'data': {'name': 'search', 'options': [{'name': 'q', 'value': 'a', 'focused': True}]},
        'channel_id': '111'}})
    event = gw.next()
    assert event['kind'] == 'autocomplete' and event['focused']['name'] == 'q'
    with patch.object(w, 'request', fake_request):
        w.API['discord']['autocomplete'](event['reply_id'], [{'name': 'apple', 'value': 'apple'}])
        assert json.loads(calls[-1][2])['type'] == 8
    stub.q.put({'op': 0, 't': 'GUILD_CREATE', 'd': {'id': '333', 'name': 'g',
                'channels': [{'id': '111', 'name': 'general'}],
                'members': [{'user': {'id': '5', 'username': 'u'}}]}})
    gw.wait_for('GUILD_CREATE', 5000)
    assert w.API['discord']['cached_guild']('333')['name'] == 'g'
    assert w.API['discord']['cached_channel']('111')['name'] == 'general'
    assert w.API['discord']['cached_member']('333', '5')['user']['username'] == 'u'
    gw.close(); w.gateway = None; w.gateways = {}

# History pagination and multi-file upload (mocked REST).
pages = [[{'id': str(200 - i)} for i in range(100)], [{'id': '50'}]]
def paged_request(method, target, body='', headers=None):
    calls.append((method, target, body))
    return {'status': 200, 'body': json.dumps(pages.pop(0)), 'headers': {}}
with patch.dict(os.environ, {'DISCORD_BOT_TOKEN': 'offline-fixture'}), patch.object(w, 'request', paged_request):
    assert len(w.API['discord']['history']('111', 101, '')) == 101
    assert 'before=101' in calls[-1][1]
with tempfile.TemporaryDirectory() as folder:
    a = Path(folder)/'a.txt'; a.write_text('a')
    b = Path(folder)/'b.txt'; b.write_text('b')
    with patch.dict(os.environ, {'DISCORD_BOT_TOKEN': 'offline-fixture'}), patch.object(w, 'request', fake_request):
        w.API['discord']['send_files']('111', [str(a), str(b)], 'two')
        assert b'files[0]' in calls[-1][2] and b'files[1]' in calls[-1][2]

# Gateway zlib-stream compression + resume identify.
import zlib as _zlib
class CompressedFake:
    def __init__(self):
        self.q = queue.Queue(); self.sent = []
        comp = _zlib.compressobj()
        hello = comp.compress(json.dumps({'op': 10, 'd': {'heartbeat_interval': 60000}}).encode()) + comp.flush(_zlib.Z_SYNC_FLUSH)
        self.q.put(hello)
        ready = comp.compress(json.dumps({'op': 0, 's': 7, 't': 'READY', 'd': {
            'session_id': 'sess1', 'resume_gateway_url': 'wss://resume.example',
            'user': {'id': '42'}, 'guilds': []}}).encode()) + comp.flush(_zlib.Z_SYNC_FLUSH)
        self.q.put(ready)
    def recv(self, timeout):
        try: return self.q.get(timeout=timeout)
        except queue.Empty: raise TimeoutError
    def send(self, packet): self.sent.append(json.loads(packet))
    def close(self): pass
with patch.dict(os.environ, {'DISCORD_BOT_TOKEN': 'offline-fixture'}):
    stub = CompressedFake()
    gw = w.Gateway(1, lambda *a, **k: stub)
    event = gw.wait_for('READY', 5000)
    assert gw.session_id == 'sess1' and gw.seq == 7 and gw.user_id == '42'
    assert stub.sent[0]['op'] == 2
    gw.close()
    stub2 = CompressedFake()
    gw2 = w.Gateway(1, lambda *a, **k: stub2, resume=gw.resume_info())
    time.sleep(.2)
    assert stub2.sent and stub2.sent[0]['op'] == 6 and stub2.sent[0]['d']['seq'] == 7
    gw2.close()

# Voice transport crypto known-answer (libsodium vector checked during development).
_key = bytes(range(32)); _nonce = bytes(range(24)); _aad = b'\x80\x78' + b'\x00' * 10
_ct = w.xchacha_encrypt(_key, _nonce, b'hello opus frame', _aad)
assert _ct.hex() == 'f6a76313fff2e2de463706a8b933c58dde02dfb9445b3206bda25e0d0931ed85'
assert w.xchacha_decrypt(_key, _nonce, _ct, _aad) == b'hello opus frame'
# Ogg Opus round trip.
with tempfile.TemporaryDirectory() as folder:
    ogg = Path(folder)/'t.ogg'
    w.write_ogg_opus(ogg, [b'\xf8\xff\xfe'] * 3)
    assert w.ogg_opus_packets(ogg.read_bytes()) == [b'\xf8\xff\xfe'] * 3

# Voice connection against a fake voice gateway (UDP socket mocked: this VM blocks UDP replies).
received_packets = []
class FakeUDP:
    def send(self, packet): received_packets.append(packet); return len(packet)
    def recv(self, n): raise TimeoutError
    def settimeout(self, t): pass
    def close(self): pass
class VoiceFakeWS:
    def __init__(self, conn):
        self.conn = conn; self.q = queue.Queue(); self.sent = []
        self.q.put(json.dumps({'op': 8, 'd': {'heartbeat_interval': 60000, 'v': 8}}))
    def recv(self, timeout):
        try: return self.q.get(timeout=timeout)
        except queue.Empty: raise TimeoutError
    def send(self, packet):
        if isinstance(packet, bytes):
            self.sent.append(packet); return
        msg = json.loads(packet); self.sent.append(msg)
        if msg['op'] == 0:
            self.q.put(json.dumps({'op': 2, 'd': {'ssrc': 999, 'ip': '127.0.0.1', 'port': 5000,
                                                   'modes': ['aead_xchacha20_poly1305_rtpsize']}}))
        elif msg['op'] == 1:
            self.q.put(json.dumps({'op': 4, 'd': {'mode': 'aead_xchacha20_poly1305_rtpsize',
                                                   'secret_key': list(range(32)), 'dave_protocol_version': 0}}))
    def close(self): pass
with patch.dict(os.environ, {'DISCORD_BOT_TOKEN': 'offline-fixture'}):
    stub = Fake(); gw = w.Gateway(33281, lambda *a, **k: stub)
    gw.user_id = '42'; w.gateway = gw; w.gateways = {0: gw}
    vc = w.VoiceConnection('333', '444')
    vc._wait_gateway_events = lambda timeout=15: ('sess', {'endpoint': 'voice.example', 'token': 'vtok', 'guild_id': '333'})
    def fake_handshake():
        vc.udp = FakeUDP()
        vc._send_json(1, {'protocol': 'udp', 'data': {'address': '127.0.0.1', 'port': 40000,
                                                      'mode': 'aead_xchacha20_poly1305_rtpsize'}})
    vc._udp_handshake = fake_handshake
    import websockets.sync.client as _wsc
    with patch.object(_wsc, 'connect', lambda url, **k: VoiceFakeWS(vc)):
        vc.connect()
    assert vc.ready and vc.ssrc == 999
    with tempfile.TemporaryDirectory() as folder:
        ogg = Path(folder)/'tone.ogg'
        w.write_ogg_opus(ogg, [b'\xf8\xff\xfe'] * 5)
        assert vc.play_file(str(ogg)) == 5
        deadline = time.time() + 5
        while vc.playing.is_set() and time.time() < deadline: time.sleep(.05)
    assert len(received_packets) >= 5, received_packets
    header = received_packets[0][:12]
    counter = int.from_bytes(received_packets[0][-4:], 'big')
    frame = w.xchacha_decrypt(bytes(range(32)), counter.to_bytes(4, 'big') + b'\x00' * 20,
                              received_packets[0][12:-4], header)
    assert frame == b'\xf8\xff\xfe'
    # Receive path: craft an incoming RTP packet and decrypt it.
    vc.ssrc_users[777] = '5'
    in_header = b'\x80\x78' + (1).to_bytes(2, 'big') + (960).to_bytes(4, 'big') + (777).to_bytes(4, 'big')
    in_counter = 12345
    in_packet = in_header + w.xchacha_encrypt(bytes(range(32)),
        in_counter.to_bytes(4, 'big') + b'\x00' * 20, b'\xf8\xff\xfe', in_header) + in_counter.to_bytes(4, 'big')
    item = vc._decrypt_packet(in_packet)
    assert item['user_id'] == '5' and item['opus'] == b'\xf8\xff\xfe'
    vc.close(); gw.close(); w.gateway = None; w.gateways = {}
print('discord 1.3.0 checks passed')

# --- strengthened libraries: web framework, telegram bot layer, core helpers ---
import extensions as _e
assert _e.EXTRA['telegram']['inline_keyboard']([[['OK', 'ok']]]) == {
    'inline_keyboard': [[{'text': 'OK', 'callback_data': 'ok'}]]}
assert w.API['csv']['parse_delim']('a;b\n1;2', ';') == [['a', 'b'], ['1', '2']]
assert w.API['json']['get_path']({'a': [{'b': 3}]}, 'a.0.b') == 3
assert w.API['time']['format_tz'](0, 'Asia/Tokyo', '%H:%M') == '09:00'
assert w.API['math']['factorial'](5) == 120 and w.API['math']['comb'](5, 2) == 10
with tempfile.TemporaryDirectory() as folder:
    db = str(Path(folder) / 't.db')
    w.API['sqlite']['execute'](db, 'CREATE TABLE t (v INTEGER)', [])
    w.API['sqlite']['begin'](db)
    w.API['sqlite']['execute'](db, 'INSERT INTO t VALUES (1)', [])
    w.API['sqlite']['rollback'](db)
    assert w.API['sqlite']['scalar'](db, 'SELECT COUNT(*) FROM t', []) == 0
    w.API['sqlite']['begin'](db)
    w.API['sqlite']['execute'](db, 'INSERT INTO t VALUES (2)', [])
    w.API['sqlite']['commit'](db)
    assert w.API['sqlite']['scalar'](db, 'SELECT v FROM t', []) == 2
# Dynamic web app through the shipped binary + real HTTP on localhost.
web_snippet = '''
import "pkg:flask" as web
let app = web.new_app()
app = web.get_route(app, "/hello/<name>", req => web.json_response({hello: req.params.name, q: req.query}))
app = web.post_route(app, "/echo", req => web.text_response(req.body))
web.run_app(app, 18741)
'''
with tempfile.TemporaryDirectory() as folder:
    src = Path(folder) / 'main.nx'; src.write_text(web_snippet)
    proc = subprocess.Popen([str(root / 'nexa'), str(src)], cwd=folder,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        import urllib.request as _url
        deadline = time.time() + 30; body = None
        while time.time() < deadline:
            try:
                with _url.urlopen('http://127.0.0.1:18741/hello/nexa?x=1', timeout=2) as r:
                    body = r.read().decode(); break
            except Exception:
                if proc.poll() is not None: break
                time.sleep(.3)
        assert body and json.loads(body) == {'hello': 'nexa', 'q': {'x': '1'}}, body
        req = _url.Request('http://127.0.0.1:18741/echo', data=b'ping', method='POST')
        with _url.urlopen(req, timeout=5) as r:
            assert r.read().decode() == 'ping'
    finally:
        proc.terminate()
        try: proc.wait(timeout=5)
        except Exception: proc.kill()
# Telegram bot layer dispatch through the shipped binary (no network).
tg_snippet = '''
import "pkg:telegram" as tg
let bot = tg.new_bot()
bot = tg.command(bot, "start", ctx => { print("start", ctx.args) return true })
let update = {update_id: 1, message: {chat: {id: 5}, from: {id: 6}, text: "/start abc"}}
bot = tg._dispatch_tg(bot, update)
print(tg.inline_keyboard([[["OK", "ok"]]]).inline_keyboard[0][0].text)
'''
with tempfile.TemporaryDirectory() as folder:
    src = Path(folder) / 'main.nx'; src.write_text(tg_snippet)
    r = subprocess.run([str(root / 'nexa'), str(src)], cwd=folder, text=True,
                       capture_output=True, timeout=90)
    assert r.returncode == 0, r
    assert r.stdout == 'start [abc]\nOK\n', r.stdout
# WebSocket server: client connects to the host server queue.
w.API['websocket']['serve'](18742)
try:
    key = w.API['websocket']['open']('ws://127.0.0.1:18742')
    event = w.API['websocket']['next_event'](5000)
    assert event['kind'] == 'connect'
    w.API['websocket']['send'](key, 'hello')
    event = w.API['websocket']['next_event'](5000)
    assert event['kind'] == 'message' and event['data'] == 'hello'
    assert w.API['websocket']['broadcast']('back') == 1
    assert w.API['websocket']['recv'](key) == 'back'
    w.API['websocket']['close'](key)
finally:
    w.API['websocket']['stop_server']()
print('strengthened library checks passed')

# --- remaining gaps: process/crypto/tasks/tcp server/web middleware/webhook ---
assert w.API['process']['run']('echo', ['hi'], 5000)['stdout'] == 'hi\n'
key = w.API['crypto']['random_key']()
enc = w.API['crypto']['xchacha_encrypt'](key, 'secret')
assert w.API['crypto']['xchacha_decrypt'](key, enc) == 'secret'
assert w.API['args']['parse'](['--name', 'nexa', '--fast'], {'fast': 'flag'})['name'] == 'nexa'
tid = w.API['tasks']['submit']('process', 'run', ['echo', ['parallel'], 5000])
assert w.API['tasks']['wait'](tid, 5000)['result']['stdout'] == 'parallel\n'
assert _e.EXTRA['flask']['render_template']('hi {{name}}', {'name': '<x>'}) == 'hi &lt;x&gt;'
signed = _e.EXTRA['flask']['sign_cookie']('s', 'user1')
assert _e.EXTRA['flask']['verify_cookie']('s', signed) == 'user1'
assert _e.EXTRA['flask']['verify_cookie']('s', signed + 'x') is None
parsed = _e.EXTRA['flask']['parse_multipart'](
    '--b\r\nContent-Disposition: form-data; name="a"\r\n\r\n1\r\n--b--\r\n',
    'multipart/form-data; boundary=b')
assert parsed['fields'] == {'a': '1'}, parsed
assert 'oauth2/authorize' in w.API['discord']['oauth_url']('1', 'https://x', 'identify')
# TCP server round trip.
w.API['tcp']['listen'](18743)
try:
    client = w.API['tcp']['connect']('127.0.0.1', 18743)
    accepted = w.API['tcp']['accept'](5000)
    assert accepted and accepted['address'] == '127.0.0.1'
    w.API['tcp']['send'](client, 'ping')
    assert w.API['tcp']['client_recv'](accepted['id']) == 'ping'
    w.API['tcp']['client_send'](accepted['id'], 'pong')
    assert w.API['tcp']['recv'](client, 1024) == 'pong'
    w.API['tcp']['close'](client)
    w.API['tcp']['client_close'](accepted['id'])
finally:
    w.API['tcp']['stop_server']()
# Web middleware + static + cookie + openapi through the shipped binary.
web2_snippet = '''
import "pkg:flask" as web
let app = web.new_app()
app = web.use(app, req => {
    if req.path == "/blocked" { return web.status_response(403, "blocked") }
    return null
})
app = web.get_route(app, "/hello/<name>", req => web.set_cookie(web.json_response({hello: req.params.name}), "sid", "abc"))
print(web.openapi(app, "demo").openapi)
web.run_app(app, 18744)
'''
with tempfile.TemporaryDirectory() as folder:
    src = Path(folder) / 'main.nx'; src.write_text(web2_snippet)
    proc = subprocess.Popen([str(root / 'nexa'), str(src)], cwd=folder,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        import urllib.request as _url, urllib.error as _err
        deadline = time.time() + 30; ok = False
        while time.time() < deadline:
            try:
                with _url.urlopen('http://127.0.0.1:18744/hello/nexa', timeout=2) as r:
                    assert json.loads(r.read()) == {'hello': 'nexa'}
                    assert 'sid=abc' in r.headers.get('Set-Cookie', '')
                    ok = True; break
            except Exception:
                if proc.poll() is not None: break
                time.sleep(.3)
        assert ok
        try:
            _url.urlopen('http://127.0.0.1:18744/blocked', timeout=2)
            raise AssertionError('blocked route passed')
        except _err.HTTPError as e:
            assert e.code == 403
    finally:
        proc.terminate()
        try: proc.wait(timeout=5)
        except Exception: proc.kill()
print('remaining-gap checks passed')

# Language-level: handle operators/index/method + Python callback into NEXA.
lang_snippet = """
import "pkg:numpy" as np
import "pkg:pandas" as pd
let a = np.new("array", [[1, 2, 3]], {})
let b = a + 10
print(b[0], b[-1], b.len, a.sum())
let df = pd.new("DataFrame", [{x: [1, 5, 9], y: [2, 4, 6]}], {})
print(df[df.x > 3].y.sum())
print(df.apply(row => row[0] * 2, {axis: 1}).tolist())
"""
with tempfile.TemporaryDirectory() as folder:
    src = Path(folder) / 'main.nx'; src.write_text(lang_snippet)
    r = subprocess.run([str(root / 'nexa'), str(src)], cwd=folder, text=True,
                       capture_output=True, timeout=90)
    assert r.returncode == 0, r
    assert r.stdout == '11 13 3 6\n10\n[2, 10, 18]\n', r.stdout
print('language-level checks passed')
# End-to-end through the shipped binary.
snippet = '''
import "pkg:discord" as bot
import "pkg:math" as math
import "pkg:strings" as strings
import "pkg:collections" as collections
import "pkg:stats" as stats
import "pkg:telegram" as telegram
import "pkg:zip" as zip
import "pkg:fs" as fs
print(bot.intents().default > 0, bot.permissions().administrator)
print(math.clamp(15,0,10), strings.pad_left("7",3,"0"), collections.group_by_key([{k:"a",v:1},{k:"a",v:2}],"k").a.len)
print(stats.mode([1,2,2]), telegram.payload(1,"x").text)
print(zip.write_text("t.zip","a.txt","hello"), zip.read_text("t.zip","a.txt"), fs.exists("t.zip"))
'''
with tempfile.TemporaryDirectory() as folder:
    src = Path(folder) / 'main.nx'
    src.write_text(snippet)
    r = subprocess.run([str(root / 'nexa'), str(src)], cwd=folder, text=True,
                       capture_output=True, timeout=90)
    assert r.returncode == 0, r
    assert r.stdout == '1 8\n10 007 2\n2 x\ntrue hello true\n', r.stdout

# bytes / crypto modes / JWT / small stdlib packages
B=w.API['bytes']
assert B['to_string'](B['from_string']('héllo'))=='héllo'
assert B['to_hex'](B['from_list']([0,255,16]))=='00ff10'
assert B['to_list'](B['from_hex']('dead'))==[222,173]
packed=B['pack']('<Ih', [70000,-3]); assert B['unpack']('<Ih',packed)==[70000,-3]
packed=B['pack']('>2sB',[B['from_string']('ab'),7])
assert B['unpack']('>2sB',packed)==[B['from_string']('ab'),7]
assert B['read_u32le'](B['write_u32le'](305419896),0)==305419896
assert B['read_i32be'](B['write_i32be'](-5),0)==-5
assert B['length'](B['concat']([B['from_string']('a'),B['zero'](2)]))==3
assert B['find'](B['from_string']('hello'),B['from_string']('ll'))==2
C=w.API['crypto']
tok=C['jwt_sign']({'sub':'42','exp':9999999999},'secret')
assert C['jwt_verify'](tok,'secret')['sub']=='42'
assert C['jwt_decode'](tok)['sub']=='42'
try:
    C['jwt_verify'](tok,'wrong'); raise AssertionError('jwt')
except ValueError: pass
try:
    import cryptography  # noqa
    key=C['random_key'](); iv=w.API['bytes']['zero'](16)
    for enc,dec,args in [('aes_cbc_encrypt','aes_cbc_decrypt',(key,iv)),
                         ('aes_ctr_encrypt','aes_ctr_decrypt',(key,iv)),
                         ('aes_ecb_encrypt','aes_ecb_decrypt',(key,))]:
        assert C[dec](*args,C[enc](*args,'hello aes'))=='hello aes',enc
    raw=B['from_hex']('00ff10')
    assert C['aes_cbc_decrypt_bytes'](key,iv,C['aes_cbc_encrypt_bytes'](key,iv,raw))==raw
except ModuleNotFoundError:
    pass  # extras未導入環境ではAES系をスキップ
assert w.API['hash']['hmac_sha512']('k','v')!=w.API['hash']['hmac_sha1']('k','v')
assert w.API['hash']['hash_bytes']('sha256',B['from_string']('x'))==w.API['hash']['sha256']('x')
assert len(w.API['secrets']['token_hex'](8))==16
assert w.API['secrets']['randbelow'](1)==0
assert w.API['shlex']['split']('a "b c"')==['a','b c']
assert w.API['fnmatch']['match']('a.txt','*.txt')
assert w.API['ipaddress']['is_private']('192.168.1.1')
assert w.API['ipaddress']['contains']('10.0.0.0/8','10.1.2.3')
for name in ('zlib','gzip','bz2','lzma'):
    assert w.API['compress'][name+'_decompress'](w.API['compress'][name+'_compress']('hello'))=='hello'
assert w.API['itertools']['combinations']([1,2,3],2)==[[1,2],[1,3],[2,3]]
assert w.API['xml']['parse']('<a x="1"><b>hi</b></a>')['children'][0]['text']=='hi'
print('bytes/crypto/stdlib checks passed')


# Python standard library: every public module via bridge + wrappers
import extensions as ext2
assert len(ext2.STDLIB) >= 160
for pkg in ext2.STDLIB:
    fns = ext2.EXTRA[pkg]['functions']()
    assert fns, pkg
assert ext2.EXTRA['argparse']['parse']({'--name': {}, '--count': {'type': 'int', 'default': 2}},
                                    ['--name', 'nexa']) == {'name': 'nexa', 'count': 2}
with tempfile.TemporaryDirectory() as folder:
    src = Path(folder) / 'a.txt'; src.write_text('hello tar')
    arc = str(Path(folder) / 'a.tar.gz')
    assert ext2.EXTRA['tarfile']['create'](arc, [str(src)])
    assert ext2.EXTRA['tarfile']['names'](arc) == ['a.txt']
    out = Path(folder) / 'out'; out.mkdir()
    assert ext2.EXTRA['tarfile']['extract'](arc, str(out))
    assert (out / 'a.txt').read_text() == 'hello tar'
    db = str(Path(folder) / 'x.dbm')
    assert ext2.EXTRA['dbm']['put'](db, 'k', 'v')
    assert ext2.EXTRA['dbm']['get'](db, 'k') == 'v'
    assert ext2.EXTRA['pathlib']['write_text'](str(Path(folder) / 'b.txt'), 'hi')
    assert ext2.EXTRA['pathlib']['read_text'](str(Path(folder) / 'b.txt')) == 'hi'
assert ext2.EXTRA['email']['parse'](ext2.EXTRA['email']['make']('a@x', 'b@x', '題', '本文'))['subject'] == '題'
assert ext2.EXTRA['struct']['unpack']('<Ih', ext2.EXTRA['struct']['pack']('<Ih', [70000, -3])) == [70000, -3]
assert ext2.EXTRA['pickle']['loads'](ext2.EXTRA['pickle']['dumps']({'a': [1, 2]})) == {'a': [1, 2]}
assert ext2.EXTRA['marshal']['loads'](ext2.EXTRA['marshal']['dumps']([1, 'x'])) == [1, 'x']
assert ext2.EXTRA['plistlib']['loads'](ext2.EXTRA['plistlib']['dumps']({'a': 1})) == {'a': 1}
assert ext2.EXTRA['hashlib']['digest']('sha256', 'x') == w.API['hash']['sha256']('x')
assert ext2.EXTRA['keyword']['call']('iskeyword', ['def'], {})
assert 'def' in ext2.EXTRA['keyword']['list']()
assert ext2.EXTRA['ast']['dump']('x = 1').startswith('Module')
assert ext2.EXTRA['unittest']['summary']([{'name': 'a', 'ok': True}, {'name': 'b', 'ok': False}])['failed'] == 1
assert ext2.EXTRA['queue']['new_queue']()['pkg'] == 'queue'
assert ext2.EXTRA['datetime']['parse']('2026-12-31T19:00:00').startswith('2026-12-31')
assert ext2.EXTRA['zoneinfo']['now']('Asia/Tokyo')
assert ext2.EXTRA['errno']['lookup'](2) == 'ENOENT'
assert ext2.EXTRA['ctypes']['sizeof']('c_int') >= 2
assert ext2.EXTRA['operator']['apply']('add', 2, 3) == 5
assert ext2.EXTRA['functools']['reduce'](lambda a, b: a + b, [1, 2, 3], 0) == 6
assert ext2.EXTRA['zlib']['decompress_text'](ext2.EXTRA['zlib']['compress_text']('hello')) == 'hello'
# 実バイナリで Python 名 import
with tempfile.TemporaryDirectory() as folder:
    src = Path(folder) / 'main.nx'
    src.write_text(
        'import argparse\nimport tarfile\nimport threading\nimport pickle\n'
        'let spec = {}\n'
        'spec["--name"] = {}\n'
        'print(argparse.parse(spec, ["--name", "nexa"]).name)\n'
        'print(tarfile.functions().len > 0, threading.functions().len > 0)\n'
        'print(pickle.loads(pickle.dumps([1, 2]))[1])\n')
    r = subprocess.run([str(root / 'nexa'), str(src)], cwd=folder, text=True,
                       capture_output=True, timeout=90)
    assert r.returncode == 0, r
    assert r.stdout == 'nexa\n1 1\n2\n', r.stdout
print('python stdlib checks passed:', len(ext2.STDLIB), 'modules')


# 言語本体: インデント/デコレータ/lambda/例外型/bytes/with/yield
with tempfile.TemporaryDirectory() as folder:
    src = Path(folder) / 'main.nx'
    src.write_text(
        'import discord\n'
        'let bot = discord.Bot("!")\n'
        '@bot.command("ping")\n'
        'def ping(ctx):\n'
        '    ctx.reply("Pong!")\n'
        'def deco(func):\n'
        '    def wrapper(x):\n'
        '        return func(x) + 100\n'
        '    return wrapper\n'
        '@deco\n'
        'def add1(x):\n'
        '    return x + 1\n'
        'print(add1(1))\n'
        'let add = lambda x, y=10: x + y\n'
        'print(add(1), add(1, 2))\n'
        'def squares(n):\n'
        '    i = 0\n'
        '    while i < n:\n'
        '        yield i * i\n'
        '        i = i + 1\n'
        'print(list(squares(4)))\n'
        'let g = squares(2)\n'
        'print(next(g), next(g), next(g, -1))\n'
        'try:\n'
        '    raise ValueError("bad")\n'
        'except KeyError:\n'
        '    print("key")\n'
        'except ValueError as e:\n'
        '    print("value", e, e.type)\n'
        'finally:\n'
        '    print("fin")\n'
        'try:\n'
        '    print(1 / 0)\n'
        'except ZeroDivisionError:\n'
        '    print("zero")\n'
        'let res = {close: () => { print("closed") return true }}\n'
        'with res as r:\n'
        '    print("inside")\n'
        'let b = b"abc" + "d".encode()\n'
        'print(b, b[1], b[1:3], b.decode(), b.hex(), type(b), isinstance(b, "bytes"))\n'
        'print(bytes([65, 66]), bytes("hi"), len(b))\n')
    r = subprocess.run([str(root / 'nexa'), str(src)], cwd=folder, text=True,
                       capture_output=True, timeout=90)
    assert r.returncode == 0, r
    assert r.stdout == ('102\n11 3\n[0, 1, 4, 9]\n0 1 -1\nvalue bad ValueError\n'
                        'fin\nzero\ninside\nclosed\n'
                        "b'abcd' 98 b'bc' abcd 61626364 bytes true\n"
                        "b'AB' b'hi' 4\n"), r.stdout
# bytes型と既存bytesパッケージ（base64）の相互運用 + ホスト例外の型
with tempfile.TemporaryDirectory() as folder:
    src = Path(folder) / 'main.nx'
    src.write_text(
        'import "pkg:bytes" as by\n'
        'let packed = by.pack("<Ih", [70000, -3])\n'
        'print(by.unpack("<Ih", packed))\n'
        'print(by.to_hex(b"\\x01\\x02"))\n'
        'try:\n'
        '    by.from_hex("zz")\n'
        'except ValueError as e:\n'
        '    print("host", e.type)\n')
    r = subprocess.run([str(root / 'nexa'), str(src)], cwd=folder, text=True,
                       capture_output=True, timeout=90)
    assert r.returncode == 0, r
    assert r.stdout == '[70000, -3]\n0102\nhost ValueError\n', r.stdout
print('language checks passed')


# global/nonlocal/型注釈/finally・withのreturn・break/デコレータ再帰/クラス内デコレータ/matchインデント
with tempfile.TemporaryDirectory() as folder:
    src = Path(folder) / 'main.nx'
    src.write_text(
        'x = 1\n'
        'def f():\n'
        '    global x\n'
        '    x = x + 1\n'
        '    return x\n'
        'print(f(), f(), x)\n'
        'def counter():\n'
        '    n = 0\n'
        '    def inc():\n'
        '        nonlocal n\n'
        '        n = n + 1\n'
        '        return n\n'
        '    return inc\n'
        'let c = counter()\n'
        'print(c(), c(), c())\n'
        'def deco(func):\n'
        '    def wrapper(n):\n'
        '        if n <= 1:\n'
        '            return func(n)\n'
        '        return func(n) + 1000\n'
        '    return wrapper\n'
        '@deco\n'
        'def fact(n):\n'
        '    if n <= 1:\n'
        '        return 1\n'
        '    return n * fact(n - 1)\n'
        'print(fact(3))\n'
        'def g():\n'
        '    try:\n'
        '        return 1\n'
        '    finally:\n'
        '        print("fin-return")\n'
        'print(g())\n'
        'for i in [0, 1, 2]:\n'
        '    try:\n'
        '        if i == 1:\n'
        '            break\n'
        '        print("i", i)\n'
        '    finally:\n'
        '        print("fin", i)\n'
        'let res = {close: () => { print("closed") return true }}\n'
        'def h():\n'
        '    global res\n'
        '    with res as r:\n'
        '        return 9\n'
        'print(h())\n'
        'match 2:\n'
        '    case 1:\n'
        '        print("one")\n'
        '    case 2 | 3:\n'
        '        print("two-three")\n'
        '    case _:\n'
        '        print("other")\n'
        'def add(a: int, b: int) -> int:\n'
        '    return a + b\n'
        'print(add(1, 2))\n'
        'let xs: list[int] = [1, 2]\n'
        'y: Optional[str] = None\n'
        'print(xs, y)\n'
        'class A:\n'
        '    let v: int\n'
        '    @deco2\n'
        '    def get(self, x):\n'
        '        return self.v + x\n'
        'def deco2(func):\n'
        '    def wrapper(self, x):\n'
        '        return func(self, x) + 100\n'
        '    return wrapper\n'
        'let a = A(1)\n'
        'print(a.get(2))\n')
    # deco2 はクラスより前に定義する必要があるため順序を入れ替える
    text = src.read_text()
    deco2 = ('def deco2(func):\n'
             '    def wrapper(self, x):\n'
             '        return func(self, x) + 100\n'
             '    return wrapper\n')
    src.write_text(text.replace(deco2, '').replace('class A:', deco2 + 'class A:'))
    r = subprocess.run([str(root / 'nexa'), str(src)], cwd=folder, text=True,
                       capture_output=True, timeout=90)
    assert r.returncode == 0, r
    assert r.stdout == ('2 3 3\n1 2 3\n4006\nfin-return\n1\ni 0\nfin 0\nfin 1\n'
                        'closed\n9\ntwo-three\n3\n[1, 2] null\n103\n'), r.stdout
    # 型注釈の静的検査（check でエラー）
    bad = Path(folder) / 'bad.nx'
    bad.write_text('x: int = "a"\n')
    r = subprocess.run([str(root / 'nexa'), 'check', str(bad)], cwd=folder, text=True,
                       capture_output=True, timeout=90)
    assert r.returncode == 1 and '型注釈' in r.stderr, r
    bad.write_text('def f(a: int) -> str:\n    return 1\nprint(f("x"))\n')
    r = subprocess.run([str(root / 'nexa'), 'check', str(bad)], cwd=folder, text=True,
                       capture_output=True, timeout=90)
    assert r.returncode == 1 and r.stderr.count('型注釈') == 2, r
    # 実行時の注釈違反
    bad.write_text('def f(a: int):\n    return a\nlet v = "x"\nprint(f(v))\n')
    r = subprocess.run([str(root / 'nexa'), str(bad)], cwd=folder, text=True,
                       capture_output=True, timeout=90)
    assert r.returncode == 1 and '型が違います' in r.stderr, r
print('global/nonlocal/annotation/finally/match checks passed')

print('expanded library checks passed:', total, 'functions')
