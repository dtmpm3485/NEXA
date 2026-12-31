"""Optional library host. One process per NEXA program, loaded on first use."""
import sys,os
# 遅延import: 使うパッケージの分だけ読み込む（ホストのメモリ削減）
class _Lazy:
    def __init__(self,alias,module):
        object.__setattr__(self,'_alias',alias)
        object.__setattr__(self,'_module',module)
    def _load(self):
        import importlib
        mod=importlib.import_module(object.__getattribute__(self,'_module'))
        globals()[object.__getattribute__(self,'_alias')]=mod
        return mod
    def __getattr__(self,name):
        return getattr(self._load(),name)
    def __call__(self,*args,**kwargs):
        return self._load()(*args,**kwargs)
struct=_Lazy('struct','struct')
socket=_Lazy('socket','socket')
io=_Lazy('io','io')
json=_Lazy('json','json')
time=_Lazy('time','time')
random=_Lazy('random','random')
math=_Lazy('math','math')
re=_Lazy('re','re')
parse=_Lazy('parse','urllib.parse')
class _LazyPath:
    def _load(self):
        from pathlib import Path as _P
        globals()['Path']=_P
        return _P
    def __call__(self,*args,**kwargs):
        return self._load()(*args,**kwargs)
    def __getattr__(self,name):
        return getattr(self._load(),name)
Path=_LazyPath()
sys.path.insert(0,str(Path(__file__).resolve().parent/'vendor'))
MAX=32*1024*1024
def encode(v,depth=0):
    if depth>100:raise ValueError('データが深すぎます')
    if v is None:return b'n0:'
    if isinstance(v,bytes):
        return b'y'+str(len(v)).encode()+b':'+v
    if isinstance(v,str):
        b=v.encode();return b's'+str(len(b)).encode()+b':'+b
    if type(v)==bool:return b'b1:' if v else b'b0:'
    if type(v)==int:
        if not -(2**63)<=v<2**63:raise ValueError('i64 範囲外')
        return f'i{v}:'.encode()
    if type(v)==float:
        if not math.isfinite(v):raise ValueError('非有限数')
        return f'f{v}:'.encode()
    if type(v) in (list,tuple):return f'l{len(v)}:'.encode()+b''.join(encode(x,depth+1) for x in v)
    if type(v)==dict:return f'd{len(v)}:'.encode()+b''.join(encode(k,depth+1)+encode(x,depth+1) for k,x in v.items())
    raise ValueError('未対応の型')
def decode(f):
    typ=f.read(1);n=bytearray()
    while True:
        ch=f.read(1)
        if ch==b':':break
        if not ch or len(n)>80:raise ValueError('IPC')
        n.extend(ch)
    if typ==b'n':return None
    if typ==b'f':return float(n)
    n=int(n)
    if typ==b'b':return bool(n)
    if typ==b'i':return n
    if typ==b's':return f.read(n).decode()
    if typ==b'y':return f.read(n)
    if typ==b'l':return [decode(f) for _ in range(n)]
    if typ==b'd':return {decode(f):decode(f) for _ in range(n)}
    if typ==b'c':return _make_callback(n)
    raise ValueError('IPC')
_channel={}
def _make_callback(cid):
    def callback(*args,**kwargs):
        if kwargs:raise ValueError('コールバックのキーワード引数は未対応です')
        sock,stream=_channel['sock'],_channel['stream']
        payload=b'C'+encode(cid)+encode([convert_callback_arg(a) for a in args])
        sock.sendall(struct.pack('=I',len(payload))+payload)
        while True:
            header=stream.read(4)
            if not header:raise ValueError('コールバック接続終了')
            size=struct.unpack('=I',header)[0]
            frame=stream.read(size)
            if frame[:1]==b'E':
                text=decode(io.BytesIO(frame[1:]))
                if isinstance(text,str) and '\x1f' in text:
                    name,msg=text.split('\x1f',1)
                    cls=globals().get(name) or getattr(__builtins__,'get',lambda k:None)(name) if isinstance(__builtins__,dict) else getattr(__builtins__,name,None)
                    if isinstance(cls,type) and issubclass(cls,BaseException):
                        raise cls(msg)
                    raise RuntimeError(text)
                raise ValueError(text)
            if frame[:1]==b'R':return decode(io.BytesIO(frame[1:]))
            # コールバック実行中の入れ子ホスト呼び出しに応答する
            f=io.BytesIO(frame);op=decode(f);nested=decode(f)
            result=_execute(op,nested)
            sock.sendall(struct.pack('=I',len(result))+result)
    return callback
def convert_callback_arg(v):
    try:
        import extensions
        return extensions.convert_out(v)
    except Exception:
        return v if v is None or isinstance(v,(str,int,float,bool,list,dict)) else str(v)
def request(method,target,body='',headers=None):
    import urllib.request as url, urllib.error as errors
    class NoRedirect(url.HTTPRedirectHandler):
        def redirect_request(self,*args):return None
    if parse.urlsplit(target).scheme not in ('http','https'):raise ValueError('HTTP URL が必要です')
    payload=None if method in ('GET','HEAD') else (body if isinstance(body,bytes) else body.encode())
    req=url.Request(target,payload,headers or {},method=method)
    try:r=url.build_opener(NoRedirect()).open(req,timeout=15)
    except errors.HTTPError as e:r=e
    with r:
        b=r.read(8*1024*1024+1)
        if len(b)>8*1024*1024:raise ValueError('HTTP受信上限 8 MiB')
        return {'status':r.status,'body':b.decode('utf8','replace'),'headers':dict(r.headers)}
def token():
    t=os.environ.get('DISCORD_BOT_TOKEN','').strip()
    if not t:raise ValueError('DISCORD_BOT_TOKEN が必要です')
    return t
def snowflake(x):
    s=str(x)
    if not re.fullmatch('[0-9]{1,20}',s):raise ValueError('Discord ID が不正です')
    return s
_rate_locks={};_rate_guard=None;_rate_reset={};_rate_global=[0.0]
def _rate_lock(route):
    import threading
    global _rate_guard
    if _rate_guard is None:_rate_guard=threading.Lock()
    with _rate_guard:
        return _rate_locks.setdefault(route,threading.Lock())
def _route_key(method,path):
    parts=path.split('?')[0].strip('/').split('/')
    keep=[]
    for i,part in enumerate(parts):
        if part.isdigit() and not (i and parts[i-1] in ('channels','guilds','webhooks')):
            keep.append('*')
        else:keep.append(part)
    return method+' '+'/' .join(keep)
def discord(method,path,data=None):
    headers={'Authorization':'Bot '+token(),'User-Agent':'DiscordBot (https://chatgpt.com, 1.0.0-rc.1)','Content-Type':'application/json'}
    route=_route_key(method,path)
    with _rate_lock(route):
        for i in range(4):
            wait=max(_rate_global[0],_rate_reset.get(route,0))-time.monotonic()
            if wait>0:time.sleep(min(wait,60))
            res=request(method,'https://discord.com/api/v10'+path,json.dumps(data),headers)
            status=res['status']
            hdrs={str(k).lower():v for k,v in (res.get('headers') or {}).items()}
            if hdrs.get('x-ratelimit-remaining')=='0':
                try:_rate_reset[route]=time.monotonic()+float(hdrs.get('x-ratelimit-reset-after',0))
                except ValueError:pass
            if status==429 and i<3:
                body=json.loads(res['body']) if res['body'] else {}
                delay=float(body.get('retry_after',1))
                if body.get('global'):_rate_global[0]=time.monotonic()+delay
                if 0<=delay<=60:time.sleep(delay+0.05);continue
            if not 200<=status<300:raise ValueError(f'Discord API HTTP {status}')
            return json.loads(res['body']) if res['body'] else True
def message(text):
    if not isinstance(text,str) or not 1<=len(text)<=2000:raise ValueError('メッセージ長は1〜2000文字')
    return {'content':text,'allowed_mentions':{'parse':[]}}
def send(channel,text):
    return discord('POST','/channels/'+snowflake(channel)+'/messages',message(text))
def recent(channel,count):
    if type(count)!=int or not 1<=count<=100:raise ValueError('件数は1〜100')
    return discord('GET','/channels/'+snowflake(channel)+'/messages?limit='+str(count))
def register_slash(app,guild,name,description):
    if not re.fullmatch(r'[a-z0-9_-]{1,32}',name) or not 1<=len(description)<=100:
        raise ValueError('コマンド名または説明が不正です')
    return discord('POST','/applications/'+snowflake(app)+'/guilds/'+snowflake(guild)+'/commands',
                   {'type':1,'name':name,'description':description})
def _interaction_entry(key,initial=False):
    owners=[gateway]+[g for g in globals().get('gateways',{}).values() if g is not gateway]
    owner=next((g for g in owners if g and key in g.pending),gateway)
    if not owner:raise ValueError('Gateway が未接続です')
    with owner.guard:
        entry=owner.pending.get(key)
        if not entry:raise ValueError('応答済みまたは期限切れです')
        age=time.monotonic()-entry['time']
        if initial and (entry['used'] or age>=3):raise ValueError('応答済みまたは期限切れです')
        if age>=900:raise ValueError('応答済みまたは期限切れです')
        if initial:entry['used']=True
        return dict(entry)
def slash_reply(key,text):
    entry=_interaction_entry(key,initial=True)
    target='https://discord.com/api/v10/interactions/'+entry['id']+'/'+parse.quote(entry['token'],safe='')+'/callback'
    result=request('POST',target,json.dumps({'type':4,'data':message(text)}),{'Content-Type':'application/json'})
    if not 200<=result['status']<300:raise ValueError('コマンド応答に失敗しました')
    return True
def slash_defer(key,ephemeral):
    entry=_interaction_entry(key,initial=True)
    target='https://discord.com/api/v10/interactions/'+entry['id']+'/'+parse.quote(entry['token'],safe='')+'/callback'
    data={'flags':64} if ephemeral else {}
    result=request('POST',target,json.dumps({'type':5,'data':data}),{'Content-Type':'application/json'})
    if not 200<=result['status']<300:raise ValueError('コマンド応答に失敗しました')
    return True
def _followup_base(entry):
    if not entry.get('app'):raise ValueError('application_id がありません')
    return '/webhooks/'+snowflake(entry['app'])+'/'+parse.quote(entry['token'],safe='')
def slash_followup(key,text):
    return discord('POST',_followup_base(_interaction_entry(key)),message(text))
def slash_followup_options(key,data):
    return discord('POST',_followup_base(_interaction_entry(key)),_payload(data))
def slash_edit_reply(key,text):
    return discord('PATCH',_followup_base(_interaction_entry(key))+'/messages/@original',message(text))
def slash_delete_reply(key):
    return discord('DELETE',_followup_base(_interaction_entry(key))+'/messages/@original')
def _payload(data):
    if not isinstance(data,dict):raise ValueError('辞書が必要です')
    out=dict(data)
    if 'content' in out and out['content'] is not None:
        if not isinstance(out['content'],str) or len(out['content'])>2000:raise ValueError('メッセージ長は2000文字以下')
    out.setdefault('allowed_mentions',{'parse':[]})
    return out
def discord_api(method,path,data):
    if method not in ('GET','POST','PUT','PATCH','DELETE'):raise ValueError('method が不正です')
    if not isinstance(path,str) or not path.startswith('/') or path.startswith('//') or '://' in path or '..' in path.split('?')[0]:
        raise ValueError('path は / から始まる Discord API パスが必要です')
    if data is not None and not isinstance(data,(dict,list)):raise ValueError('data は辞書・配列・null です')
    return discord(method,path,data)
def _q(params):
    items=[(k,v) for k,v in params.items() if v not in ('',None)]
    return ('?'+parse.urlencode(items)) if items else ''
def send_options(channel,data):
    return discord('POST','/channels/'+snowflake(channel)+'/messages',_payload(data))
def send_embed(channel,embed):
    if not isinstance(embed,dict):raise ValueError('embed は辞書です')
    return send_options(channel,{'embeds':[embed]})
def reply_message(channel,message_id,text):
    data=message(text);data['message_reference']={'message_id':snowflake(message_id)}
    return discord('POST','/channels/'+snowflake(channel)+'/messages',data)
def send_file(channel,path,text):
    import mimetypes
    p=Path(path);raw=p.read_bytes()
    if len(raw)>25*1024*1024:raise ValueError('ファイル上限 25 MiB')
    boundary='nexa-'+uid().replace('-','')
    payload=message(text) if text else {'allowed_mentions':{'parse':[]}}
    head=(f'--{boundary}\r\nContent-Disposition: form-data; name="payload_json"\r\n'
          f'Content-Type: application/json\r\n\r\n{json.dumps(payload)}\r\n'
          f'--{boundary}\r\nContent-Disposition: form-data; name="files[0]"; filename="{p.name}"\r\n'
          f'Content-Type: {mimetypes.guess_type(p.name)[0] or "application/octet-stream"}\r\n\r\n').encode()
    body=head+raw+f'\r\n--{boundary}--\r\n'.encode()
    headers={'Authorization':'Bot '+token(),'User-Agent':'DiscordBot (https://chatgpt.com, 1.0.0-rc.1)',
             'Content-Type':'multipart/form-data; boundary='+boundary}
    res=request('POST','https://discord.com/api/v10/channels/'+snowflake(channel)+'/messages',body,headers)
    if not 200<=res['status']<300:raise ValueError(f"Discord API HTTP {res['status']}")
    return json.loads(res['body']) if res['body'] else True
def make_embed(title,description,color):
    if isinstance(color,str):color=int(color.lstrip('#'),16)
    if type(color)!=int or not 0<=color<=0xFFFFFF:raise ValueError('color が不正です')
    out={'color':color}
    if title:out['title']=str(title)[:256]
    if description:out['description']=str(description)[:4096]
    return out
def make_button(label,custom_id,style):
    if type(style)!=int or not 1<=style<=4:raise ValueError('style は1〜4')
    return {'type':2,'label':str(label)[:80],'custom_id':str(custom_id)[:100],'style':style}
def make_link_button(label,url):
    if not str(url).startswith(('http://','https://')):raise ValueError('URL が不正です')
    return {'type':2,'label':str(label)[:80],'url':url,'style':5}
def make_select(custom_id,options):
    if not isinstance(options,list) or not 1<=len(options)<=25:raise ValueError('options は1〜25件')
    return {'type':3,'custom_id':str(custom_id)[:100],'options':options}
def make_action_row(components):
    if not isinstance(components,list) or not 1<=len(components)<=5:raise ValueError('components は1〜5件')
    return {'type':1,'components':components}
def make_text_input(custom_id,label,style):
    if style not in (1,2):raise ValueError('style は1か2')
    return {'type':4,'custom_id':str(custom_id)[:100],'label':str(label)[:45],'style':style}
def make_modal(custom_id,title,components):
    return {'custom_id':str(custom_id)[:100],'title':str(title)[:45],'components':components}
def make_option(name,description,typ,required):
    return {'name':name,'description':description,'type':typ,'required':bool(required)}
def make_choice(name,value):
    return {'name':name,'value':value}
def intents_table():
    table={'guilds':1<<0,'guild_members':1<<1,'guild_moderation':1<<2,'guild_emojis_and_stickers':1<<3,
     'guild_integrations':1<<4,'guild_webhooks':1<<5,'guild_invites':1<<6,'guild_voice_states':1<<7,
     'guild_presences':1<<8,'guild_messages':1<<9,'guild_message_reactions':1<<10,'guild_message_typing':1<<11,
     'direct_messages':1<<12,'direct_message_reactions':1<<13,'direct_message_typing':1<<14,
     'message_content':1<<15,'guild_scheduled_events':1<<16,'auto_moderation_configuration':1<<20,
     'auto_moderation_execution':1<<21,'guild_message_polls':1<<24,'direct_message_polls':1<<25}
    table['all']=sum(table.values())
    table['default']=table['all']-table['guild_members']-table['guild_presences']-table['message_content']
    return table
def permissions_table():
    names=['create_instant_invite','kick_members','ban_members','administrator','manage_channels','manage_guild',
     'add_reactions','view_audit_log','priority_speaker','stream','view_channel','send_messages','send_tts_messages',
     'manage_messages','embed_links','attach_files','read_message_history','mention_everyone','use_external_emojis',
     'view_guild_insights','connect','speak','mute_members','deafen_members','move_members','use_vad','change_nickname',
     'manage_nicknames','manage_roles','manage_webhooks','manage_guild_expressions','use_application_commands',
     'request_to_speak','manage_events','manage_threads','create_public_threads','create_private_threads',
     'use_external_stickers','send_messages_in_threads','use_embedded_activities','moderate_members']
    return {name:1<<i for i,name in enumerate(names)}
def register_options(app,guild,name,description,options):
    if not re.fullmatch(r'[a-z0-9_-]{1,32}',name) or not 1<=len(description)<=100:
        raise ValueError('コマンド名または説明が不正です')
    if not isinstance(options,list):raise ValueError('options は配列です')
    base='/applications/'+snowflake(app)+('/guilds/'+snowflake(guild) if guild else '')+'/commands'
    return discord('POST',base,{'type':1,'name':name,'description':description,'options':options})
def command_path(app,guild):
    return '/applications/'+snowflake(app)+('/guilds/'+snowflake(guild) if guild else '')+'/commands'
def execute_webhook(webhook_id,webhook_token,data,wait):
    if not re.fullmatch(r'[\w-]+',str(webhook_token)):raise ValueError('webhook token が不正です')
    path='/webhooks/'+snowflake(webhook_id)+'/'+webhook_token+('?wait=true' if wait else '')
    return discord('POST',path,_payload(data))
def _emoji_path(emoji):
    return parse.quote(str(emoji),safe='')
# The receiving thread services heartbeat deadlines even during NEXA processing.
def _interaction_callback(key,typ,data):
    entry=_interaction_entry(key,initial=True)
    target='https://discord.com/api/v10/interactions/'+entry['id']+'/'+parse.quote(entry['token'],safe='')+'/callback'
    result=request('POST',target,json.dumps({'type':typ,'data':data}),{'Content-Type':'application/json'})
    if not 200<=result['status']<300:raise ValueError('コマンド応答に失敗しました')
    return True
def slash_reply_options(key,data):
    return _interaction_callback(key,4,_payload(data))
def slash_reply_ephemeral(key,text):
    data=message(text);data['flags']=64
    return _interaction_callback(key,4,data)
def slash_update(key,text):
    return _interaction_callback(key,7,message(text))
def slash_update_options(key,data):
    return _interaction_callback(key,7,_payload(data))
def slash_defer_update(key):
    return _interaction_callback(key,6,{})
def slash_respond_modal(key,modal):
    if not isinstance(modal,dict):raise ValueError('modal は辞書です')
    return _interaction_callback(key,9,modal)
def slash_autocomplete(key,choices):
    if not isinstance(choices,list) or len(choices)>25:raise ValueError('choices は25件以下')
    return _interaction_callback(key,8,{'choices':choices})
def send_files(channel,paths,text):
    import mimetypes
    if not isinstance(paths,list) or not 1<=len(paths)<=10:raise ValueError('ファイルは1〜10件')
    boundary='nexa-'+uid().replace('-','')
    payload=message(text) if text else {'allowed_mentions':{'parse':[]}}
    parts=[(f'--{boundary}\r\nContent-Disposition: form-data; name="payload_json"\r\n'
            f'Content-Type: application/json\r\n\r\n{json.dumps(payload)}\r\n').encode()]
    total=0
    for i,path in enumerate(paths):
        p=Path(path);raw=p.read_bytes();total+=len(raw)
        if total>25*1024*1024:raise ValueError('ファイル合計上限 25 MiB')
        parts.append((f'--{boundary}\r\nContent-Disposition: form-data; name="files[{i}]"; filename="{p.name}"\r\n'
                      f'Content-Type: {mimetypes.guess_type(p.name)[0] or "application/octet-stream"}\r\n\r\n').encode()+raw+b'\r\n')
    body=b''.join(parts)+f'--{boundary}--\r\n'.encode()
    headers={'Authorization':'Bot '+token(),'User-Agent':'DiscordBot (https://chatgpt.com, 1.0.0-rc.1)',
             'Content-Type':'multipart/form-data; boundary='+boundary}
    res=request('POST','https://discord.com/api/v10/channels/'+snowflake(channel)+'/messages',body,headers)
    if not 200<=res['status']<300:raise ValueError(f"Discord API HTTP {res['status']}")
    return json.loads(res['body']) if res['body'] else True
def history(channel,limit,before):
    if type(limit)!=int or not 1<=limit<=10000:raise ValueError('件数は1〜10000')
    out=[];cursor=str(before or '')
    while len(out)<limit:
        n=min(100,limit-len(out))
        path=f'/channels/{snowflake(channel)}/messages?limit={n}'+(f'&before={snowflake(cursor)}' if cursor else '')
        batch=discord('GET',path)
        if not batch:break
        out.extend(batch);cursor=batch[-1]['id']
        if len(batch)<n:break
    return out
# --- host-side cache, populated from Gateway events ---
_cache={'guilds':{},'channels':{},'users':{},'members':{}}
def cache_update(kind,data):
    if not isinstance(data,dict):return
    if kind in ('READY',):
        if isinstance(data.get('user'),dict):_cache['users'][data['user']['id']]=data['user']
        for g in data.get('guilds',[]):
            if isinstance(g,dict) and 'id' in g:_cache['guilds'].setdefault(g['id'],g)
    elif kind in ('GUILD_CREATE','GUILD_UPDATE'):
        _cache['guilds'][data['id']]=data
        for c in data.get('channels',[]):
            if isinstance(c,dict) and 'id' in c:_cache['channels'][c['id']]=c
        for m in data.get('members',[]):
            if isinstance(m,dict) and isinstance(m.get('user'),dict):
                _cache['members'][data['id']+':'+m['user']['id']]=m
                _cache['users'][m['user']['id']]=m['user']
    elif kind=='GUILD_DELETE':
        _cache['guilds'].pop(data.get('id'),None)
    elif kind in ('CHANNEL_CREATE','CHANNEL_UPDATE'):
        _cache['channels'][data['id']]=data
    elif kind=='CHANNEL_DELETE':
        _cache['channels'].pop(data.get('id'),None)
    elif kind in ('GUILD_MEMBER_ADD','GUILD_MEMBER_UPDATE'):
        user=data.get('user') or {}
        if user.get('id'):
            _cache['members'][str(data.get('guild_id',''))+':'+user['id']]=data
            _cache['users'][user['id']]=user
    elif kind=='GUILD_MEMBER_REMOVE':
        user=data.get('user') or {}
        _cache['members'].pop(str(data.get('guild_id',''))+':'+str(user.get('id','')),None)
    elif kind=='USER_UPDATE':
        _cache['users'][data['id']]=data
    elif kind=='MESSAGE_CREATE':
        author=data.get('author') or {}
        if author.get('id'):_cache['users'][author['id']]=author
def cached(kind,key):
    return _cache[kind].get(str(key))
def cache_stats():
    return {k:len(v) for k,v in _cache.items()}
def cache_clear():
    for v in _cache.values():v.clear()
    return True
class Gateway:
    def __init__(self,intents,connect=None,shard_id=0,shard_count=1,resume=None):
        import threading,queue,zlib
        if connect is None:
            from websockets.sync.client import connect
        self.guard=threading.Lock();self.send_guard=threading.Lock();self.pending={}
        self.events=queue.Queue(256);self.all_events=queue.Queue(1024);self.buffered=[]
        self.stop=threading.Event();self.intents=intents
        self.shard_id=shard_id;self.shard_count=shard_count
        self.resume=resume or {};self.session_id=self.resume.get('session_id')
        self.resume_url=self.resume.get('resume_url');self.seq=self.resume.get('seq')
        self.user_id=None;self.fatal=False;self.error=''
        self._zlib=zlib.decompressobj();self._zbuf=bytearray()
        if self.session_id and self.resume_url:
            url=self.resume_url.rstrip('/')+'/?v=10&encoding=json&compress=zlib-stream'
        else:
            url='wss://gateway.discord.gg/?v=10&encoding=json&compress=zlib-stream'
        self.ws=connect(url,open_timeout=15,close_timeout=2)
        self.thread=threading.Thread(target=self.listen,daemon=True)
        self.thread.start()
    def resume_info(self):
        if self.session_id and self.resume_url:
            return {'session_id':self.session_id,'resume_url':self.resume_url,'seq':self.seq}
        return None
    def send_packet(self,packet):
        with self.send_guard:
            self.ws.send(json.dumps(packet))
        return True
    def _put_all(self,event):
        try:self.all_events.put_nowait(event)
        except Exception:
            try:self.all_events.get_nowait()
            except Exception:pass
            try:self.all_events.put_nowait(event)
            except Exception:pass
    def _recv_json(self,timeout):
        deadline=time.monotonic()+timeout
        while True:
            raw=self.ws.recv(timeout=max(.01,deadline-time.monotonic()))
            if isinstance(raw,bytes):
                self._zbuf.extend(raw)
                if not raw.endswith(b'\x00\x00\xff\xff'):
                    if time.monotonic()>=deadline:raise TimeoutError
                    continue
                text=self._zlib.decompress(bytes(self._zbuf)).decode()
                self._zbuf.clear()
                return json.loads(text)
            return json.loads(raw)
    def listen(self):
        try:
            hello=self._recv_json(15)
            if hello['op']!=10:raise ValueError('Gateway Hello がありません')
            interval=hello['d']['heartbeat_interval']/1000
            ack=True;due=time.monotonic()+random.random()*interval
            if self.session_id and self.resume_url:
                self.send_packet({'op':6,'d':{'token':token(),'session_id':self.session_id,'seq':self.seq}})
            else:
                identify={'token':token(),'intents':self.intents,
                    'properties':{'os':sys.platform,'browser':'nexa','device':'nexa'}}
                if self.shard_count>1:identify['shard']=[self.shard_id,self.shard_count]
                self.send_packet({'op':2,'d':identify})
            while not self.stop.is_set():
                if time.monotonic()>=due:
                    if not ack:raise ValueError('Gateway ACK timeout')
                    self.send_packet({'op':1,'d':self.seq})
                    due=time.monotonic()+interval;ack=False
                try:m=self._recv_json(max(.01,due-time.monotonic()))
                except TimeoutError:continue
                op=m['op']
                if m.get('s') is not None:self.seq=m['s']
                if op==11:ack=True
                elif op==1:self.send_packet({'op':1,'d':self.seq})
                elif op==7:raise ValueError('Gateway reconnect required')
                elif op==9:
                    if not m.get('d'):
                        self.session_id=None;self.resume_url=None;self.seq=None
                    raise ValueError('Gateway invalid session')
                elif op==0:
                    d=m.get('d') or {};kind=m.get('t','')
                    if kind=='READY' and isinstance(d,dict):
                        self.session_id=d.get('session_id');self.resume_url=d.get('resume_gateway_url')
                        self.user_id=(d.get('user') or {}).get('id')
                    cache_update(kind,d)
                    public=dict(d) if isinstance(d,dict) else d
                    if isinstance(public,dict) and 'token' in public:public['token']=''
                    self._put_all({'kind':'event','type':kind,'data':public,'shard':self.shard_id})
                    if kind=='INTERACTION_CREATE' and isinstance(d,dict) and d.get('type') in (2,3,4,5):
                        now=time.monotonic();key=uid()
                        with self.guard:
                            self.pending={k:v for k,v in self.pending.items() if now-v['time']<900}
                            self.pending[key]={'time':now,'id':snowflake(d['id']),'token':d.get('token',''),
                                               'app':d.get('application_id',''),'used':False}
                        data=d.get('data') or {}
                        kind_name={2:'command',3:'component',4:'autocomplete',5:'modal'}[d.get('type')]
                        focused=None
                        for opt in data.get('options',[]) or []:
                            if isinstance(opt,dict) and opt.get('focused'):focused=opt
                        self.events.put_nowait({'kind':kind_name,
                            'name':data.get('name',''),'custom_id':data.get('custom_id',''),
                            'options':data.get('options',[]),'values':data.get('values',[]),
                            'focused':focused,'components':data.get('components',[]),
                            'reply_id':key,'channel_id':d.get('channel_id',''),'guild_id':d.get('guild_id',''),
                            'content':'','id':d['id'],'shard':self.shard_id,
                            'author_id':d.get('member',{}).get('user',d.get('user',{})).get('id','')})
                    elif kind=='MESSAGE_CREATE' and isinstance(d,dict):
                        if not d.get('author',{}).get('bot',False):
                            self.events.put_nowait({'kind':'message','id':d['id'],'channel_id':d['channel_id'],
                                'content':d.get('content',''),'author_id':d['author']['id'],
                                'guild_id':d.get('guild_id',''),'data':public,'shard':self.shard_id})
        except Exception as exc:
            close=getattr(exc,'rcvd',None)
            code=getattr(close,'code',None)
            self.error=type(exc).__name__+(f' {code}' if code else '')
            self.fatal=code in (4004,4010,4011,4012,4013,4014)
        finally:
            self.stop.set()
            try:self.ws.close()
            except Exception:pass
    def _get(self,queue_obj,deadline=None):
        import queue
        while True:
            wait=.5
            if deadline is not None:
                wait=min(wait,deadline-time.monotonic())
                if wait<=0:raise ValueError('タイムアウト')
            try:return queue_obj.get(timeout=wait)
            except queue.Empty:
                if self.stop.is_set() and queue_obj.empty():
                    raise ValueError('Gateway 終了 '+getattr(self,'error',''))
    def next(self):
        return self._get(self.events)
    def next_timeout(self,timeout_ms):
        try:return self._get(self.events,time.monotonic()+timeout_ms/1000)
        except ValueError as e:
            if str(e)=='タイムアウト':return None
            raise
    def next_event(self):
        if self.buffered:return self.buffered.pop(0)
        return self._get(self.all_events)
    def next_event_timeout(self,timeout_ms):
        if self.buffered:return self.buffered.pop(0)
        try:return self._get(self.all_events,time.monotonic()+timeout_ms/1000)
        except ValueError as e:
            if str(e)=='タイムアウト':return None
            raise
    def wait_for(self,event_type,timeout_ms):
        deadline=None if not timeout_ms else time.monotonic()+timeout_ms/1000
        for i,event in enumerate(self.buffered):
            if event['type']==event_type:return self.buffered.pop(i)
        while True:
            event=self._get(self.all_events,deadline)
            if event['type']==event_type:return event
            self.buffered.append(event)
    def set_presence(self,status,activity_text,activity_type):
        if status not in ('online','idle','dnd','invisible'):raise ValueError('status が不正です')
        activities=[{'name':str(activity_text),'type':int(activity_type)}] if activity_text else []
        return self.send_packet({'op':3,'d':{'since':None,'activities':activities,'status':status,'afk':False}})
    def request_members(self,guild,query,limit):
        return self.send_packet({'op':8,'d':{'guild_id':snowflake(guild),'query':str(query),'limit':int(limit)}})
    def voice_state(self,guild,channel,self_mute,self_deaf):
        return self.send_packet({'op':4,'d':{'guild_id':snowflake(guild),
            'channel_id':snowflake(channel) if channel else None,
            'self_mute':bool(self_mute),'self_deaf':bool(self_deaf)}})
    def close(self):
        self.stop.set()
        try:self.ws.close()
        except Exception:pass
        self.thread.join(3)
gateway=None
gateways={}
def _set_gateway(gw):
    global gateway
    gateway=gw;gateways[gw.shard_id]=gw
    return gw
def connect_bot(intents):
    token()
    for gw in list(gateways.values()):gw.close()
    gateways.clear()
    _set_gateway(Gateway(intents));return True
def connect_shards(intents,count):
    token()
    if type(count)!=int or not 1<=count<=100:raise ValueError('シャード数は1〜100')
    for gw in list(gateways.values()):gw.close()
    gateways.clear()
    for i in range(count):
        _set_gateway(Gateway(intents,shard_id=i,shard_count=count))
    global gateway
    gateway=gateways[0]
    return count
def gateway_for_guild(guild):
    if not gateways:raise ValueError('先に discord.connect が必要です')
    count=max(gateways)+1
    shard=(int(guild)>>22)%count if guild else 0
    return gateways.get(shard,gateway)
def _reconnect(gw):
    resume=gw.resume_info()
    new=Gateway(gw.intents,shard_id=gw.shard_id,shard_count=gw.shard_count,resume=resume)
    # carry over pending interactions and buffered events
    new.pending=gw.pending;new.buffered=gw.buffered
    return _set_gateway(new)
def _receive(fn,gw=None):
    gw=gw or gateway
    if not gw:raise ValueError('先に discord.connect が必要です')
    for attempt in range(4):
        try:return fn(gw)
        except ValueError as e:
            if str(e)=='タイムアウト':raise
            if attempt==3 or getattr(gw,'fatal',False):raise
            time.sleep(6*(2**attempt))
            gw=_reconnect(gw)
def receive():return _receive(lambda g:g.next())
def receive_timeout(timeout_ms):return _receive(lambda g:g.next_timeout(timeout_ms))
def receive_event():return _receive(lambda g:g.next_event())
def receive_event_timeout(timeout_ms):return _receive(lambda g:g.next_event_timeout(timeout_ms))
def wait_event(event_type,timeout_ms):return _receive(lambda g:g.wait_for(event_type,timeout_ms))
def receive_any_timeout(timeout_ms):
    if not gateways:raise ValueError('先に discord.connect が必要です')
    deadline=time.monotonic()+timeout_ms/1000
    while time.monotonic()<deadline:
        for gw in list(gateways.values()):
            event=gw.next_timeout(50)
            if event is not None:return event
            if gw.stop.is_set() and not gw.fatal:_reconnect(gw)
    return None
def receive_any():
    if not gateways:raise ValueError('先に discord.connect が必要です')
    while True:
        for gw in list(gateways.values()):
            event=gw.next_timeout(100)
            if event is not None:return event
            if gw.stop.is_set() and not gw.fatal:
                _reconnect(gw)
def gateway_call(name,*args):
    if not gateway:raise ValueError('先に discord.connect が必要です')
    return getattr(gateway,name)(*args)
def disconnect():
    global gateway
    for gw in list(gateways.values()):gw.close()
    gateways.clear();gateway=None
    return True
dbs={};_manual_tx=set()
def sql(path,query,args,rows):
    import sqlite3
    if path not in dbs:
        conn=sqlite3.connect(path);conn.row_factory=sqlite3.Row;dbs[path]=conn
    conn=dbs[path]
    if path in _manual_tx:
        cur=conn.execute(query,args)
        return [dict(x) for x in cur] if rows else cur.rowcount
    with conn:
        cur=conn.execute(query,args)
        return [dict(x) for x in cur] if rows else cur.rowcount
def utf8(s):return s.encode('utf8')
def http_json(target,obj):return request('POST',target,json.dumps(obj),{'Content-Type':'application/json'})
def env(key,default):return os.environ.get(key,default)
def save(path,text):Path(path).write_text(text,encoding='utf8');return True
def iso():
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sleep(ms):time.sleep(ms/1000);return True
def hash256(x):
    import hashlib
    return hashlib.sha256(utf8(x)).hexdigest()
def uid():
    import uuid
    return str(uuid.uuid4())
def b64encode(s):
    import base64
    return base64.b64encode(utf8(s)).decode()
def b64decode(s):
    import base64
    return base64.b64decode(s,validate=True).decode()
def websocket_open(target):
    from websockets.sync.client import connect
    if not target.startswith(('ws://','wss://')):raise ValueError('WebSocket URL が必要です')
    key=uid();connections[key]=connect(target,open_timeout=15,close_timeout=2);return key
connections={}
def websocket_send(key,text):connections[key].send(text);return True
def websocket_close(key):connections.pop(key).close();return True
# Blocking UTF-8 clients for application protocols. One socket per handle.
sockets={}
def open_socket(host,port,kind):
    if not isinstance(host,str) or type(port)!=int or not 1<=port<=65535:raise ValueError('host/port')
    if kind==socket.SOCK_STREAM:
        sock=socket.create_connection((host,port),timeout=15)
    else:
        family,typ,proto,_,addr=socket.getaddrinfo(host,port,type=kind)[0]
        sock=socket.socket(family,typ,proto);sock.settimeout(15);sock.connect(addr)
    key=uid();sockets[key]=sock;return key
def tcp_send(key,text):
    b=text.encode();sockets[key].sendall(b);return len(b)
def tcp_recv(key,limit):
    if type(limit)!=int or not 1<=limit<=1048576:raise ValueError('受信上限')
    return sockets[key].recv(limit).decode()
def close_socket(key):sockets.pop(key).close();return True
# Keys are the declarations exported by the package catalog.
def python_call(target,args):
    import importlib
    if not isinstance(args,list) or not isinstance(target,str) or not re.fullmatch(r'[a-zA-Z]\w*(?:\.[a-zA-Z]\w*)+',target):
        raise ValueError('module.function と引数配列が必要です')
    allowed={x.strip() for x in os.environ.get('NEXA_PYTHON_CALLS','').split(',')}
    if target not in allowed:raise ValueError('NEXA_PYTHON_CALLS で関数を指定してください')
    module,fn=target.rsplit('.',1)
    return getattr(importlib.import_module(module),fn)(*args)
# --- voice: gateway v8 + UDP/RTP + XChaCha20-Poly1305 transport + DAVE (davey) ---
def _rotl32(v,n):return ((v<<n)|(v>>(32-n)))&0xFFFFFFFF
def _quarter(x,a,b,c,d):
    x[a]=(x[a]+x[b])&0xFFFFFFFF;x[d]=_rotl32(x[d]^x[a],16)
    x[c]=(x[c]+x[d])&0xFFFFFFFF;x[b]=_rotl32(x[b]^x[c],12)
    x[a]=(x[a]+x[b])&0xFFFFFFFF;x[d]=_rotl32(x[d]^x[a],8)
    x[c]=(x[c]+x[d])&0xFFFFFFFF;x[b]=_rotl32(x[b]^x[c],7)
def _chacha_block(key,nonce,counter):
    const=[0x61707865,0x3320646e,0x79622d32,0x6b206574]
    words=lambda b:[int.from_bytes(b[i:i+4],'little') for i in range(0,len(b),4)]
    state=const+words(key)+[counter]+words(nonce)
    x=list(state)
    for _ in range(10):
        _quarter(x,0,4,8,12);_quarter(x,1,5,9,13);_quarter(x,2,6,10,14);_quarter(x,3,7,11,15)
        _quarter(x,0,5,10,15);_quarter(x,1,6,11,12);_quarter(x,2,7,8,13);_quarter(x,3,4,9,14)
    return b''.join(((x[i]+state[i])&0xFFFFFFFF).to_bytes(4,'little') for i in range(16))
def _hchacha(key,nonce16):
    const=[0x61707865,0x3320646e,0x79622d32,0x6b206574]
    words=lambda b:[int.from_bytes(b[i:i+4],'little') for i in range(0,len(b),4)]
    x=const+words(key)+words(nonce16)
    for _ in range(10):
        _quarter(x,0,4,8,12);_quarter(x,1,5,9,13);_quarter(x,2,6,10,14);_quarter(x,3,7,11,15)
        _quarter(x,0,5,10,15);_quarter(x,1,6,11,12);_quarter(x,2,7,8,13);_quarter(x,3,4,9,14)
    return b''.join(x[i].to_bytes(4,'little') for i in (0,1,2,3,12,13,14,15))
def _poly1305(msg,key):
    r=int.from_bytes(key[:16],'little')&0x0ffffffc0ffffffc0ffffffc0fffffff
    s=int.from_bytes(key[16:],'little');p=(1<<130)-5;acc=0
    for i in range(0,len(msg),16):
        chunk=msg[i:i+16]
        acc=((acc+int.from_bytes(chunk,'little')+(1<<(8*len(chunk))))*r)%p
    return ((acc+s)&((1<<128)-1)).to_bytes(16,'little')
def _pad16(b):return b'\x00'*((-len(b))%16)
def xchacha_encrypt(key,nonce24,plaintext,aad=b''):
    sub=_hchacha(key,nonce24[:16]);nonce=b'\x00'*4+nonce24[16:]
    otk=_chacha_block(sub,nonce,0)[:32]
    stream=b''.join(_chacha_block(sub,nonce,i+1) for i in range((len(plaintext)+63)//64))
    ct=bytes(a^b for a,b in zip(plaintext,stream))
    mac_data=aad+_pad16(aad)+ct+_pad16(ct)+len(aad).to_bytes(8,'little')+len(ct).to_bytes(8,'little')
    return ct+_poly1305(mac_data,otk)
def xchacha_decrypt(key,nonce24,data,aad=b''):
    if len(data)<16:raise ValueError('短すぎるパケット')
    ct,tag=data[:-16],data[-16:]
    sub=_hchacha(key,nonce24[:16]);nonce=b'\x00'*4+nonce24[16:]
    otk=_chacha_block(sub,nonce,0)[:32]
    mac_data=aad+_pad16(aad)+ct+_pad16(ct)+len(aad).to_bytes(8,'little')+len(ct).to_bytes(8,'little')
    import hmac as _hmac
    if not _hmac.compare_digest(_poly1305(mac_data,otk),tag):raise ValueError('認証タグ不一致')
    stream=b''.join(_chacha_block(sub,nonce,i+1) for i in range((len(ct)+63)//64))
    return bytes(a^b for a,b in zip(ct,stream))
def ogg_opus_packets(raw):
    packets=[];pos=0;pending=bytearray()
    while pos+27<=len(raw):
        if raw[pos:pos+4]!=b'OggS':raise ValueError('Ogg形式ではありません')
        nseg=raw[pos+26];segs=raw[pos+27:pos+27+nseg]
        body_start=pos+27+nseg;body=raw[body_start:body_start+sum(segs)]
        off=0
        for size in segs:
            pending.extend(body[off:off+size]);off+=size
            if size<255:
                packets.append(bytes(pending));pending.clear()
        pos=body_start+sum(segs)
    return [p for p in packets if p and not p.startswith(b'OpusHead') and not p.startswith(b'OpusTags')]
def _ogg_page(serial,seq,granule,packets,flags=0):
    segs=[];body=b''
    for packet in packets:
        body+=packet;remaining=len(packet)
        while remaining>=255:
            segs.append(255);remaining-=255
        segs.append(remaining)
    header=b'OggS\x00'+bytes([flags])+granule.to_bytes(8,'little')+serial.to_bytes(4,'little')+seq.to_bytes(4,'little')+b'\x00\x00\x00\x00'+bytes([len(segs)])+bytes(segs)
    page=bytearray(header+body)
    crc=0
    for byte in page:
        crc^=byte<<24
        for _ in range(8):
            crc=((crc<<1)^0x04c11db7)&0xFFFFFFFF if crc&0x80000000 else (crc<<1)&0xFFFFFFFF
    page[22:26]=crc.to_bytes(4,'little')
    return bytes(page)
def write_ogg_opus(path,packets):
    serial=0x4e455841;out=[]
    head=b'OpusHead\x01\x02\x38\x01\x80\xbb\x00\x00\x00\x00\x00'
    tags=b'OpusTags\x04\x00\x00\x00NEXA\x00\x00\x00\x00'
    out.append(_ogg_page(serial,0,0,[head],2))
    out.append(_ogg_page(serial,1,0,[tags]))
    seq=2;granule=0
    for i in range(0,len(packets),50):
        chunk=packets[i:i+50];granule+=960*len(chunk)
        out.append(_ogg_page(serial,seq,granule,chunk,4 if i+50>=len(packets) else 0));seq+=1
    Path(path).write_bytes(b''.join(out));return len(packets)
def opus_frames(path):
    raw=Path(path).read_bytes()
    if raw[:4]==b'OggS':
        frames=ogg_opus_packets(raw)
        if frames:return frames
    import subprocess,shutil
    ffmpeg=shutil.which('ffmpeg')
    if not ffmpeg:raise ValueError('ffmpeg が必要です（Opus変換）')
    proc=subprocess.run([ffmpeg,'-v','error','-i',str(path),'-c:a','libopus','-b:a','96k',
                         '-ar','48000','-ac','2','-frame_duration','20','-f','ogg','-'],
                        capture_output=True,timeout=120)
    if proc.returncode:raise ValueError('ffmpeg 変換失敗: '+proc.stderr.decode()[:200])
    return ogg_opus_packets(proc.stdout)
def _load_davey():
    extra=Path.home()/'.local/share/nexa'/('py%d.%d'%sys.version_info[:2])
    if str(extra) not in sys.path:sys.path.insert(0,str(extra))
    try:
        import davey
        return davey
    except ImportError:
        return None
class VoiceConnection:
    def __init__(self,guild,channel):
        import threading,queue
        self.guild=str(guild);self.channel=str(channel)
        self.gw=gateway_for_guild(guild)
        self.user_id=str(self.gw.user_id or discord('GET','/users/@me')['id'])
        self.stop=threading.Event();self.playing=threading.Event()
        self.paused=threading.Event();self.lock=threading.Lock()
        self.ssrc_users={};self.recognized=set();self.received=queue.Queue(512)
        self.recorded=[];self.recording=False
        self.davey=_load_davey();self.dave=None;self.dave_version=0
        self.seq=random.randint(0,65535);self.timestamp=random.randint(0,2**31)
        self.nonce=random.randint(0,2**31);self.ws=None;self.udp=None
        self.ready=False;self.error=''
    def _wait_gateway_events(self,timeout=15):
        deadline=time.monotonic()+timeout;session=None;server=None
        while time.monotonic()<deadline and not (session and server):
            event=self.gw.next_event_timeout(int((deadline-time.monotonic())*1000))
            if event is None:break
            data=event['data'] if isinstance(event.get('data'),dict) else {}
            if event['type']=='VOICE_STATE_UPDATE' and str(data.get('user_id'))==self.user_id and data.get('session_id'):
                session=data['session_id']
            elif event['type']=='VOICE_SERVER_UPDATE' and str(data.get('guild_id'))==self.guild and data.get('endpoint'):
                server=data
            else:
                self.gw.buffered.append(event)
        if not session or not server:raise ValueError('音声サーバー情報を取得できませんでした')
        return session,server
    def connect(self):
        import threading
        self.gw.voice_state(self.guild,self.channel,False,False)
        self.session_id,server=self._wait_gateway_events()
        endpoint=server['endpoint'].replace('wss://','').rstrip('/')
        from websockets.sync.client import connect as ws_connect
        self.ws=ws_connect(f'wss://{endpoint}/?v=8',open_timeout=15,close_timeout=2)
        self.token=server['token']
        self.thread=threading.Thread(target=self._listen,daemon=True);self.thread.start()
        deadline=time.monotonic()+15
        while not self.ready and time.monotonic()<deadline:
            if self.stop.is_set():raise ValueError('音声接続失敗 '+self.error)
            time.sleep(.05)
        if not self.ready:raise ValueError('音声接続タイムアウト')
        return True
    def _send_json(self,op,data):
        with self.lock:
            self.ws.send(json.dumps({'op':op,'d':data}))
    def _send_binary(self,op,payload):
        with self.lock:
            self.ws.send(bytes([op])+payload)
    def _dave_key_package(self):
        if self.dave is not None:
            self._send_binary(26,self.dave.get_serialized_key_package())
    def _listen(self):
        import threading
        try:
            heartbeat=5.0;due=time.monotonic()+heartbeat;seq_ack=-1
            while not self.stop.is_set():
                if time.monotonic()>=due:
                    self._send_json(3,{'t':int(time.time()*1000),'seq_ack':seq_ack})
                    due=time.monotonic()+heartbeat
                try:raw=self.ws.recv(timeout=max(.05,due-time.monotonic()))
                except TimeoutError:continue
                if isinstance(raw,bytes):
                    if len(raw)<3:continue
                    seq_ack=int.from_bytes(raw[:2],'big');op=raw[2];payload=raw[3:]
                    self._handle_binary(op,payload);continue
                msg=json.loads(raw);op=msg.get('op');data=msg.get('d') or {}
                if isinstance(data,dict) and 'seq' in data:seq_ack=data['seq']
                if op==8:
                    heartbeat=data['heartbeat_interval']/1000;due=time.monotonic()+heartbeat
                    identify={'server_id':self.guild,'user_id':self.user_id,
                              'session_id':self.session_id,'token':self.token,
                              'max_dave_protocol_version':1 if self.davey else 0}
                    self._send_json(0,identify)
                elif op==2:
                    self.ssrc=data['ssrc'];self.udp_ip=data['ip'];self.udp_port=data['port']
                    self.modes=data.get('modes',[])
                    self._udp_handshake()
                elif op==4:
                    self.mode=data['mode'];self.secret=bytes(data['secret_key'])
                    self.dave_version=data.get('dave_protocol_version',0) or 0
                    if self.dave_version and self.davey:
                        self.dave=self.davey.DaveSession(self.dave_version,int(self.user_id),int(self.channel))
                        self._dave_key_package()
                    self.ready=True
                    threading.Thread(target=self._recv_udp,daemon=True).start()
                elif op==5:
                    if data.get('user_id') and data.get('ssrc'):
                        self.ssrc_users[int(data['ssrc'])]=str(data['user_id'])
                        self.recognized.add(str(data['user_id']))
                elif op==11:
                    for uid_ in data.get('user_ids',[]):self.recognized.add(str(uid_))
                elif op==13:
                    self.recognized.discard(str(data.get('user_id')))
                elif op==21:
                    tid=data.get('transition_id',0)
                    if self.dave and data.get('protocol_version',0)==0:
                        self.dave.prepare_transition(tid,0)
                    self._send_json(23,{'transition_id':tid})
                elif op==22:
                    if self.dave:
                        try:self.dave.execute_transition(data.get('transition_id',0))
                        except Exception:pass
                elif op==24:
                    if data.get('epoch')==1:
                        if self.dave is None and self.davey:
                            self.dave=self.davey.DaveSession(1,int(self.user_id),int(self.channel))
                        self._dave_key_package()
        except Exception as exc:
            self.error=type(exc).__name__+': '+str(exc)
        finally:
            self.stop.set()
    def _handle_binary(self,op,payload):
        if not self.dave:return
        try:
            if op==25:
                self.dave.set_external_sender(payload)
            elif op==27:
                if not payload:return
                optype=self.davey.ProposalsOperationType.append if payload[0]==0 else self.davey.ProposalsOperationType.revoke
                result=self.dave.process_proposals(optype,payload[1:],list(self.recognized))
                if result is not None:
                    commit=getattr(result,'commit',None) or b''
                    welcome=getattr(result,'welcome',None) or b''
                    if commit:self._send_binary(28,commit+welcome)
            elif op==29:
                tid=int.from_bytes(payload[:2],'big')
                if self.dave.process_commit(payload[2:]):
                    self.dave.prepare_transition(tid,self.dave_version or 1)
                self._send_json(23,{'transition_id':tid})
            elif op==30:
                tid=int.from_bytes(payload[:2],'big')
                self.dave.process_welcome(payload[2:],list(self.recognized))
                self.dave.prepare_transition(tid,self.dave_version or 1)
                self._send_json(23,{'transition_id':tid})
        except Exception:
            try:
                tid=int.from_bytes(payload[:2],'big') if op in (29,30) and len(payload)>=2 else 0
                self._send_json(31,{'transition_id':tid})
                if self.davey:
                    self.dave=self.davey.DaveSession(self.dave_version or 1,int(self.user_id),int(self.channel))
                    self._dave_key_package()
            except Exception:pass
    def _udp_handshake(self):
        self.udp=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        self.udp.settimeout(5);self.udp.connect((self.udp_ip,self.udp_port))
        packet=b'\x00\x01\x00\x46'+int(self.ssrc).to_bytes(4,'big')+b'\x00'*66
        self.udp.send(packet)
        response=self.udp.recv(74)
        address=response[8:72].split(b'\x00')[0].decode()
        port=int.from_bytes(response[72:74],'big')
        mode='aead_xchacha20_poly1305_rtpsize'
        if mode not in self.modes:raise ValueError('対応する音声暗号化モードがありません')
        self._send_json(1,{'protocol':'udp','data':{'address':address,'port':port,'mode':mode}})
        self.udp.settimeout(.5)
    def _encrypt_frame(self,frame):
        if self.dave_version:
            if not self.davey:
                raise ValueError('DAVE E2EE には davey が必要です。nexa extras discord を実行してください')
            deadline=time.monotonic()+10
            while not (self.dave and self.dave.can_encrypt) and time.monotonic()<deadline:
                time.sleep(.05)
            if not (self.dave and self.dave.can_encrypt):
                raise ValueError('DAVE セッションがまだ準備できていません')
            return self.dave.encrypt_opus(frame)
        return frame
    def _send_frame(self,frame):
        payload=self._encrypt_frame(frame)
        header=b'\x80\x78'+(self.seq&0xFFFF).to_bytes(2,'big')+(self.timestamp&0xFFFFFFFF).to_bytes(4,'big')+int(self.ssrc).to_bytes(4,'big')
        self.seq+=1;self.timestamp+=960;self.nonce=(self.nonce+1)&0xFFFFFFFF
        nonce=self.nonce.to_bytes(4,'big')+b'\x00'*20
        packet=header+xchacha_encrypt(self.secret,nonce,payload,header)+self.nonce.to_bytes(4,'big')
        self.udp.send(packet)
    def speaking(self,flag):
        self._send_json(5,{'speaking':1 if flag else 0,'delay':0,'ssrc':int(self.ssrc)})
        return True
    def play_file(self,path):
        if self.playing.is_set():raise ValueError('再生中です')
        frames=opus_frames(path)
        import threading
        self.paused.clear()
        def run():
            self.playing.set()
            try:
                self.speaking(True)
                next_at=time.monotonic()
                for frame in frames:
                    if self.stop.is_set() or not self.playing.is_set():break
                    while self.paused.is_set() and self.playing.is_set():
                        time.sleep(.05);next_at=time.monotonic()
                    self._send_frame(frame)
                    next_at+=.02
                    delay=next_at-time.monotonic()
                    if delay>0:time.sleep(delay)
                for _ in range(5):
                    try:self._send_frame(b'\xf8\xff\xfe')
                    except Exception:break
                    time.sleep(.02)
            except Exception as exc:
                self.error=type(exc).__name__+': '+str(exc)
            finally:
                self.playing.clear()
                try:self.speaking(False)
                except Exception:pass
        threading.Thread(target=run,daemon=True).start()
        return len(frames)
    def _decrypt_packet(self,packet):
        if len(packet)<12+16+4 or packet[1]!=0x78:return None
        header_len=12+4*(packet[0]&0x0F)
        if packet[0]&0x10:
            if len(packet)<header_len+4:return None
            ext_words=int.from_bytes(packet[header_len+2:header_len+4],'big')
            aad_len=header_len+4
            header_len=aad_len+4*ext_words
        else:
            aad_len=header_len
        header=packet[:header_len];aad=packet[:aad_len]
        counter=int.from_bytes(packet[-4:],'big')
        nonce=counter.to_bytes(4,'big')+b'\x00'*20
        frame=xchacha_decrypt(self.secret,nonce,packet[header_len:-4],aad)
        ssrc=int.from_bytes(packet[8:12],'big')
        user_id=self.ssrc_users.get(ssrc,'')
        if frame.endswith(b'\xfa\xfa') and self.dave and user_id:
            frame=self.dave.decrypt(int(user_id),self.davey.MediaType.audio,frame)
        return {'ssrc':ssrc,'user_id':user_id,
                'timestamp':int.from_bytes(packet[4:8],'big'),'opus':frame}
    def _recv_udp(self):
        while not self.stop.is_set():
            try:packet=self.udp.recv(4096)
            except (TimeoutError,socket.timeout):continue
            except Exception:break
            try:item=self._decrypt_packet(packet)
            except Exception:continue
            if item is None:continue
            if self.recording:self.recorded.append(item)
            try:self.received.put_nowait(item)
            except Exception:
                try:self.received.get_nowait();self.received.put_nowait(item)
                except Exception:pass
    def record(self,path,seconds):
        self.recorded=[];self.recording=True
        time.sleep(max(0,min(float(seconds),3600)))
        self.recording=False
        by_ssrc={}
        for item in self.recorded:by_ssrc.setdefault(item['ssrc'],[]).append(item['opus'])
        if not by_ssrc:
            write_ogg_opus(path,[]);return {'frames':0,'speakers':0}
        main=max(by_ssrc.values(),key=len)
        write_ogg_opus(path,main)
        return {'frames':len(main),'speakers':len(by_ssrc)}
    def status(self):
        return {'connected':bool(self.ready and not self.stop.is_set()),'guild_id':self.guild,
                'channel_id':self.channel,'playing':self.playing.is_set(),'paused':self.paused.is_set(),
                'dave_version':self.dave_version,'dave_ready':bool(self.dave and self.dave.ready),
                'dave_can_encrypt':bool(self.dave and self.dave.can_encrypt),
                'dave_installed':bool(self.davey),'users':dict(self.ssrc_users),'error':self.error}
    def close(self):
        self.playing.clear();self.stop.set()
        try:self.speaking(False)
        except Exception:pass
        try:self.gw.voice_state(self.guild,'',False,False)
        except Exception:pass
        for obj in (self.ws,self.udp):
            try:
                if obj:obj.close()
            except Exception:pass
        return True
voice=None
def voice_connect(guild,channel):
    global voice
    if voice:voice.close()
    voice=VoiceConnection(guild,channel)
    voice.connect()
    return voice.status()
def _voice():
    if not voice:raise ValueError('先に discord.voice_connect が必要です')
    return voice
def _voice_wait():
    v=_voice()
    while v.playing.is_set():time.sleep(.05)
    if v.error:raise ValueError(v.error)
    return True
def _voice_recv(timeout_ms):
    import queue,base64
    v=_voice()
    try:item=v.received.get(timeout=timeout_ms/1000)
    except queue.Empty:return None
    return {'ssrc':item['ssrc'],'user_id':item['user_id'],'timestamp':item['timestamp'],
            'opus_base64':base64.b64encode(item['opus']).decode()}
def voice_disconnect():
    global voice
    if voice:voice.close();voice=None
    return True
# --- expanded core library helpers ---
def _b64_text(raw): 
    import base64
    return base64.b64encode(raw).decode()
def _unb64_text(text):
    import base64
    return base64.b64decode(text,validate=True)
def http_download(target,path):
    import urllib.request as url,urllib.error as errors
    if parse.urlsplit(target).scheme not in ('http','https'):raise ValueError('HTTP URL が必要です')
    req=url.Request(target,headers={'User-Agent':'NEXA/1.0.0-rc.1'})
    with url.urlopen(req,timeout=30) as r,open(path,'wb') as f:
        total=0
        while True:
            chunk=r.read(1024*1024)
            if not chunk:break
            total+=len(chunk)
            if total>256*1024*1024:raise ValueError('受信上限 256 MiB')
            f.write(chunk)
    return total
def sql_many(path,query,rows):
    import sqlite3
    if path not in dbs:
        conn=sqlite3.connect(path);conn.row_factory=sqlite3.Row;dbs[path]=conn
    conn=dbs[path]
    if path in _manual_tx:
        return conn.executemany(query,rows).rowcount
    with conn:
        cur=conn.executemany(query,rows);return cur.rowcount
def sql_scalar(path,query,args):
    rows=sql(path,query,args,True)
    if not rows:return None
    return next(iter(rows[0].values()))
def sql_last_id(path):
    return sql_scalar(path,'SELECT last_insert_rowid() AS v',[])
def sql_tables(path):
    return [r['name'] for r in sql(path,"SELECT name FROM sqlite_master WHERE type='table' ORDER BY name",[],True)]
def sql_columns(path,table):
    if not re.fullmatch(r'[A-Za-z_]\w*',str(table)):raise ValueError('テーブル名が不正です')
    return sql(path,f'PRAGMA table_info({table})',[],True)
def fs_walk(root):
    base=Path(root);out=[]
    for p in sorted(base.rglob('*')):
        if p.is_file():out.append(str(p.relative_to(base)))
    return out
def fs_stat(path):
    p=Path(path);st=p.stat()
    return {'size':st.st_size,'modified':int(st.st_mtime),'is_file':p.is_file(),'is_dir':p.is_dir()}
def regex_find(pattern,text):
    m=re.search(pattern,text)
    return list(m.groups()) if m else None
def collections_group(rows,key):
    out={}
    for row in rows:out.setdefault(str(row[key]),[]).append(row)
    return out
def python_call_kwargs(target,args,kwargs):
    import importlib
    if not isinstance(args,list) or not isinstance(kwargs,dict) or not isinstance(target,str) or not re.fullmatch(r'[a-zA-Z]\w*(?:\.[a-zA-Z]\w*)+',target):
        raise ValueError('module.function と引数配列・辞書が必要です')
    allowed={x.strip() for x in os.environ.get('NEXA_PYTHON_CALLS','').split(',')}
    if target not in allowed:raise ValueError('NEXA_PYTHON_CALLS で関数を指定してください')
    module,fn=target.rsplit('.',1)
    return getattr(importlib.import_module(module),fn)(*args,**kwargs)
def _hash(name,text):
    import hashlib
    return hashlib.new(name,utf8(text)).hexdigest()
def _hmac(key,text):
    import hashlib,hmac
    return hmac.new(utf8(key),utf8(text),hashlib.sha256).hexdigest()
def _file_hash(path):
    import hashlib
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def _url_parse(target):
    p=parse.urlsplit(target)
    return {'scheme':p.scheme,'host':p.hostname or '','port':p.port or 0,'path':p.path,
            'query':dict(parse.parse_qsl(p.query)),'fragment':p.fragment}
def _time_format(sec,fmt):
    import datetime
    return datetime.datetime.fromtimestamp(sec,datetime.timezone.utc).strftime(fmt)
def _time_parse(text,fmt):
    import datetime
    return int(datetime.datetime.strptime(text,fmt).replace(tzinfo=datetime.timezone.utc).timestamp())
def _csv_dicts(text):
    import csv
    return list(csv.DictReader(io.StringIO(text)))
def _csv_dump_dicts(rows,fields):
    import csv
    out=io.StringIO();w=csv.DictWriter(out,fieldnames=fields,lineterminator='\n',extrasaction='ignore')
    w.writeheader();w.writerows(rows);return out.getvalue()
def csv_parse(s):
    import csv
    return list(csv.reader(io.StringIO(s)))
def csv_dump(rows):
    import csv
    out=io.StringIO();csv.writer(out,lineterminator='\n').writerows(rows);return out.getvalue()
# --- discord.py風 Botオブジェクト ---
_bots={};_ctxs={};_bot_seq=[0]
def _new_handle(store,obj,prefix):
    _bot_seq[0]+=1;key=f'{prefix}:{_bot_seq[0]}';store[key]=obj
    return {'handle':key,'pkg':'discord'}
def discord_bot(prefix):
    bot={'prefix':prefix or '!','commands':{},'slash':{},'events':{},'tasks':[]}
    return _new_handle(_bots,bot,'bot')
def _ctx_obj(event,args=None,options=None):
    ctx={'event':event,'args':args or [],'options':options or {}}
    return _new_handle(_ctxs,ctx,'ctx')
def _ctx_send(ctx,text):
    event=ctx['event']
    if event.get('kind') in ('command','component','modal'):
        return slash_reply(event['reply_id'],text)
    return send(event['channel_id'],text)
def _ctx_reply(ctx,text):
    event=ctx['event']
    if event.get('kind') in ('command','component','modal'):
        return slash_reply(event['reply_id'],text)
    return reply_message(event['channel_id'],event['id'],text)
def _bot_dispatch(bot,event):
    kind=event.get('kind')
    if kind=='message':
        content=event.get('content','')
        prefix=bot['prefix']
        if content.startswith(prefix):
            parts=content[len(prefix):].split()
            if parts and parts[0] in bot['commands']:
                bot['commands'][parts[0]](_ctx_obj(event,parts[1:]))
                return
        handler=bot['events'].get('message') or bot['events'].get('on_message')
        if handler:handler(_ctx_obj(event))
    elif kind=='command':
        name=event.get('name','')
        if name in bot['slash']:
            options={}
            for opt in event.get('options',[]) or []:
                if isinstance(opt,dict) and 'name' in opt:options[opt['name']]=opt.get('value')
            bot['slash'][name]['fn'](_ctx_obj(event,[],options))
    elif kind in ('component','modal','autocomplete'):
        handler=bot['events'].get(kind)
        if handler:handler(_ctx_obj(event))
def _bot_run(bot,arg=None):
    intents=(1<<0)|(1<<9)|(1<<15)
    if isinstance(arg,int):intents=arg
    elif isinstance(arg,str) and arg:os.environ['DISCORD_BOT_TOKEN']=arg
    connect_bot(intents)
    if bot['slash']:
        app=discord('GET','/users/@me')['id']
        for name,entry in bot['slash'].items():
            discord('POST',f'/applications/{app}/commands',
                    {'type':1,'name':name,'description':entry['description']})
    ready=bot['events'].get('ready') or bot['events'].get('on_ready')
    if ready:ready(_ctx_obj({'kind':'ready','channel_id':'','id':''}))
    last={i:time.monotonic() for i in range(len(bot['tasks']))}
    while True:
        try:
            event=receive_timeout(200)
        except ValueError as e:
            if str(e)!='タイムアウト':raise
            event=None
        if event is not None:
            try:_bot_dispatch(bot,event)
            except Exception as exc:print('handler error:',exc,flush=True)
        now=time.monotonic()
        for i,(seconds,fn) in enumerate(bot['tasks']):
            if now-last[i]>=seconds:
                last[i]=now
                try:fn(_ctx_obj({'kind':'task','channel_id':'','id':''}))
                except Exception as exc:print('task error:',exc,flush=True)
def discord_method(handle,name,args):
    key=handle.get('handle','') if isinstance(handle,dict) else ''
    if key in _bots:
        bot=_bots[key]
        if name=='command':
            if len(args)==1:
                return {'__method__':name,'__handle__':handle,'__bound_args__':list(args)}
            bot['commands'][args[0]]=args[1];return True
        if name in ('slash_command','slash'):
            if len(args)>=3:bot['slash'][args[0]]={'description':args[1],'fn':args[2]}
            elif len(args)==2 and callable(args[1]):
                bot['slash'][args[0]]={'description':args[0],'fn':args[1]}
            else:
                return {'__method__':name,'__handle__':handle,'__bound_args__':list(args)}
            return True
        if name in ('event','on'):
            if len(args)==1:
                return {'__method__':name,'__handle__':handle,'__bound_args__':list(args)}
            bot['events'][args[0]]=args[1];return True
        if name=='every':
            if len(args)==1:
                return {'__method__':name,'__handle__':handle,'__bound_args__':list(args)}
            bot['tasks'].append((float(args[0]),args[1]));return True
        if name=='run':
            return _bot_run(bot,args[0] if args else None)
        raise ValueError(f'Botに {name} はありません')
    if key in _ctxs:
        ctx=_ctxs[key]
        if name=='send':return _ctx_send(ctx,args[0])
        if name=='reply':return _ctx_reply(ctx,args[0])
        if name=='defer':return slash_defer(ctx['event']['reply_id'],bool(args[0]) if args else False)
        if name=='followup':return slash_followup(ctx['event']['reply_id'],args[0])
        raise ValueError(f'ctxに {name} はありません')
    raise ValueError('不明なハンドルです')
def discord_attr(handle,name):
    key=handle.get('handle','') if isinstance(handle,dict) else ''
    if key in _ctxs:
        ctx=_ctxs[key];event=ctx['event']
        values={'args':ctx['args'],'options':ctx['options'],'content':event.get('content',''),
                'channel_id':event.get('channel_id',''),'guild_id':event.get('guild_id',''),
                'author_id':event.get('author_id',''),'id':event.get('id',''),'name':event.get('name','')}
        if name in values:return values[name]
    if key in _bots:
        if name=='prefix':return _bots[key]['prefix']
        if name in ('command','slash_command','slash','event','on','every','run'):
            return {'__method__':name,'__handle__':handle}
    if key in _ctxs and name in ('send','reply','defer','followup'):
        return {'__method__':name,'__handle__':handle}
    raise ValueError(f'{name} はありません')

API={
'python':{'call':python_call,'call_kwargs':python_call_kwargs,
 'allowed':lambda:sorted(x.strip() for x in os.environ.get('NEXA_PYTHON_CALLS','').split(',') if x.strip())},
'tcp':{'connect':lambda h,p:open_socket(h,p,socket.SOCK_STREAM),'send':tcp_send,'recv':tcp_recv,'close':close_socket,
 'send_base64':lambda k,t:len(sockets[k].sendall(_unb64_text(t)) or _unb64_text(t)),
 'recv_base64':lambda k,n:_b64_text(sockets[k].recv(n)),
 'set_timeout':lambda k,ms:sockets[k].settimeout(ms/1000) or True},
'udp':{'connect':lambda h,p:open_socket(h,p,socket.SOCK_DGRAM),'send':lambda k,t:sockets[k].send(t.encode()),'recv':lambda k:sockets[k].recv(65535).decode(),'close':close_socket,
 'send_base64':lambda k,t:sockets[k].send(_unb64_text(t)),
 'recv_base64':lambda k:_b64_text(sockets[k].recv(65535)),
 'set_timeout':lambda k,ms:sockets[k].settimeout(ms/1000) or True},
'discord':{'Bot':discord_bot,'bot':discord_bot,'__method__':discord_method,'__attr__':discord_attr,'me':lambda:discord('GET','/users/@me'),'send':send,'recent':recent,
 'channel':lambda cid:discord('GET','/channels/'+snowflake(cid)),'connect':connect_bot,'next':receive,
 'close':disconnect,'payload':message,'register':register_slash,'reply':slash_reply,
 'api':discord_api,'next_event':receive_event,'wait_for':wait_event,
 'intents':intents_table,'permissions':permissions_table,
 'send_options':send_options,'send_embed':send_embed,'send_file':send_file,'reply_message':reply_message,
 'message':lambda c,m:discord('GET',f'/channels/{snowflake(c)}/messages/{snowflake(m)}'),
 'edit_message':lambda c,m,t:discord('PATCH',f'/channels/{snowflake(c)}/messages/{snowflake(m)}',message(t)),
 'edit_options':lambda c,m,d:discord('PATCH',f'/channels/{snowflake(c)}/messages/{snowflake(m)}',_payload(d)),
 'delete_message':lambda c,m:discord('DELETE',f'/channels/{snowflake(c)}/messages/{snowflake(m)}'),
 'bulk_delete':lambda c,ids:discord('POST',f'/channels/{snowflake(c)}/messages/bulk-delete',{'messages':[snowflake(i) for i in ids]}),
 'pin':lambda c,m:discord('PUT',f'/channels/{snowflake(c)}/pins/{snowflake(m)}'),
 'unpin':lambda c,m:discord('DELETE',f'/channels/{snowflake(c)}/pins/{snowflake(m)}'),
 'pins':lambda c:discord('GET',f'/channels/{snowflake(c)}/pins'),
 'react':lambda c,m,e:discord('PUT',f'/channels/{snowflake(c)}/messages/{snowflake(m)}/reactions/{_emoji_path(e)}/@me'),
 'remove_reaction':lambda c,m,e:discord('DELETE',f'/channels/{snowflake(c)}/messages/{snowflake(m)}/reactions/{_emoji_path(e)}/@me'),
 'reactions':lambda c,m,e:discord('GET',f'/channels/{snowflake(c)}/messages/{snowflake(m)}/reactions/{_emoji_path(e)}'),
 'clear_reactions':lambda c,m:discord('DELETE',f'/channels/{snowflake(c)}/messages/{snowflake(m)}/reactions'),
 'crosspost':lambda c,m:discord('POST',f'/channels/{snowflake(c)}/messages/{snowflake(m)}/crosspost'),
 'typing':lambda c:discord('POST',f'/channels/{snowflake(c)}/typing'),
 'modify_channel':lambda c,d:discord('PATCH','/channels/'+snowflake(c),d),
 'delete_channel':lambda c:discord('DELETE','/channels/'+snowflake(c)),
 'guild_channels':lambda g:discord('GET',f'/guilds/{snowflake(g)}/channels'),
 'create_channel':lambda g,d:discord('POST',f'/guilds/{snowflake(g)}/channels',d),
 'channel_invites':lambda c:discord('GET',f'/channels/{snowflake(c)}/invites'),
 'create_invite':lambda c,d:discord('POST',f'/channels/{snowflake(c)}/invites',d),
 'create_thread':lambda c,d:discord('POST',f'/channels/{snowflake(c)}/threads',d),
 'thread_from_message':lambda c,m,d:discord('POST',f'/channels/{snowflake(c)}/messages/{snowflake(m)}/threads',d),
 'join_thread':lambda c:discord('PUT',f'/channels/{snowflake(c)}/thread-members/@me'),
 'leave_thread':lambda c:discord('DELETE',f'/channels/{snowflake(c)}/thread-members/@me'),
 'thread_members':lambda c:discord('GET',f'/channels/{snowflake(c)}/thread-members'),
 'add_thread_member':lambda c,u:discord('PUT',f'/channels/{snowflake(c)}/thread-members/{snowflake(u)}'),
 'remove_thread_member':lambda c,u:discord('DELETE',f'/channels/{snowflake(c)}/thread-members/{snowflake(u)}'),
 'active_threads':lambda g:discord('GET',f'/guilds/{snowflake(g)}/threads/active'),
 'archived_threads':lambda c:discord('GET',f'/channels/{snowflake(c)}/threads/archived/public'),
 'guild':lambda g:discord('GET','/guilds/'+snowflake(g)),
 'modify_guild':lambda g,d:discord('PATCH','/guilds/'+snowflake(g),d),
 'guild_preview':lambda g:discord('GET',f'/guilds/{snowflake(g)}/preview'),
 'members':lambda g,n:discord('GET',f'/guilds/{snowflake(g)}/members?limit={max(1,min(1000,int(n)))}'),
 'member':lambda g,u:discord('GET',f'/guilds/{snowflake(g)}/members/{snowflake(u)}'),
 'modify_member':lambda g,u,d:discord('PATCH',f'/guilds/{snowflake(g)}/members/{snowflake(u)}',d),
 'kick':lambda g,u:discord('DELETE',f'/guilds/{snowflake(g)}/members/{snowflake(u)}'),
 'ban':lambda g,u,d:discord('PUT',f'/guilds/{snowflake(g)}/bans/{snowflake(u)}',d),
 'unban':lambda g,u:discord('DELETE',f'/guilds/{snowflake(g)}/bans/{snowflake(u)}'),
 'bans':lambda g:discord('GET',f'/guilds/{snowflake(g)}/bans'),
 'prune_count':lambda g,days:discord('GET',f'/guilds/{snowflake(g)}/prune?days={int(days)}'),
 'roles':lambda g:discord('GET',f'/guilds/{snowflake(g)}/roles'),
 'create_role':lambda g,d:discord('POST',f'/guilds/{snowflake(g)}/roles',d),
 'modify_role':lambda g,r,d:discord('PATCH',f'/guilds/{snowflake(g)}/roles/{snowflake(r)}',d),
 'delete_role':lambda g,r:discord('DELETE',f'/guilds/{snowflake(g)}/roles/{snowflake(r)}'),
 'add_role':lambda g,u,r:discord('PUT',f'/guilds/{snowflake(g)}/members/{snowflake(u)}/roles/{snowflake(r)}'),
 'remove_role':lambda g,u,r:discord('DELETE',f'/guilds/{snowflake(g)}/members/{snowflake(u)}/roles/{snowflake(r)}'),
 'emojis':lambda g:discord('GET',f'/guilds/{snowflake(g)}/emojis'),
 'emoji':lambda g,e:discord('GET',f'/guilds/{snowflake(g)}/emojis/{snowflake(e)}'),
 'create_emoji':lambda g,d:discord('POST',f'/guilds/{snowflake(g)}/emojis',d),
 'modify_emoji':lambda g,e,d:discord('PATCH',f'/guilds/{snowflake(g)}/emojis/{snowflake(e)}',d),
 'delete_emoji':lambda g,e:discord('DELETE',f'/guilds/{snowflake(g)}/emojis/{snowflake(e)}'),
 'stickers':lambda g:discord('GET',f'/guilds/{snowflake(g)}/stickers'),
 'audit_log':lambda g,n:discord('GET',f'/guilds/{snowflake(g)}/audit-logs?limit={max(1,min(100,int(n)))}'),
 'scheduled_events':lambda g:discord('GET',f'/guilds/{snowflake(g)}/scheduled-events'),
 'create_scheduled_event':lambda g,d:discord('POST',f'/guilds/{snowflake(g)}/scheduled-events',d),
 'modify_scheduled_event':lambda g,e,d:discord('PATCH',f'/guilds/{snowflake(g)}/scheduled-events/{snowflake(e)}',d),
 'delete_scheduled_event':lambda g,e:discord('DELETE',f'/guilds/{snowflake(g)}/scheduled-events/{snowflake(e)}'),
 'welcome_screen':lambda g:discord('GET',f'/guilds/{snowflake(g)}/welcome-screen'),
 'widget':lambda g:discord('GET',f'/guilds/{snowflake(g)}/widget.json'),
 'vanity':lambda g:discord('GET',f'/guilds/{snowflake(g)}/vanity-url'),
 'integrations':lambda g:discord('GET',f'/guilds/{snowflake(g)}/integrations'),
 'user':lambda u:discord('GET','/users/'+snowflake(u)),
 'modify_me':lambda d:discord('PATCH','/users/@me',d),
 'my_guilds':lambda:discord('GET','/users/@me/guilds'),
 'dm':lambda u:discord('POST','/users/@me/channels',{'recipient_id':snowflake(u)}),
 'connections':lambda:discord('GET','/users/@me/connections'),
 'create_webhook':lambda c,d:discord('POST',f'/channels/{snowflake(c)}/webhooks',d),
 'webhooks':lambda c:discord('GET',f'/channels/{snowflake(c)}/webhooks'),
 'guild_webhooks':lambda g:discord('GET',f'/guilds/{snowflake(g)}/webhooks'),
 'webhook':lambda w:discord('GET','/webhooks/'+snowflake(w)),
 'modify_webhook':lambda w,d:discord('PATCH','/webhooks/'+snowflake(w),d),
 'delete_webhook':lambda w:discord('DELETE','/webhooks/'+snowflake(w)),
 'execute_webhook':execute_webhook,
 'invite':lambda code:discord('GET','/invites/'+parse.quote(str(code),safe='')),
 'delete_invite':lambda code:discord('DELETE','/invites/'+parse.quote(str(code),safe='')),
 'commands':lambda app,guild:discord('GET',command_path(app,guild)),
 'create_command':lambda app,guild,d:discord('POST',command_path(app,guild),d),
 'modify_command':lambda app,guild,cmd,d:discord('PATCH',command_path(app,guild)+'/'+snowflake(cmd),d),
 'delete_command':lambda app,guild,cmd:discord('DELETE',command_path(app,guild)+'/'+snowflake(cmd)),
 'bulk_commands':lambda app,guild,items:discord('PUT',command_path(app,guild),items),
 'register_options':register_options,
 'defer':slash_defer,'followup':slash_followup,'followup_options':slash_followup_options,
 'edit_reply':slash_edit_reply,'delete_reply':slash_delete_reply,
 'embed':make_embed,'button':make_button,'link_button':make_link_button,'select':make_select,
 'action_row':make_action_row,'text_input':make_text_input,'modal':make_modal,
 'option':make_option,'choice':make_choice,
 'set_presence':lambda s,t,ty:gateway_call('set_presence',s,t,ty),
 'request_members':lambda g,q,n:gateway_call('request_members',g,q,n),
 'voice_state':lambda g,c,m,d:gateway_call('voice_state',g,c,m,d),
 'connect_shards':connect_shards,'next_any':receive_any,'next_any_timeout':receive_any_timeout,
 'next_timeout':receive_timeout,'next_event_timeout':receive_event_timeout,
 'reply_options':slash_reply_options,'reply_ephemeral':slash_reply_ephemeral,
 'update_message':slash_update,'update_options':slash_update_options,
 'defer_update':slash_defer_update,'respond_modal':slash_respond_modal,
 'autocomplete':slash_autocomplete,'send_files':send_files,'history':history,
 'cached_guild':lambda i:cached('guilds',i),'cached_channel':lambda i:cached('channels',i),
 'cached_user':lambda i:cached('users',i),'cached_member':lambda g,u:cached('members',str(g)+':'+str(u)),
 'cache_stats':cache_stats,'cache_clear':cache_clear,
 'voice_connect':voice_connect,'voice_disconnect':voice_disconnect,
 'voice_status':lambda:_voice().status(),
 'voice_play_file':lambda path:_voice().play_file(path),
 'voice_pause':lambda:_voice().paused.set() or True,
 'voice_resume':lambda:_voice().paused.clear() or True,
 'voice_stop':lambda:_voice().playing.clear() or True,
 'voice_is_playing':lambda:bool(voice and voice.playing.is_set()),
 'voice_wait':lambda:_voice_wait(),
 'voice_speaking':lambda flag:_voice().speaking(flag),
 'voice_record':lambda path,seconds:_voice().record(path,seconds),
 'voice_recv':lambda timeout_ms:_voice_recv(timeout_ms),
 'voice_users':lambda:dict(_voice().ssrc_users)},
'http':{'get':lambda u:request('GET',u),'post':lambda u,b:request('POST',u,b),'post_json':http_json,'request':lambda m,u,b,h:request(m,u,b,h),
 'head':lambda u:request('HEAD',u),'put':lambda u,b:request('PUT',u,b),'patch':lambda u,b:request('PATCH',u,b),
 'delete':lambda u:request('DELETE',u),
 'get_headers':lambda u,h:request('GET',u,'',h),
 'request_json':lambda m,u,d,h:request(m,u,json.dumps(d),{**h,'Content-Type':'application/json'}),
 'download':http_download},
'websocket':{'open':websocket_open,'send':websocket_send,'recv':lambda k:connections[k].recv(timeout=30),'close':websocket_close,
 'ping':lambda k:connections[k].ping() and True},
'json':{'parse':json.loads,'stringify':lambda x:json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')),
 'pretty':lambda x:json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2),
 'valid':lambda t:_json_valid(t),'parse_or':lambda t,f:_json_or(t,f)},
'sqlite':{'execute':lambda path,q,args:sql(path,q,args,False),'query':lambda path,q,args:sql(path,q,args,True),
 'execute_many':sql_many,'scalar':sql_scalar,'last_id':sql_last_id,'tables':sql_tables,'columns':sql_columns},
'strings':{'upper':str.upper,'lower':str.lower,'trim':str.strip,'replace':str.replace,'split':lambda s,sep:s.split(sep),
 'join':str.join,'length':len,'contains':lambda s,x:x in s,'starts':lambda s,x:s.startswith(x),'ends':lambda s,x:s.endswith(x),
 'count':lambda s,x:s.count(x),'index':lambda s,x:s.find(x),'title':str.title,'capitalize':str.capitalize,
 'swapcase':str.swapcase,'reverse':lambda s:s[::-1],'repeat':lambda s,n:s*n,'lines':str.splitlines,
 'words':lambda s:s.split(),'pad_left':lambda s,n,c:s.rjust(n,c),'pad_right':lambda s,n,c:s.ljust(n,c),
 'center':lambda s,n,c:s.center(n,c),'zfill':str.zfill,'is_digit':str.isdigit,'is_alpha':str.isalpha,
 'is_alnum':str.isalnum,'is_space':str.isspace,'remove_prefix':str.removeprefix,'remove_suffix':str.removesuffix,
 'strip_chars':lambda s,c:s.strip(c)},
'time':{'now':lambda:int(time.time()),'millis':lambda:time.time_ns()//1000000,'sleep':sleep,'iso':iso,
 'date':lambda:iso()[:10],'monotonic':lambda:time.monotonic(),'format':_time_format,'parse':_time_parse,
 'from_unix':lambda sec:_time_format(sec,'%Y-%m-%dT%H:%M:%S+00:00')},
'random':{'integer':random.randint,'choice':random.choice,'unit':random.random,
 'seed':lambda n:random.seed(n) or True,'float_range':random.uniform,
 'shuffle':lambda x:random.sample(x,len(x)),'sample':random.sample,
 'choices':lambda x,n:random.choices(x,k=n),'boolean':lambda p:random.random()<p,
 'bytes_base64':lambda n:_b64_text(random.randbytes(n)),'gauss':lambda mu,sigma:random.gauss(mu,sigma)},
'uuid':{'v4':uid,'v1':lambda:str(__import__('uuid').uuid1()),
 'v3':lambda ns,name:str(__import__('uuid').uuid3(__import__('uuid').UUID(ns),name)),
 'v5':lambda ns,name:str(__import__('uuid').uuid5(__import__('uuid').UUID(ns),name)),
 'valid':lambda s:_uuid_valid(s),'nil':lambda:'00000000-0000-0000-0000-000000000000'},
'base64':{'encode':b64encode,'decode':b64decode,
 'url_encode':lambda s:__import__('base64').urlsafe_b64encode(utf8(s)).decode(),
 'url_decode':lambda s:__import__('base64').urlsafe_b64decode(s).decode(),
 'hex_to_base64':lambda h:_b64_text(bytes.fromhex(h)),
 'base64_to_hex':lambda s:_unb64_text(s).hex()},
'hash':{'sha256':hash256,'md5':lambda s:_hash('md5',s),'sha1':lambda s:_hash('sha1',s),
 'sha224':lambda s:_hash('sha224',s),'sha384':lambda s:_hash('sha384',s),'sha512':lambda s:_hash('sha512',s),
 'sha3_256':lambda s:_hash('sha3_256',s),'blake2b':lambda s:_hash('blake2b',s),
 'hmac_sha256':_hmac,'file_sha256':_file_hash},
'url':{'encode':lambda x:parse.quote(x,safe=''),'decode':parse.unquote,'query':parse.urlencode,
 'parse':_url_parse,'join':parse.urljoin,'host':lambda u:parse.urlsplit(u).hostname or '',
 'path':lambda u:parse.urlsplit(u).path,'query_parse':lambda q:dict(parse.parse_qsl(q))},
'env':{'get':env,'has':lambda k:k in os.environ,'set':lambda k,v:os.environ.__setitem__(k,str(v)) or True,
 'unset':lambda k:os.environ.pop(k,None) is not None,'keys':lambda:sorted(os.environ)},
'fs':{'exists':lambda p:Path(p).exists(),'list':lambda p:sorted(os.listdir(p)),'read_text':lambda p:Path(p).read_text(encoding='utf8'),'write_text':save,
 'is_file':lambda p:Path(p).is_file(),'is_dir':lambda p:Path(p).is_dir(),
 'mkdir':lambda p:Path(p).mkdir(parents=True,exist_ok=True) or True,
 'remove':lambda p:_fs_remove(p),'rename':lambda a,b:Path(a).rename(b) or True,
 'copy':lambda a,b:__import__('shutil').copyfile(a,b) and True,
 'append_text':lambda p,t:_fs_append(p,t),'size':lambda p:Path(p).stat().st_size,
 'stat':fs_stat,'walk':fs_walk,'read_lines':lambda p:Path(p).read_text(encoding='utf8').splitlines(),
 'write_lines':lambda p,lines:save(p,'\n'.join(lines)+('\n' if lines else '')),
 'home':lambda:str(Path.home()),'cwd':lambda:str(Path.cwd())},
'math':{'sqrt':math.sqrt,'sin':math.sin,'cos':math.cos,'floor':math.floor,'ceil':math.ceil,'power':math.pow,
 'pi':lambda:math.pi,'e':lambda:math.e,'tau':lambda:math.tau,'abs':abs,'clamp':lambda x,lo,hi:max(lo,min(hi,x)),
 'round':lambda x,n:round(x,n),'trunc':math.trunc,'log':lambda x:math.log(x),'log10':math.log10,'log2':math.log2,
 'exp':math.exp,'tan':math.tan,'asin':math.asin,'acos':math.acos,'atan':math.atan,'atan2':math.atan2,
 'sinh':math.sinh,'cosh':math.cosh,'tanh':math.tanh,'degrees':math.degrees,'radians':math.radians,
 'gcd':lambda a,b:math.gcd(a,b),'lcm':lambda a,b:math.lcm(a,b),'is_nan':math.isnan,'is_inf':math.isinf,'sign':lambda x:(x>0)-(x<0),
 'sum':lambda x:sum(x),'mean':lambda x:sum(x)/len(x),'min':lambda x:min(x),'max':lambda x:max(x)},
'convert':{'integer':lambda x:int(x),'float':lambda x:float(x),'text':lambda x:str(x),'boolean':lambda x:bool(x),
 'hex':lambda n:format(n,'x'),'binary':lambda n:format(n,'b'),'octal':lambda n:format(n,'o'),
 'from_hex':lambda s:int(s,16),'from_binary':lambda s:int(s,2),'from_octal':lambda s:int(s,8)},
'collections':{'sort':sorted,'reverse':lambda x:list(reversed(x)),'keys':lambda d:list(d.keys()),'values':lambda d:list(d.values()),'has':lambda d,k:k in d,
 'unique':lambda x:list(dict.fromkeys(x)),'count':lambda x,v:x.count(v),
 'flatten':lambda x:[i for row in x for i in row],
 'chunk':lambda x,n:[x[i:i+n] for i in range(0,len(x),n)],
 'enumerate':lambda x:[[i,v] for i,v in enumerate(x)],
 'sort_by_key':lambda rows,k:sorted(rows,key=lambda r:r[k]),
 'group_by_key':collections_group,'get':lambda d,k,f:d.get(k,f),
 'merge':lambda a,b:{**a,**b},'pick':lambda d,ks:{k:d[k] for k in ks if k in d},
 'omit':lambda d,ks:{k:v for k,v in d.items() if k not in ks},
 'entries':lambda d:[[k,v] for k,v in d.items()],
 'from_entries':lambda rows:dict(rows),'contains':lambda x,v:v in x,
 'index_of':lambda x,v:x.index(v) if v in x else -1,
 'min':lambda x:min(x),'max':lambda x:max(x),'sum':lambda x:sum(x)},
'csv':{'parse':csv_parse,'stringify':csv_dump,'parse_dicts':_csv_dicts,'stringify_dicts':_csv_dump_dicts},
'regex':{'matches':lambda pattern,s:bool(re.search(pattern,s)),'replace':lambda pattern,repl,s:re.sub(pattern,repl,s),
 'find_all':lambda pattern,s:[list(m) if isinstance(m,tuple) else m for m in re.findall(pattern,s)],
 'find':regex_find,'split':lambda pattern,s:re.split(pattern,s),
 'full_match':lambda pattern,s:bool(re.fullmatch(pattern,s)),'escape':re.escape,
 'count':lambda pattern,s:len(re.findall(pattern,s))}
}
# --- core library strengthening ---
def _csv_read_file(path):
    import csv
    with open(path,encoding='utf8',newline='') as f:return list(csv.reader(f))
def _csv_write_file(path,rows):
    import csv
    with open(path,'w',encoding='utf8',newline='') as f:csv.writer(f).writerows(rows)
    return True
def _csv_parse_delim(text,delim):
    import csv
    return list(csv.reader(io.StringIO(text),delimiter=delim))
def _csv_dump_delim(rows,delim):
    import csv
    out=io.StringIO();csv.writer(out,delimiter=delim).writerows(rows);return out.getvalue()
def _json_get_path(obj,path):
    cur=obj
    for part in str(path).split('.'):
        if isinstance(cur,dict):cur=cur.get(part)
        elif isinstance(cur,list):
            try:cur=cur[int(part)]
            except (ValueError,IndexError):return None
        else:return None
        if cur is None:return None
    return cur
def _json_merge(a,b):
    if isinstance(a,dict) and isinstance(b,dict):
        out=dict(a)
        for k,v in b.items():out[k]=_json_merge(out[k],v) if k in out else v
        return out
    return b
def _regex_groups(pattern,text):
    m=re.search(pattern,text)
    return list(m.groups()) if m else None
def _regex_named(pattern,text):
    m=re.search(pattern,text)
    return m.groupdict() if m else None
def _regex_iter(pattern,text):
    return [{'match':m.group(0),'groups':list(m.groups()),'start':m.start(),'end':m.end()}
            for m in re.finditer(pattern,text)]
def _tz(name):
    import datetime
    if name in ('UTC','utc','Z',''):return datetime.timezone.utc
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        raise ValueError('タイムゾーンが見つかりません: '+str(name))
def _time_format_tz(sec,tzname,fmt):
    import datetime
    return datetime.datetime.fromtimestamp(sec,_tz(tzname)).strftime(fmt)
def _time_parse_tz(text,tzname,fmt):
    import datetime
    return int(datetime.datetime.strptime(text,fmt).replace(tzinfo=_tz(tzname)).timestamp())
def _time_parts(sec,tzname):
    import datetime
    d=datetime.datetime.fromtimestamp(sec,_tz(tzname))
    return {'year':d.year,'month':d.month,'day':d.day,'hour':d.hour,'minute':d.minute,
            'second':d.second,'weekday':d.weekday(),'iso':d.isoformat()}
def _sql_conn(path):
    import sqlite3
    if path not in dbs:
        conn=sqlite3.connect(path);conn.row_factory=sqlite3.Row;dbs[path]=conn
    return dbs[path]
def _sql_begin(path):
    _sql_conn(path).execute('BEGIN');_manual_tx.add(path);return True
def _sql_commit(path):
    _sql_conn(path).commit();_manual_tx.discard(path);return True
def _sql_rollback(path):
    _sql_conn(path).rollback();_manual_tx.discard(path);return True
def _sql_backup(path,dest):
    import sqlite3
    target=sqlite3.connect(dest)
    _sql_conn(path).backup(target);target.close();return True
def _sql_vacuum(path):
    _sql_conn(path).execute('VACUUM');return True
_http_sessions={}
def _http_session(name,method,target,body,headers):
    import http.cookiejar,urllib.request as url
    if name not in _http_sessions:
        jar=http.cookiejar.CookieJar()
        _http_sessions[name]=(jar,url.build_opener(url.HTTPCookieProcessor(jar)))
    jar,opener=_http_sessions[name]
    if parse.urlsplit(target).scheme not in ('http','https'):raise ValueError('HTTP URL が必要です')
    data=body.encode() if isinstance(body,str) and body else (body or None)
    req=url.Request(target,data=data,method=method,headers={'User-Agent':'NEXA/1.0.0-rc.1',**(headers or {})})
    try:
        with opener.open(req,timeout=30) as r:
            return {'status':r.status,'body':r.read().decode('utf8','replace'),
                    'headers':dict(r.headers.items())}
    except Exception as e:
        if hasattr(e,'code'):
            return {'status':e.code,'body':e.read().decode('utf8','replace'),
                    'headers':dict(e.headers.items()) if e.headers else {}}
        raise
def _basic_auth(user,password):
    import base64
    return 'Basic '+base64.b64encode(f'{user}:{password}'.encode()).decode()
_ws_server=None;_ws_clients={};_ws_events=None
def _ws_serve(port):
    import threading,queue
    global _ws_server,_ws_events
    if _ws_server:raise ValueError('WebSocketサーバーは起動中です')
    from websockets.sync.server import serve as ws_serve_impl
    _ws_events=queue.Queue(512)
    def handler(conn):
        cid=uid();_ws_clients[cid]=conn
        _ws_events.put({'kind':'connect','id':cid,'data':''})
        try:
            for message in conn:
                _ws_events.put({'kind':'message','id':cid,
                                'data':message if isinstance(message,str) else message.decode('utf8','replace')})
        except Exception:
            pass
        finally:
            _ws_clients.pop(cid,None)
            _ws_events.put({'kind':'disconnect','id':cid,'data':''})
    _ws_server=ws_serve_impl(handler,'0.0.0.0',int(port))
    threading.Thread(target=_ws_server.serve_forever,daemon=True).start()
    return True
def _ws_next(timeout_ms):
    import queue
    if _ws_events is None:raise ValueError('先に websocket.serve が必要です')
    try:return _ws_events.get(timeout=timeout_ms/1000)
    except queue.Empty:return None
def _ws_broadcast(text):
    sent=0
    for conn in list(_ws_clients.values()):
        try:conn.send(text);sent+=1
        except Exception:pass
    return sent
def _ws_stop():
    global _ws_server
    if _ws_server:_ws_server.shutdown();_ws_server=None
    _ws_clients.clear();return True
API['csv'].update({'read_file':_csv_read_file,'write_file':_csv_write_file,
 'parse_delim':_csv_parse_delim,'stringify_delim':_csv_dump_delim,
 'read_dicts_file':lambda p:_csv_dicts(Path(p).read_text(encoding='utf8')),
 'write_dicts_file':lambda p,rows,fields:save(p,_csv_dump_dicts(rows,fields))})
API['json'].update({'read_file':lambda p:json.loads(Path(p).read_text(encoding='utf8')),
 'write_file':lambda p,obj:save(p,json.dumps(obj,ensure_ascii=False,indent=2)),
 'get_path':_json_get_path,'merge':_json_merge})
API['regex'].update({'groups':_regex_groups,'named_groups':_regex_named,'find_iter':_regex_iter})
API['time'].update({'format_tz':_time_format_tz,'parse_tz':_time_parse_tz,
 'now_tz':lambda tz:_time_format_tz(int(time.time()),tz,'%Y-%m-%dT%H:%M:%S%z'),
 'parts':_time_parts,'add_days':lambda sec,days:int(sec)+int(days)*86400,
 'weekday':lambda sec,tz:_time_parts(sec,tz)['weekday']})
API['sqlite'].update({'begin':_sql_begin,'commit':_sql_commit,'rollback':_sql_rollback,
 'backup':_sql_backup,'vacuum':_sql_vacuum})
API['http'].update({
 'session_get':lambda name,u:_http_session(name,'GET',u,'',{}),
 'session_post':lambda name,u,b:_http_session(name,'POST',u,b,{}),
 'session_request':lambda name,m,u,b,h:_http_session(name,m,u,b,h),
 'session_cookies':lambda name:{c.name:c.value for c in _http_sessions[name][0]} if name in _http_sessions else {},
 'session_clear':lambda name:_http_sessions.pop(name,None) is not None,
 'basic_auth':_basic_auth})
API['websocket'].update({'serve':_ws_serve,'next_event':_ws_next,
 'send_to':lambda cid,text:_ws_clients[cid].send(text) or True,
 'broadcast':_ws_broadcast,
 'close_client':lambda cid:(_ws_clients.pop(cid).close() or True) if cid in _ws_clients else False,
 'stop_server':_ws_stop,'clients':lambda:list(_ws_clients)})
API['math'].update({'factorial':math.factorial,'comb':math.comb,'perm':math.perm,
 'hypot':lambda x,y:math.hypot(x,y),'fsum':math.fsum,'prod':math.prod,
 'isclose':lambda a,b:math.isclose(a,b)})
API['fs'].update({'read_bytes_base64':lambda p:_b64_text(Path(p).read_bytes()),
 'write_bytes_base64':lambda p,t:Path(p).write_bytes(_unb64_text(t)) or True,
 'temp_dir':lambda:__import__('tempfile').gettempdir()})
def _json_valid(text):
    try:json.loads(text);return True
    except Exception:return False
def _json_or(text,fallback):
    try:return json.loads(text)
    except Exception:return fallback
def _uuid_valid(text):
    import uuid
    try:uuid.UUID(str(text));return True
    except Exception:return False
def _fs_remove(path):
    p=Path(path)
    if p.is_dir():__import__('shutil').rmtree(p)
    else:p.unlink()
    return True
def _fs_append(path,text):
    with open(path,'a',encoding='utf8') as f:f.write(text)
    return True
class Pipe:
    def __init__(self):
        self.out=sys.stdout.buffer
        self.stdout=sys.stdout
        sys.stdout=sys.stderr
    def __enter__(self):return self
    def __exit__(self,*exc):pass
    def makefile(self,mode):return sys.stdin.buffer
    def sendall(self,b):
        self.out.write(b)
        self.out.flush()
# --- process / crypto / logging / args / tasks + tcp server + http extras ---
_procs={}
def _proc_run(cmd,args,timeout_ms):
    import subprocess
    try:
        r=subprocess.run([str(cmd)]+[str(a) for a in args],capture_output=True,
                         text=True,timeout=timeout_ms/1000)
        return {'code':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    except subprocess.TimeoutExpired as e:
        return {'code':-1,'stdout':e.stdout or '','stderr':'timeout'}
def _proc_spawn(cmd,args):
    import subprocess,uuid
    pid=str(uuid.uuid4())
    _procs[pid]=subprocess.Popen([str(cmd)]+[str(a) for a in args],
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    return pid
def _proc_poll(pid):
    p=_procs[pid];code=p.poll()
    return {'running':code is None,'code':code}
def _proc_wait(pid,timeout_ms):
    p=_procs[pid]
    try:out,err=p.communicate(timeout=timeout_ms/1000)
    except Exception:return {'running':True,'code':None,'stdout':'','stderr':''}
    _procs.pop(pid,None)
    return {'running':False,'code':p.returncode,'stdout':out,'stderr':err}
def _proc_kill(pid):
    p=_procs.pop(pid,None)
    if p and p.poll() is None:p.kill()
    return True
def _crypto_lib():
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        return AESGCM
    except ModuleNotFoundError:
        raise ModuleNotFoundError('cryptography',name='cryptography')
def _aes_encrypt(key_b64,plain):
    import base64,os
    key=base64.b64decode(key_b64);nonce=os.urandom(12)
    ct=_crypto_lib()(key).encrypt(nonce,plain.encode(),None)
    return base64.b64encode(nonce+ct).decode()
def _aes_decrypt(key_b64,data_b64):
    import base64
    key=base64.b64decode(key_b64);raw=base64.b64decode(data_b64)
    return _crypto_lib()(key).decrypt(raw[:12],raw[12:],None).decode()
def _xchacha_encrypt(key_b64,plain):
    import base64,os
    key=base64.b64decode(key_b64);nonce=os.urandom(24)
    ct=xchacha_encrypt(key,nonce,plain.encode(),b'')
    return base64.b64encode(nonce+ct).decode()
def _xchacha_decrypt(key_b64,data_b64):
    import base64
    key=base64.b64decode(key_b64);raw=base64.b64decode(data_b64)
    return xchacha_decrypt(key,raw[:24],raw[24:],b'').decode()
def _rsa_keypair(bits):
    try:
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.hazmat.primitives import serialization
    except ModuleNotFoundError:
        raise ModuleNotFoundError('cryptography',name='cryptography')
    key=rsa.generate_private_key(public_exponent=65537,key_size=int(bits))
    priv=key.private_bytes(serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,serialization.NoEncryption()).decode()
    pub=key.public_key().public_bytes(serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    return {'private':priv,'public':pub}
def _rsa_sign(priv_pem,message):
    import base64
    from cryptography.hazmat.primitives import serialization,hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    key=serialization.load_pem_private_key(priv_pem.encode(),password=None)
    sig=key.sign(message.encode(),padding.PKCS1v15(),hashes.SHA256())
    return base64.b64encode(sig).decode()
def _rsa_verify(pub_pem,message,sig_b64):
    import base64
    from cryptography.hazmat.primitives import serialization,hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.exceptions import InvalidSignature
    key=serialization.load_pem_public_key(pub_pem.encode())
    try:
        key.verify(base64.b64decode(sig_b64),message.encode(),padding.PKCS1v15(),hashes.SHA256())
        return True
    except InvalidSignature:
        return False
_log_state={'level':20,'file':None}
def _log_write(level,name,message):
    import datetime
    if level<_log_state['level']:return False
    line=f"{datetime.datetime.now().isoformat(timespec='seconds')} {name} {message}"
    print(line,file=sys.stderr)
    if _log_state['file']:
        with open(_log_state['file'],'a',encoding='utf8') as f:f.write(line+'\n')
    return True
def _args_parse(argv,spec):
    out={'_':[]};i=0
    while i<len(argv):
        a=str(argv[i])
        if a.startswith('--'):
            name=a[2:]
            if '=' in name:
                k,v=name.split('=',1);out[k]=v
            elif spec.get(name)=='flag':out[name]=True
            elif i+1<len(argv):out[name]=argv[i+1];i+=1
            else:out[name]=True
        elif a.startswith('-') and len(a)>1:out[a[1:]]=True
        else:out['_'].append(a)
        i+=1
    for k,v in spec.items():
        if k not in out and v!='flag':out[k]=v
    return out
_tasks={}
def _task_submit(pkg,fn,args):
    import threading,uuid
    if pkg not in API or fn not in API[pkg]:raise ValueError('タスク対象が不正です')
    tid=str(uuid.uuid4());box={'done':False,'result':None,'error':None}
    def run():
        try:box['result']=API[pkg][fn](*args)
        except Exception as e:box['error']=type(e).__name__+': '+str(e)
        box['done']=True
    threading.Thread(target=run,daemon=True).start()
    _tasks[tid]=box;return tid
def _task_result(tid):
    box=_tasks[tid]
    if not box['done']:return {'done':False}
    _tasks.pop(tid,None)
    return {'done':True,'result':box['result'],'error':box['error']}
def _task_wait(tid,timeout_ms):
    deadline=time.time()+timeout_ms/1000
    while time.time()<deadline:
        if _tasks[tid]['done']:return _task_result(tid)
        time.sleep(.01)
    return {'done':False}
_tcp_server={'sock':None,'clients':{}}
def _tcp_listen(port):
    import socket
    if _tcp_server['sock']:raise ValueError('TCPサーバーは起動中です')
    s=socket.socket();s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    s.bind(('0.0.0.0',int(port)));s.listen(64)
    _tcp_server['sock']=s;return True
def _tcp_accept(timeout_ms):
    import socket,uuid
    s=_tcp_server['sock']
    if not s:raise ValueError('先に listen が必要です')
    s.settimeout(timeout_ms/1000)
    try:conn,addr=s.accept()
    except (socket.timeout,TimeoutError):return None
    cid=str(uuid.uuid4());_tcp_server['clients'][cid]=conn
    return {'id':cid,'address':addr[0],'port':addr[1]}
def _tcp_client_recv(cid):
    data=_tcp_server['clients'][cid].recv(65536)
    return data.decode('utf8','replace')
def _tcp_client_send(cid,text):
    _tcp_server['clients'][cid].sendall(text.encode());return True
def _tcp_client_close(cid):
    conn=_tcp_server['clients'].pop(cid,None)
    if conn:conn.close()
    return True
def _tcp_stop():
    for cid in list(_tcp_server['clients']):_tcp_client_close(cid)
    if _tcp_server['sock']:_tcp_server['sock'].close();_tcp_server['sock']=None
    return True
def _http_multipart(url,fields,files):
    import uuid,urllib.request as req
    boundary='nexa-'+uuid.uuid4().hex;chunks=[]
    for k,v in fields.items():
        chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k,path in files.items():
        data=Path(path).read_bytes()
        chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; filename="{Path(path).name}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()+data+b'\r\n')
    chunks.append(f'--{boundary}--\r\n'.encode())
    return request('POST',url,b''.join(chunks),
        {'Content-Type':'multipart/form-data; boundary='+boundary})
def _http_stream(url,path):
    import urllib.request as req
    total=0
    with req.urlopen(url,timeout=60) as r,open(path,'wb') as f:
        while True:
            chunk=r.read(65536)
            if not chunk:break
            f.write(chunk);total+=len(chunk)
    return total
def _http_retry_get(url,retries):
    last=None
    for i in range(int(retries)+1):
        try:return request('GET',url,'',{})
        except Exception as e:
            last=e;time.sleep(.5*(i+1))
    raise last
API['process']={'run':_proc_run,'spawn':_proc_spawn,'poll':_proc_poll,
 'wait':_proc_wait,'kill':_proc_kill,
 'which':lambda name:__import__('shutil').which(name)}
API['crypto']={
 'random_bytes':lambda n:_b64_text(__import__('os').urandom(int(n))),
 'random_key':lambda:_b64_text(__import__('os').urandom(32)),
 'pbkdf2':lambda pw,salt,iters:_b64_text(__import__('hashlib').pbkdf2_hmac(
    'sha256',pw.encode(),salt.encode(),int(iters))),
 'compare':lambda a,b:__import__('hmac').compare_digest(str(a),str(b)),
 'xchacha_encrypt':_xchacha_encrypt,'xchacha_decrypt':_xchacha_decrypt,
 'aes_gcm_encrypt':_aes_encrypt,'aes_gcm_decrypt':_aes_decrypt,
 'rsa_keypair':_rsa_keypair,'rsa_sign':_rsa_sign,'rsa_verify':_rsa_verify}
API['logging']={
 'set_level':lambda name:_log_state.update(level={'debug':10,'info':20,'warn':30,'error':40}[name]) or True,
 'set_file':lambda path:_log_state.update(file=path) or True,
 'debug':lambda m:_log_write(10,'DEBUG',m),'info':lambda m:_log_write(20,'INFO',m),
 'warn':lambda m:_log_write(30,'WARN',m),'error':lambda m:_log_write(40,'ERROR',m)}
API['args']={'parse':_args_parse,
 'argv':lambda:list(sys.argv[2:]) if len(sys.argv)>2 else []}
API['tasks']={'submit':_task_submit,'done':lambda tid:_tasks[tid]['done'],
 'result':_task_result,'wait':_task_wait,
 'sleep':lambda ms:(time.sleep(ms/1000),True)[1]}
API['tcp'].update({'listen':_tcp_listen,'accept':_tcp_accept,
 'client_recv':_tcp_client_recv,'client_send':_tcp_client_send,
 'client_close':_tcp_client_close,'stop_server':_tcp_stop})
def _discord_oauth_url(client_id,redirect,scopes):
    from urllib.parse import urlencode
    return 'https://discord.com/oauth2/authorize?'+urlencode(
        {'client_id':client_id,'redirect_uri':redirect,'response_type':'code','scope':scopes})
def _discord_oauth_token(client_id,secret,code,redirect):
    from urllib.parse import urlencode
    body=urlencode({'client_id':client_id,'client_secret':secret,'grant_type':'authorization_code',
                    'code':code,'redirect_uri':redirect})
    return request('POST','https://discord.com/api/v10/oauth2/token',body,
                   {'Content-Type':'application/x-www-form-urlencoded'})
API['discord'].update({'oauth_url':_discord_oauth_url,'oauth_token':_discord_oauth_token})
API['http'].update({'post_multipart':_http_multipart,'stream_to_file':_http_stream,
 'retry_get':_http_retry_get})

# --- bytes / secrets / shlex / fnmatch / ipaddress / compress / itertools / xml ---
# バイト列は既存cryptoと同じくbase64文字列で受け渡す。
def _b64d(s):
    if isinstance(s,(bytes,bytearray)):return bytes(s)
    import base64
    return base64.b64decode(s,validate=True)
def _b64e(b):
    import base64
    return base64.b64encode(bytes(b)).decode()
def _bytes_pack(fmt,values):
    import struct
    if not re.fullmatch(r'[<>=!@]?(\d*[bBhHiIqQfd]|\d*s|x)+',fmt or ''):
        raise ValueError('未対応の書式です: '+str(fmt))
    args=[]
    vi=0
    for count,ch in re.findall(r'(\d*)([bBhHiIqQfdsx])',fmt):
        if ch=='x':continue
        if ch=='s':
            args.append(_b64d(values[vi]));vi+=1
        else:
            n=int(count or 1)
            for _ in range(n):args.append(values[vi]);vi+=1
    return _b64e(struct.pack(fmt,*args))
def _bytes_unpack(fmt,data):
    import struct
    if not re.fullmatch(r'[<>=!@]?(\d*[bBhHiIqQfd]|\d*s|x)+',fmt or ''):
        raise ValueError('未対応の書式です: '+str(fmt))
    out=list(struct.unpack(fmt,_b64d(data)))
    # s はbase64文字列に戻す
    idx=0
    for count,ch in re.findall(r'(\d*)([bBhHiIqQfdsx])',fmt):
        if ch=='x':continue
        if ch=='s':out[idx]=_b64e(out[idx]);idx+=1
        else:idx+=int(count or 1)
    return out
def _read_int(data,offset,size,endian,signed):
    raw=_b64d(data)
    return int.from_bytes(raw[int(offset):int(offset)+size],endian,signed=signed)
def _write_int(value,size,endian,signed):
    return _b64e(int(value).to_bytes(size,endian,signed=signed))
def _mk_read(size,endian,signed=False):
    return lambda data,offset:_read_int(data,offset,size,endian,signed)
def _mk_write(size,endian,signed=False):
    return lambda value:_write_int(value,size,endian,signed)
API['bytes']={
 'from_string':lambda s:_b64e(s.encode()),
 'to_string':lambda b:_b64d(b).decode(),
 'from_list':lambda xs:_b64e(bytes(int(x)&0xFF for x in xs)),
 'to_list':lambda b:list(_b64d(b)),
 'from_hex':lambda h:_b64e(bytes.fromhex(h)),
 'to_hex':lambda b:_b64d(b).hex(),
 'from_base64':lambda b:_b64e(_b64d(b)),
 'to_base64':lambda b:_b64e(_b64d(b)),
 'length':lambda b:len(_b64d(b)),
 'concat':lambda parts:_b64e(b''.join(_b64d(p) for p in parts)),
 'slice':lambda b,start,end:_b64e(_b64d(b)[int(start):int(end)]),
 'get':lambda b,i:_b64d(b)[int(i)],
 'find':lambda b,sub:_b64d(b).find(_b64d(sub)),
 'contains':lambda b,sub:_b64d(sub) in _b64d(b),
 'replace':lambda b,old,new:_b64e(_b64d(b).replace(_b64d(old),_b64d(new))),
 'repeat':lambda b,n:_b64e(_b64d(b)*int(n)),
 'reverse':lambda b:_b64e(_b64d(b)[::-1]),
 'zero':lambda n:_b64e(bytes(int(n))),
 'xor':lambda a,b:_b64e(bytes(x^y for x,y in zip(_b64d(a),_b64d(b)))),
 'pack':_bytes_pack,'unpack':_bytes_unpack,
 'calcsize':lambda fmt:__import__('struct').calcsize(fmt),
 'read_int':_read_int,'write_int':_write_int,
 'read_u8':_mk_read(1,'little'),'write_u8':_mk_write(1,'little'),
 'read_i8':_mk_read(1,'little',True),'write_i8':_mk_write(1,'little',True),
 'read_u16le':_mk_read(2,'little'),'write_u16le':_mk_write(2,'little'),
 'read_u16be':_mk_read(2,'big'),'write_u16be':_mk_write(2,'big'),
 'read_i16le':_mk_read(2,'little',True),'write_i16le':_mk_write(2,'little',True),
 'read_u32le':_mk_read(4,'little'),'write_u32le':_mk_write(4,'little'),
 'read_u32be':_mk_read(4,'big'),'write_u32be':_mk_write(4,'big'),
 'read_i32le':_mk_read(4,'little',True),'write_i32le':_mk_write(4,'little',True),
 'read_i32be':_mk_read(4,'big',True),'write_i32be':_mk_write(4,'big',True),
 'read_u64le':_mk_read(8,'little'),'write_u64le':_mk_write(8,'little'),
 'read_u64be':_mk_read(8,'big'),'write_u64be':_mk_write(8,'big'),
 'read_i64le':_mk_read(8,'little',True),'write_i64le':_mk_write(8,'little',True),
}
def _aes_mode(mode,key_b64,iv_b64,data,encrypt,raw):
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes
        from cryptography.hazmat.primitives import padding as _pad
    except ModuleNotFoundError:
        raise ModuleNotFoundError('cryptography',name='cryptography')
    key=_b64d(key_b64)
    plain=_b64d(data) if raw else data.encode()
    if mode=='ecb':m=modes.ECB()
    elif mode=='cbc':m=modes.CBC(_b64d(iv_b64))
    else:m=modes.CTR(_b64d(iv_b64))
    cipher=Cipher(algorithms.AES(key),m)
    if encrypt:
        if mode in ('cbc','ecb'):
            p=_pad.PKCS7(128).padder();plain=p.update(plain)+p.finalize()
        enc=cipher.encryptor();out=enc.update(plain)+enc.finalize()
        return _b64e(out)
    dec=cipher.decryptor();out=dec.update(_b64d(data))+dec.finalize()
    if mode in ('cbc','ecb'):
        u=_pad.PKCS7(128).unpadder();out=u.update(out)+u.finalize()
    return _b64e(out) if raw else out.decode()
def _jwt_b64(raw):
    import base64
    return base64.urlsafe_b64encode(raw).rstrip(b'=').decode()
def _jwt_unb64(s):
    import base64
    return base64.urlsafe_b64decode(s+'='*(-len(s)%4))
def _jwt_sign(payload,secret):
    import hashlib,hmac
    head=_jwt_b64(json.dumps({'alg':'HS256','typ':'JWT'},separators=(',',':')).encode())
    body=_jwt_b64(json.dumps(payload,separators=(',',':'),ensure_ascii=False).encode())
    sig=hmac.new(secret.encode(),f'{head}.{body}'.encode(),hashlib.sha256).digest()
    return f'{head}.{body}.{_jwt_b64(sig)}'
def _jwt_verify(token,secret):
    import hashlib,hmac
    parts=str(token).split('.')
    if len(parts)!=3:raise ValueError('JWTの形式が不正です')
    head=json.loads(_jwt_unb64(parts[0]))
    if head.get('alg')!='HS256':raise ValueError('未対応のalgです')
    expect=hmac.new(secret.encode(),f'{parts[0]}.{parts[1]}'.encode(),hashlib.sha256).digest()
    if not hmac.compare_digest(expect,_jwt_unb64(parts[2])):
        raise ValueError('JWTの署名が一致しません')
    payload=json.loads(_jwt_unb64(parts[1]))
    if 'exp' in payload and time.time()>payload['exp']:
        raise ValueError('JWTの有効期限切れです')
    return payload
API['crypto'].update({
 'aes_cbc_encrypt':lambda k,iv,p:_aes_mode('cbc',k,iv,p,True,False),
 'aes_cbc_decrypt':lambda k,iv,d:_aes_mode('cbc',k,iv,d,False,False),
 'aes_cbc_encrypt_bytes':lambda k,iv,p:_aes_mode('cbc',k,iv,p,True,True),
 'aes_cbc_decrypt_bytes':lambda k,iv,d:_aes_mode('cbc',k,iv,d,False,True),
 'aes_ecb_encrypt':lambda k,p:_aes_mode('ecb',k,'',p,True,False),
 'aes_ecb_decrypt':lambda k,d:_aes_mode('ecb',k,'',d,False,False),
 'aes_ecb_encrypt_bytes':lambda k,p:_aes_mode('ecb',k,'',p,True,True),
 'aes_ecb_decrypt_bytes':lambda k,d:_aes_mode('ecb',k,'',d,False,True),
 'aes_ctr_encrypt':lambda k,iv,p:_aes_mode('ctr',k,iv,p,True,False),
 'aes_ctr_decrypt':lambda k,iv,d:_aes_mode('ctr',k,iv,d,False,False),
 'aes_ctr_encrypt_bytes':lambda k,iv,p:_aes_mode('ctr',k,iv,p,True,True),
 'aes_ctr_decrypt_bytes':lambda k,iv,d:_aes_mode('ctr',k,iv,d,False,True),
 'jwt_sign':_jwt_sign,'jwt_verify':_jwt_verify,
 'jwt_decode':lambda t:json.loads(_jwt_unb64(str(t).split('.')[1])),
})
def _hmac_algo(algo,key,text):
    import hashlib,hmac
    return hmac.new(utf8(key),utf8(text),getattr(hashlib,algo)).hexdigest()
API['hash'].update({
 'hmac_md5':lambda k,t:_hmac_algo('md5',k,t),
 'hmac_sha1':lambda k,t:_hmac_algo('sha1',k,t),
 'hmac_sha512':lambda k,t:_hmac_algo('sha512',k,t),
 'hash_bytes':lambda name,b:__import__('hashlib').new(name,_b64d(b)).hexdigest(),
 'hmac_bytes':lambda name,k,b:__import__('hmac').new(_b64d(k),_b64d(b),
    getattr(__import__('hashlib'),name)).hexdigest(),
})
API['secrets']={
 'token_hex':lambda n:__import__('secrets').token_hex(int(n)),
 'token_urlsafe':lambda n:__import__('secrets').token_urlsafe(int(n)),
 'token_bytes':lambda n:_b64e(__import__('secrets').token_bytes(int(n))),
 'randbelow':lambda n:__import__('secrets').randbelow(int(n)),
 'choice':lambda xs:__import__('secrets').choice(xs),
 'compare_digest':lambda a,b:__import__('secrets').compare_digest(str(a),str(b)),
}
API['shlex']={
 'split':lambda s:__import__('shlex').split(s),
 'join':lambda xs:__import__('shlex').join([str(x) for x in xs]),
 'quote':lambda s:__import__('shlex').quote(s),
}
API['fnmatch']={
 'match':lambda name,pat:__import__('fnmatch').fnmatch(name,pat),
 'filter':lambda names,pat:__import__('fnmatch').filter(names,pat),
 'translate':lambda pat:__import__('fnmatch').translate(pat),
}
def _ip_parse(text):
    import ipaddress
    ip=ipaddress.ip_address(text)
    return {'address':str(ip),'version':ip.version,'is_private':ip.is_private,
            'is_loopback':ip.is_loopback,'is_global':ip.is_global,
            'is_multicast':ip.is_multicast,'is_reserved':ip.is_reserved,
            'compressed':ip.compressed,'exploded':ip.exploded}
def _ip_network(text):
    import ipaddress
    net=ipaddress.ip_network(text,strict=False)
    return {'network':str(net),'netmask':str(net.netmask),
            'broadcast':str(net.broadcast_address),'num_addresses':net.num_addresses,
            'prefixlen':net.prefixlen,'version':net.version}
API['ipaddress']={
 'parse':_ip_parse,'network':_ip_network,
 'is_private':lambda s:__import__('ipaddress').ip_address(s).is_private,
 'is_loopback':lambda s:__import__('ipaddress').ip_address(s).is_loopback,
 'version':lambda s:__import__('ipaddress').ip_address(s).version,
 'contains':lambda net,ip:__import__('ipaddress').ip_address(ip) in
    __import__('ipaddress').ip_network(net,strict=False),
}
def _comp(mod,text):
    return _b64e(__import__(mod).compress(text.encode()))
def _decomp(mod,data):
    return __import__(mod).decompress(_b64d(data)).decode()
API['compress']={
 'zlib_compress':lambda t:_comp('zlib',t),'zlib_decompress':lambda d:_decomp('zlib',d),
 'gzip_compress':lambda t:_comp('gzip',t),'gzip_decompress':lambda d:_decomp('gzip',d),
 'bz2_compress':lambda t:_comp('bz2',t),'bz2_decompress':lambda d:_decomp('bz2',d),
 'lzma_compress':lambda t:_comp('lzma',t),'lzma_decompress':lambda d:_decomp('lzma',d),
}
API['itertools']={
 'permutations':lambda xs,r:[list(p) for p in __import__('itertools').permutations(xs,int(r))],
 'combinations':lambda xs,r:[list(p) for p in __import__('itertools').combinations(xs,int(r))],
 'product':lambda a,b:[list(p) for p in __import__('itertools').product(a,b)],
 'chain':lambda a,b:list(a)+list(b),
 'accumulate':lambda xs:list(__import__('itertools').accumulate(xs)),
 'pairwise':lambda xs:[list(p) for p in __import__('itertools').pairwise(xs)],
 'repeat':lambda v,n:[v]*int(n),
}
def _xml_parse(text):
    import xml.etree.ElementTree as ET
    def conv(el):
        out={'tag':el.tag,'attrs':dict(el.attrib),'text':(el.text or '').strip(),
             'children':[conv(c) for c in el]}
        return out
    return conv(ET.fromstring(text))
API['xml']={
 'parse':_xml_parse,
 'escape':lambda s:__import__('xml.sax.saxutils',fromlist=['escape']).escape(s),
 'unescape':lambda s:__import__('xml.sax.saxutils',fromlist=['unescape']).unescape(s),
}

# Python名エイリアス
API['json'].update({'loads':API['json']['parse'],'dumps':API['json']['stringify']})
API['regex'].update({'search':lambda pattern,s:(re.search(pattern,s).group(0) if re.search(pattern,s) else None),'match':API['regex']['matches'],
 'sub':API['regex']['replace'],'findall':API['regex']['find_all'],'fullmatch':API['regex']['full_match']})
API['random'].update({'randint':API['random']['integer'],'random':API['random']['unit'],
 'uniform':API['random']['float_range']})
API['time'].update({'time':API['time']['now'],'strftime':API['time']['format'],
 'strptime':API['time']['parse']})
API['csv'].update({'loads':API['csv']['parse'],'dumps':API['csv']['stringify']})

def _execute(op,args):
    pkg=op.split('.')[0] if isinstance(op,str) else ''
    try:
        pkg,fn=op.split('.')
        if pkg in API:
            result=encode(API[pkg][fn](*args))
        else:
            if 'extensions' not in sys.modules:
                sys.path.insert(0,str(Path.home()/'.local/share/nexa'/('py%d.%d'%sys.version_info[:2])))
                sys.path.insert(0,str(Path(__file__).resolve().parent))
            from extensions import EXTRA
            result=encode(EXTRA[pkg][fn](*args))
        if len(result)>MAX:raise ValueError('応答サイズ上限')
        return result
    except ModuleNotFoundError as e:
        return b'e'+encode('ModuleNotFoundError\x1f'+f'{op}: {e.name} が必要です。nexa extras {pkg}')[1:]
    except Exception as e:
        return b'e'+encode(type(e).__name__+'\x1f'+str(op)+': '+str(e))[1:]
def serve(fd):
    sock=Pipe() if fd=="pipes" else socket.socket(fileno=fd)
    with sock,sock.makefile('rb') as stream:
        _channel['sock']=sock;_channel['stream']=stream
        while True:
            header=stream.read(4)
            if not header:break
            size=struct.unpack('=I',header)[0]
            if size>MAX:break
            f=io.BytesIO(stream.read(size))
            op=decode(f);args=decode(f)
            result=_execute(op,args)
            sock.sendall(struct.pack('=I',len(result))+result)
    disconnect()
    for conn in dbs.values():conn.close()
    for conn in connections.values():conn.close()
    for sock in sockets.values():sock.close()
if __name__=='__main__':serve("pipes" if sys.argv[1]=="pipes" else int(sys.argv[1]))
