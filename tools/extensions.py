"""Lazy extension bindings. All callable names and signatures are explicit."""
import importlib,os,json,sys
from pathlib import Path
from functools import partial
def call(module,func,*args,**kwargs):
    return getattr(importlib.import_module(module),func)(*args,**kwargs)
def html_text(s):
    from html.parser import HTMLParser
    class Text(HTMLParser):
        def handle_data(self,t):self.out.append(t)
    p=Text();p.out=[];p.feed(s);p.close();return ''.join(p.out)
def ini(s):
    import configparser
    c=configparser.ConfigParser(interpolation=None);c.read_string(s)
    return {k:dict(c[k]) for k in c.sections()}
def date_add(s,n):
    import datetime as dt
    return str(dt.date.fromisoformat(s)+dt.timedelta(days=n))
def image_size(path):
    from PIL import Image
    with Image.open(path) as im:return im.size
def save_image(path,w,h,color):
    from PIL import Image
    if min(w,h)<=0 or w*h>16000000:raise ValueError('画像サイズ不正')
    Image.new('RGB',(w,h),color).save(path);return True
def square(x):return x*x
def hsv(r,g,b):
    return list(call('colorsys','rgb_to_hsv',r/255,g/255,b/255))
def tg_payload(chat,text):
    return dict(chat_id=str(chat),text=text)
def tg_send(chat,text):
    import urllib.request as url
    token=os.environ['TELEGRAM_BOT_TOKEN']
    if not call('re','fullmatch',r'[0-9]+:[a-zA-Z_0-9-]+',token):raise ValueError('Bot token format')
    class Direct(url.HTTPRedirectHandler):
        def redirect_request(self,*args):return None
    req=url.Request('https://api.telegram.org/bot'+token+'/sendMessage',json.dumps(tg_payload(chat,text)).encode(),{'Content-Type':'application/json'})
    with url.build_opener(Direct).open(req,timeout=15) as res:return json.load(res)
def mysql_query(sql,args):
    import pymysql
    with pymysql.connect(host=os.getenv('MYSQL_HOST','localhost'),user=os.environ['MYSQL_USER'],password=os.environ['MYSQL_PASSWORD'],database=os.environ['MYSQL_DATABASE'],connect_timeout=10,cursorclass=pymysql.cursors.DictCursor) as db:
        with db.cursor() as cur:
            cur.execute(sql,tuple(args));return list(cur.fetchmany(10000))
def app(kind,path,data):
    if kind=='flask':
        from flask import Flask
        srv=Flask('nexa')
        @srv.get(path)
        def page():return data
    else:
        from fastapi import FastAPI
        srv=FastAPI()
        @srv.get(path)
        def page():return data
    return srv
def serve(kind,port,path,data):
    server=app(kind,path,data)
    if kind=='flask':server.run(host='127.0.0.1',port=port,debug=False,use_reloader=False)
    else:call('uvicorn','run',server,host='127.0.0.1',port=port)
    return True
def flask_get(path,data):
    with app('flask',path,data).test_client() as c:return c.get(path).get_data(as_text=True)
def pygame_image(path,w,h,color):
    os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT','1')
    import pygame
    if min(w,h)<=0 or w*h>16000000:raise ValueError('画像サイズ不正')
    surface=pygame.Surface((w,h));surface.fill(color);pygame.image.save(surface,path);return True
def excel(path,rows):
    import openpyxl
    book=openpyxl.Workbook()
    for row in rows:book.active.append(row)
    book.save(path);book.close();return True
def lineplot(path,values):
    from matplotlib.figure import Figure
    f=Figure();ax=f.subplots();ax.plot(values);f.savefig(path);return True
def compress(text):
    import gzip,base64
    return base64.b64encode(gzip.compress(text.encode(),mtime=0)).decode()
def decompress(data):
    import io,gzip,base64
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(data))) as f:
        raw=f.read(8388609)
        if len(raw)>8388608:raise ValueError('展開上限')
        return raw.decode()
def zip_names(name):
    import zipfile
    with zipfile.ZipFile(name) as f:return f.namelist()
def text_diff(a,b):
    return list(call('difflib','ndiff',a.splitlines(),b.splitlines()))
def pick(mod,fn):return partial(call,mod,fn)
# Signatures also generate the public NEXA wrappers.
# --- generic bridge to the underlying Python module ---
MODULES={'stats':'statistics','decimal':'decimal','fractions':'fractions','geometry':'math',
 'combinatorics':'math','calendar':'calendar','date':'datetime','path':'os.path','glob':'glob',
 'html':'html','ini':'configparser','toml':'tomllib','unicode':'unicodedata','textwrap':'textwrap',
 'diff':'difflib','colors':'colorsys','emoji':'unicodedata','counter':'collections','heap':'heapq',
 'bisect':'bisect','system':'platform','gzip':'gzip','zip':'zipfile','mime':'mimetypes',
 'flask':'flask','fastapi':'fastapi','numpy':'numpy','pandas':'pandas','pillow':'PIL.Image',
 'pygame':'pygame','mysql':'pymysql','yaml':'yaml','excel':'openpyxl','plot':'matplotlib.pyplot',
 'scipy':'scipy'}
_handles={};_next_handle=[0];_current_pkg=['']
def _register(obj,pkg=None):
    _next_handle[0]+=1;key='py:'+str(_next_handle[0]);_handles[key]=obj
    return {'handle':key,'type':type(obj).__module__+'.'+type(obj).__qualname__,
            'pkg':pkg or _current_pkg[0]}
def convert_in(v):
    if isinstance(v,dict) and set(v)>={'handle'} and v.get('handle') in _handles:
        return _handles[v['handle']]
    if isinstance(v,list):return [convert_in(x) for x in v]
    if isinstance(v,dict):return {k:convert_in(x) for k,x in v.items()}
    return v
def convert_out(v,depth=0):
    if depth>60:raise ValueError('データが深すぎます')
    if v is None or isinstance(v,(str,bool)):return v
    if isinstance(v,int):return int(v)
    if isinstance(v,float):return float(v)
    if isinstance(v,bytes):return v
    if isinstance(v,(list,tuple,set,frozenset)):return [convert_out(x,depth+1) for x in v]
    if isinstance(v,dict):return {str(k):convert_out(x,depth+1) for k,x in v.items()}
    mod=type(v).__module__
    if mod=='datetime':return v.isoformat()
    if mod in ('decimal','fractions','pathlib'):return str(v)
    if mod=='enum' or type(v).__bases__ and type(v).__bases__[0].__module__=='enum':
        return convert_out(v.value,depth+1)
    if hasattr(v,'to_dict') and type(v).__name__=='DataFrame':
        return convert_out(v.to_dict('records'),depth+1)
    if hasattr(v,'tolist') and hasattr(v,'shape'):
        return convert_out(v.tolist(),depth+1)
    if type(v).__module__=='numpy' and hasattr(v,'item'):return convert_out(v.item(),depth+1)
    if type(v).__name__=='Series' and hasattr(v,'tolist'):
        return convert_out(v.tolist(),depth+1)
    return _register(v)
def _import_module(pkg):
    # 標準ライブラリは、同名のユーザーファイル (profile.py 等) に
    # 影を踏まれないよう、カレントディレクトリを外して import する。
    name=MODULES[pkg]
    if pkg not in globals().get('STDLIB',{}):
        return importlib.import_module(name)
    import sysconfig
    stdlib=sysconfig.get_path('stdlib')
    loaded=sys.modules.get(name)
    if loaded is not None:
        path=getattr(loaded,'__file__',None) or ''
        if not path or path.startswith(stdlib) or name.split('.')[0] in sys.builtin_module_names:
            return loaded
        del sys.modules[name]
    saved=sys.path[:]
    cwd=os.getcwd()
    sys.path=[p for p in saved if p not in ('',cwd)]
    try:
        return importlib.import_module(name)
    finally:
        sys.path=saved
def _resolve(pkg,name):
    if pkg not in MODULES:raise ValueError('汎用ブリッジ対象外です')
    if not isinstance(name,str) or not name or any(not p.isidentifier() or p.startswith('_') for p in name.split('.')):
        raise ValueError('名前が不正です')
    obj=_import_module(pkg)
    for part in name.split('.'):
        obj=getattr(obj,part)
    return obj
def generic_call(pkg,name,args,kwargs):
    _current_pkg[0]=pkg;fn=_resolve(pkg,name)
    if not callable(fn):raise ValueError('呼び出し可能ではありません')
    return convert_out(fn(*convert_in(args),**convert_in(kwargs)))
def generic_attr(pkg,name):
    return convert_out(_resolve(pkg,name))
def generic_new(pkg,name,args,kwargs):
    _current_pkg[0]=pkg;cls=_resolve(pkg,name)
    return _register(cls(*convert_in(args),**convert_in(kwargs)))
def _handle_obj(handle):
    key=handle.get('handle') if isinstance(handle,dict) else handle
    if key not in _handles:raise ValueError('ハンドルが無効です')
    return _handles[key]
def generic_method(pkg,handle,name,args,kwargs):
    _current_pkg[0]=pkg;obj=_handle_obj(handle)
    if not isinstance(name,str) or any(not p.isidentifier() or p.startswith('_') for p in name.split('.')):
        raise ValueError('名前が不正です')
    for part in name.split('.'):obj=getattr(obj,part)
    if not callable(obj):raise ValueError('呼び出し可能ではありません')
    return convert_out(obj(*convert_in(args),**convert_in(kwargs)))
def generic_get(pkg,handle,name):
    _current_pkg[0]=pkg;obj=_handle_obj(handle)
    if not isinstance(name,str) or any(not p.isidentifier() or p.startswith('_') for p in name.split('.')):
        raise ValueError('名前が不正です')
    for part in name.split('.'):obj=getattr(obj,part)
    return convert_out(obj)
def generic_release(pkg,handle):
    key=handle.get('handle') if isinstance(handle,dict) else handle
    return _handles.pop(key,None) is not None
def generic_functions(pkg):
    mod=_import_module(pkg)
    return sorted(n for n in dir(mod) if not n.startswith('_'))
GENERIC={'call(name,args,kwargs)':generic_call,'attr(name)':generic_attr,
 'new(name,args,kwargs)':generic_new,'method(handle,name,args,kwargs)':generic_method,
 'prop(handle,name)':generic_get,'dispose(handle)':generic_release,'functions()':generic_functions}
# --- telegram Bot API ---
def tg_api(method,params):
    import urllib.request as url,re
    token=os.environ['TELEGRAM_BOT_TOKEN']
    if not re.fullmatch(r'[0-9]+:[a-zA-Z_0-9-]+',token):raise ValueError('Bot token format')
    if not re.fullmatch(r'[a-zA-Z]+',str(method)):raise ValueError('method が不正です')
    class Direct(url.HTTPRedirectHandler):
        def redirect_request(self,*args):return None
    req=url.Request('https://api.telegram.org/bot'+token+'/'+method,
                    json.dumps(params or {}).encode(),{'Content-Type':'application/json'})
    with url.build_opener(Direct).open(req,timeout=60) as res:return json.load(res)
def tg(method,**params):return tg_api(method,params)
# --- assorted named helpers ---
def ini_stringify(data):
    import configparser,io
    c=configparser.ConfigParser(interpolation=None)
    for section,values in data.items():c[section]={k:str(v) for k,v in values.items()}
    out=io.StringIO();c.write(out);return out.getvalue()
def toml_stringify(data):
    def val(v):
        if isinstance(v,bool):return 'true' if v else 'false'
        if isinstance(v,(int,float)):return repr(v)
        if isinstance(v,list):return '['+', '.join(val(x) for x in v)+']'
        return json.dumps(str(v),ensure_ascii=False)
    lines=[];tables=[]
    for k,v in data.items():
        if isinstance(v,dict):tables.append((k,v))
        else:lines.append(f'{k} = {val(v)}')
    for k,v in tables:
        lines.append(f'[{k}]')
        for kk,vv in v.items():
            if not isinstance(vv,dict):lines.append(f'{kk} = {val(vv)}')
    return '\n'.join(lines)+'\n'
def date_parts(iso):
    import datetime as dt
    d=dt.date.fromisoformat(iso)
    return {'year':d.year,'month':d.month,'day':d.day,'weekday':d.weekday()}
def date_add_months(iso,months):
    import datetime as dt,calendar as cal
    d=dt.date.fromisoformat(iso);total=d.year*12+(d.month-1)+months
    y,m=divmod(total,12);m+=1
    return str(dt.date(y,m,min(d.day,cal.monthrange(y,m)[1])))
def zip_read_text(path,name):
    import zipfile
    with zipfile.ZipFile(path) as f:return f.read(name).decode()
def zip_write_text(path,name,text):
    import zipfile
    with zipfile.ZipFile(path,'a',zipfile.ZIP_DEFLATED) as f:f.writestr(name,text)
    return True
def zip_infos(path):
    import zipfile
    with zipfile.ZipFile(path) as f:
        return [{'name':i.filename,'size':i.file_size,'compressed':i.compress_size} for i in f.infolist()]
def zip_extract(path,dest):
    import zipfile
    base=Path(dest).resolve();base.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(path) as f:
        for i in f.infolist():
            target=(base/i.filename).resolve()
            if base not in target.parents and target!=base:raise ValueError('不正なパスを含むzipです')
        f.extractall(base)
    return True
def heap_push(values,x):
    import heapq
    out=list(values);heapq.heapify(out);heapq.heappush(out,x);return out
def heap_pop(values):
    import heapq
    out=list(values);heapq.heapify(out);value=heapq.heappop(out)
    return {'value':value,'rest':out}
def pillow_op(src,dst,op,*args):
    from PIL import Image,ImageFilter,ImageOps
    with Image.open(src) as im:
        if op=='resize':out=im.resize(args)
        elif op=='rotate':out=im.rotate(args[0],expand=True)
        elif op=='crop':out=im.crop(tuple(args))
        elif op=='flip':out=ImageOps.mirror(im)
        elif op=='grayscale':out=ImageOps.grayscale(im)
        elif op=='blur':out=im.filter(ImageFilter.GaussianBlur(args[0]))
        elif op=='sharpen':out=im.filter(ImageFilter.SHARPEN)
        elif op=='thumbnail':
            out=im.copy();out.thumbnail(args)
        elif op=='convert':out=im.convert(args[0])
        else:raise ValueError(op)
        out.save(dst)
    return True
def pillow_info(path):
    from PIL import Image
    with Image.open(path) as im:
        return {'width':im.width,'height':im.height,'mode':im.mode,'format':im.format or ''}
def pandas_frame(rows):
    import pandas as pd
    return pd.DataFrame(rows)
def excel_read(path):
    import openpyxl
    book=openpyxl.load_workbook(path,read_only=True,data_only=True)
    rows=[list(r) for r in book.active.iter_rows(values_only=True)]
    book.close();return rows
def excel_sheets(path):
    import openpyxl
    book=openpyxl.load_workbook(path,read_only=True)
    names=book.sheetnames;book.close();return names
def plot_kind(kind,path,values,title):
    from matplotlib.figure import Figure
    f=Figure();ax=f.subplots()
    if kind=='line':ax.plot(values)
    elif kind=='bar':ax.bar(range(len(values)),values)
    elif kind=='scatter':ax.scatter([p[0] for p in values],[p[1] for p in values])
    elif kind=='hist':ax.hist(values)
    elif kind=='pie':ax.pie(values)
    if title:ax.set_title(title)
    f.savefig(path);return True
def routes_app(kind,routes):
    if kind=='flask':
        from flask import Flask,jsonify
        srv=Flask('nexa')
        for path,data in routes.items():
            srv.add_url_rule(path,endpoint=path,view_func=(lambda d=data:d))
    else:
        from fastapi import FastAPI
        srv=FastAPI()
        for path,data in routes.items():
            srv.add_api_route(path,(lambda d=data:d),methods=['GET'])
    return srv
def serve_routes(kind,port,routes):
    server=routes_app(kind,routes)
    if kind=='flask':server.run(host='127.0.0.1',port=port,debug=False,use_reloader=False)
    else:call('uvicorn','run',server,host='127.0.0.1',port=port)
    return True
def mysql_conn():
    import pymysql
    return pymysql.connect(host=os.getenv('MYSQL_HOST','localhost'),user=os.environ['MYSQL_USER'],
        password=os.environ['MYSQL_PASSWORD'],database=os.environ['MYSQL_DATABASE'],
        connect_timeout=10,cursorclass=pymysql.cursors.DictCursor)
def mysql_execute(sql,args):
    with mysql_conn() as db:
        with db.cursor() as cur:
            n=cur.execute(sql,tuple(args));db.commit();return n
def mysql_insert(table,row):
    import re
    if not re.fullmatch(r'[A-Za-z_]\w*',str(table)):raise ValueError('テーブル名が不正です')
    cols=list(row)
    if any(not re.fullmatch(r'[A-Za-z_]\w*',str(c)) for c in cols):raise ValueError('列名が不正です')
    sql=f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join(['%s']*len(cols))})"
    return mysql_execute(sql,[row[c] for c in cols])
def dec(a):return call('decimal','Decimal',str(a))
def frac(a,b):return call('fractions','Fraction',a,b)
TABLE={
'stats':{'mean(values)':pick('statistics','mean'),'median(values)':pick('statistics','median'),'stdev(values)':pick('statistics','stdev'),
 'mode(values)':pick('statistics','mode'),'multimode(values)':pick('statistics','multimode'),
 'variance(values)':pick('statistics','variance'),'pvariance(values)':pick('statistics','pvariance'),
 'pstdev(values)':pick('statistics','pstdev'),'fmean(values)':pick('statistics','fmean'),
 'harmonic_mean(values)':pick('statistics','harmonic_mean'),'geometric_mean(values)':pick('statistics','geometric_mean'),
 'quantiles(values,n)':lambda x,n:call('statistics','quantiles',x,n=n),
 'median_low(values)':pick('statistics','median_low'),'median_high(values)':pick('statistics','median_high')},
'decimal':{'add(a,b)':lambda a,b:str(dec(a)+dec(b)),'mul(a,b)':lambda a,b:str(dec(a)*dec(b)),
 'sub(a,b)':lambda a,b:str(dec(a)-dec(b)),'div(a,b)':lambda a,b:str(dec(a)/dec(b)),
 'compare(a,b)':lambda a,b:(dec(a)>dec(b))-(dec(a)<dec(b)),
 'quantize(a,exp)':lambda a,e:str(dec(a).quantize(dec(e))),'sqrt(a)':lambda a:str(dec(a).sqrt()),
 'neg(a)':lambda a:str(-dec(a)),'abs(a)':lambda a:str(abs(dec(a))),'to_float(a)':lambda a:float(dec(a))},
'fractions':{'reduce(a,b)':lambda a,b:str(frac(a,b)),
 'add(a,b,c,d)':lambda a,b,c,d:str(frac(a,b)+frac(c,d)),'sub(a,b,c,d)':lambda a,b,c,d:str(frac(a,b)-frac(c,d)),
 'mul(a,b,c,d)':lambda a,b,c,d:str(frac(a,b)*frac(c,d)),'div(a,b,c,d)':lambda a,b,c,d:str(frac(a,b)/frac(c,d)),
 'parts(a,b)':lambda a,b:{'numerator':frac(a,b).numerator,'denominator':frac(a,b).denominator},
 'limit_denominator(a,b,max_denominator)':lambda a,b,m:str(frac(a,b).limit_denominator(m)),
 'to_float(a,b)':lambda a,b:float(frac(a,b))},
'geometry':{'distance(a,b)':pick('math','dist'),'hypot(x,y)':pick('math','hypot'),
 'circle_area(r)':lambda r:3.141592653589793*r*r,'circle_circumference(r)':lambda r:2*3.141592653589793*r,
 'triangle_area(base,height)':lambda b,h:b*h/2,'rect_area(w,h)':lambda w,h:w*h,
 'midpoint(a,b)':lambda a,b:[(a[0]+b[0])/2,(a[1]+b[1])/2],
 'slope(a,b)':lambda a,b:(b[1]-a[1])/(b[0]-a[0]),
 'manhattan(a,b)':lambda a,b:abs(a[0]-b[0])+abs(a[1]-b[1])},
'combinatorics':{'choose(n,k)':pick('math','comb'),'perm(n,k)':pick('math','perm'),'factorial(n)':pick('math','factorial'),
 'permutations(items)':lambda x:[list(p) for p in call('itertools','permutations',x)],
 'combinations(items,k)':lambda x,k:[list(p) for p in call('itertools','combinations',x,k)],
 'product(a,b)':lambda a,b:[list(p) for p in call('itertools','product',a,b)]},
'calendar':{'leap(year)':pick('calendar','isleap'),'weekday(year,month,day)':pick('calendar','weekday'),
 'month_days(year,month)':lambda y,m:call('calendar','monthrange',y,m)[1],
 'month_name(month)':lambda m:__import__('calendar').month_name[m],
 'day_name(weekday)':lambda d:__import__('calendar').day_name[d],
 'month_calendar(year,month)':pick('calendar','monthcalendar'),
 'is_weekend(year,month,day)':lambda y,m,d:call('calendar','weekday',y,m,d)>=5},
'date':{'add(iso,days)':date_add,'today()':lambda:str(importlib.import_module('datetime').date.today()),
 'parts(iso)':date_parts,'add_months(iso,months)':date_add_months,
 'diff_days(a,b)':lambda a,b:(call('datetime','date',*map(int,a.split('-')))-call('datetime','date',*map(int,b.split('-')))).days,
 'weekday(iso)':lambda s:date_parts(s)['weekday'],
 'now()':lambda:importlib.import_module('datetime').datetime.now().isoformat(),
 'timestamp()':lambda:int(importlib.import_module('datetime').datetime.now().timestamp()),
 'from_timestamp(sec)':lambda sec:importlib.import_module('datetime').datetime.fromtimestamp(sec).isoformat(),
 'format(iso,fmt)':lambda s,f:call('datetime','date',*map(int,s.split('-'))).strftime(f)},
'path':{'join(a,b)':os.path.join,'basename(path)':os.path.basename,'suffix(path)':lambda path:Path(path).suffix,
 'join_many(parts)':lambda parts:os.path.join(*parts),'dirname(path)':os.path.dirname,
 'stem(path)':lambda p:Path(p).stem,'with_suffix(path,suffix)':lambda p,s:str(Path(p).with_suffix(s)),
 'absolute(path)':lambda p:str(Path(p).absolute()),'expand_user(path)':lambda p:str(Path(p).expanduser()),
 'parts(path)':lambda p:list(Path(p).parts),'is_absolute(path)':lambda p:Path(p).is_absolute(),
 'exists(path)':lambda p:Path(p).exists(),'common(a,b)':lambda a,b:os.path.commonpath([a,b])},
'glob':{'match(path,pattern)':pick('fnmatch','fnmatchcase'),'files(pattern)':lambda pattern:sorted(call('glob','glob',pattern)),
 'recursive(pattern)':lambda pattern:sorted(call('glob','glob',pattern,recursive=True)),
 'translate(pattern)':pick('fnmatch','translate')},
'html':{'escape(text)':pick('html','escape'),'unescape(text)':pick('html','unescape'),'text(source)':html_text,
 'escape_attr(text)':lambda s:call('html','escape',s,quote=True)},
'ini':{'parse(text)':ini,'stringify(data)':ini_stringify,
 'valid(text)':lambda s:_try(lambda:ini(s))},
'toml':{'parse(text)':pick('tomllib','loads'),'stringify(data)':toml_stringify,
 'valid(text)':lambda s:_try(lambda:call('tomllib','loads',s))},
'unicode':{'normalize(form,text)':pick('unicodedata','normalize'),'category(ch)':pick('unicodedata','category'),
 'name(ch)':pick('unicodedata','name'),'east_asian_width(ch)':pick('unicodedata','east_asian_width'),
 'combining(ch)':pick('unicodedata','combining'),'is_printable(text)':lambda s:s.isprintable(),
 'digit(ch)':lambda ch:call('unicodedata','digit',ch),'numeric(ch)':lambda ch:call('unicodedata','numeric',ch)},
'textwrap':{'wrap(text,width)':pick('textwrap','wrap'),'dedent(text)':pick('textwrap','dedent'),
 'fill(text,width)':pick('textwrap','fill'),'indent(text,prefix)':pick('textwrap','indent'),
 'shorten(text,width)':pick('textwrap','shorten')},
'diff':{'lines(a,b)':text_diff,
 'ratio(a,b)':lambda a,b:call('difflib','SequenceMatcher',None,a,b).ratio(),
 'unified(a,b)':lambda a,b:list(call('difflib','unified_diff',a.splitlines(),b.splitlines(),lineterm='')),
 'close_matches(word,candidates)':lambda w,c:call('difflib','get_close_matches',w,c)},
'colors':{'hsv(r,g,b)':hsv,'rgb(h,s,v)':lambda h,s,v:[round(i*255) for i in call('colorsys','hsv_to_rgb',h,s,v)],
 'hex_to_rgb(text)':lambda s:[int(s.lstrip('#')[i:i+2],16) for i in (0,2,4)],
 'rgb_to_hex(r,g,b)':lambda r,g,b:'#%02x%02x%02x'%(r,g,b),
 'hls(r,g,b)':lambda r,g,b:list(call('colorsys','rgb_to_hls',r/255,g/255,b/255)),
 'lighten(r,g,b,factor)':lambda r,g,b,f:[min(255,round(c+(255-c)*f)) for c in (r,g,b)],
 'darken(r,g,b,factor)':lambda r,g,b,f:[max(0,round(c*(1-f))) for c in (r,g,b)]},
'emoji':{'lookup(name)':pick('unicodedata','lookup'),'name(ch)':pick('unicodedata','name'),
 'codepoints(text)':lambda s:[ord(c) for c in s],'from_codepoint(n)':lambda n:chr(n),
 'is_emoji(ch)':lambda ch:ord(ch)>=0x1F000 or ch in '☀☁☂★☆♥♠♣♦⚙⚠✅❌'},
'counter':{'counts(items)':lambda x:dict(call('collections','Counter',map(str,x))),
 'most_common(items,n)':lambda x,n:[[k,v] for k,v in call('collections','Counter',map(str,x)).most_common(n)],
 'total(items)':lambda x:len(x),
 'merge(a,b)':lambda a,b:dict(call('collections','Counter',map(str,a))+call('collections','Counter',map(str,b)))},
'heap':{'largest(n,values)':pick('heapq','nlargest'),'smallest(n,values)':pick('heapq','nsmallest'),
 'heapify(values)':lambda x:_heapify(x),'push(values,x)':heap_push,'pop(values)':heap_pop,
 'merge(a,b)':lambda a,b:sorted(list(a)+list(b))},
'bisect':{'left(values,x)':pick('bisect','bisect_left'),'right(values,x)':pick('bisect','bisect_right'),
 'insort(values,x)':lambda x,v:_insort(x,v),
 'find(values,x)':lambda x,v:_bisect_find(x,v),
 'count(values,x)':lambda x,v:call('bisect','bisect_right',x,v)-call('bisect','bisect_left',x,v)},
'system':{'os()':pick('platform','system'),'arch()':pick('platform','machine'),'cores()':os.cpu_count,
 'version()':pick('platform','version'),'release()':pick('platform','release'),
 'python_version()':pick('platform','python_version'),'processor()':pick('platform','processor'),
 'home()':lambda:str(Path.home()),'executable()':lambda:sys.executable,'pid()':os.getpid},
'gzip':{'compress(text)':compress,'decompress(data)':decompress,
 'compress_level(text,level)':lambda s,n:__import__('base64').b64encode(call('gzip','compress',s.encode(),compresslevel=n,mtime=0)).decode()},
'zip':{'names(path)':zip_names,'valid(path)':pick('zipfile','is_zipfile'),
 'read_text(path,name)':zip_read_text,'write_text(path,name,text)':zip_write_text,
 'infos(path)':zip_infos,'extract(path,dest)':zip_extract},
'mime':{'type(path)':lambda p:call('mimetypes','guess_type',p)[0],
 'extension(mime_type)':lambda t:call('mimetypes','guess_extension',t),
 'all_extensions(mime_type)':lambda t:call('mimetypes','guess_all_extensions',t)},
'telegram':{'payload(chat,text)':tg_payload,'send(chat,text)':tg_send,'api(method,params)':tg_api,
 'me()':lambda:tg('getMe'),'send_message(chat,text)':lambda c,t:tg('sendMessage',chat_id=str(c),text=t),
 'send_options(chat,params)':lambda c,p:tg_api('sendMessage',{'chat_id':str(c),**p}),
 'send_photo(chat,url)':lambda c,u:tg('sendPhoto',chat_id=str(c),photo=u),
 'send_document(chat,url)':lambda c,u:tg('sendDocument',chat_id=str(c),document=u),
 'send_audio(chat,url)':lambda c,u:tg('sendAudio',chat_id=str(c),audio=u),
 'send_video(chat,url)':lambda c,u:tg('sendVideo',chat_id=str(c),video=u),
 'send_sticker(chat,file_id)':lambda c,f:tg('sendSticker',chat_id=str(c),sticker=f),
 'edit_message(chat,message_id,text)':lambda c,m,t:tg('editMessageText',chat_id=str(c),message_id=m,text=t),
 'delete_message(chat,message_id)':lambda c,m:tg('deleteMessage',chat_id=str(c),message_id=m),
 'forward(chat,from_chat,message_id)':lambda c,f,m:tg('forwardMessage',chat_id=str(c),from_chat_id=str(f),message_id=m),
 'copy_message(chat,from_chat,message_id)':lambda c,f,m:tg('copyMessage',chat_id=str(c),from_chat_id=str(f),message_id=m),
 'answer_callback(callback_id,text)':lambda i,t:tg('answerCallbackQuery',callback_query_id=str(i),text=t),
 'get_updates(offset,timeout)':lambda o,t:tg('getUpdates',offset=o,timeout=t),
 'set_webhook(url)':lambda u:tg('setWebhook',url=u),'delete_webhook()':lambda:tg('deleteWebhook'),
 'webhook_info()':lambda:tg('getWebhookInfo'),'get_chat(chat)':lambda c:tg('getChat',chat_id=str(c)),
 'get_member(chat,user)':lambda c,u:tg('getChatMember',chat_id=str(c),user_id=int(u)),
 'member_count(chat)':lambda c:tg('getChatMemberCount',chat_id=str(c)),
 'ban(chat,user)':lambda c,u:tg('banChatMember',chat_id=str(c),user_id=int(u)),
 'unban(chat,user)':lambda c,u:tg('unbanChatMember',chat_id=str(c),user_id=int(u)),
 'pin(chat,message_id)':lambda c,m:tg('pinChatMessage',chat_id=str(c),message_id=m),
 'unpin(chat,message_id)':lambda c,m:tg('unpinChatMessage',chat_id=str(c),message_id=m),
 'chat_action(chat,action)':lambda c,a:tg('sendChatAction',chat_id=str(c),action=a),
 'send_poll(chat,question,options)':lambda c,q,o:tg('sendPoll',chat_id=str(c),question=q,options=o),
 'send_dice(chat)':lambda c:tg('sendDice',chat_id=str(c)),
 'set_my_commands(commands)':lambda cmds:tg('setMyCommands',commands=cmds),
 'get_my_commands()':lambda:tg('getMyCommands'),'leave_chat(chat)':lambda c:tg('leaveChat',chat_id=str(c)),
 'set_chat_title(chat,title)':lambda c,t:tg('setChatTitle',chat_id=str(c),title=t),
 'set_chat_description(chat,text)':lambda c,t:tg('setChatDescription',chat_id=str(c),description=t)},
'flask':{'serve(port,path,data)':partial(serve,'flask'),'get(path,data)':flask_get,
 'serve_routes(port,routes)':partial(serve_routes,'flask'),
 'version()':lambda:importlib.import_module('flask').__version__},
'fastapi':{'serve(port,path,data)':partial(serve,'fastapi'),'schema(path,data)':lambda p,d:app('fastapi',p,d).openapi(),
 'serve_routes(port,routes)':partial(serve_routes,'fastapi'),
 'version()':lambda:importlib.import_module('fastapi').__version__},
'numpy':{'mean(values)':lambda x:float(call('numpy','mean',x)),'dot(a,b)':lambda a,b:convert_out(call('numpy','dot',a,b)),'zeros(n)':lambda n:call('numpy','zeros',n).tolist(),
 'ones(n)':lambda n:call('numpy','ones',n).tolist(),'arange(n)':lambda n:call('numpy','arange',n).tolist(),
 'linspace(a,b,n)':lambda a,b,n:call('numpy','linspace',a,b,n).tolist(),
 'sum(values)':lambda x:convert_out(call('numpy','sum',x)),'min(values)':lambda x:convert_out(call('numpy','min',x)),
 'max(values)':lambda x:convert_out(call('numpy','max',x)),'std(values)':lambda x:float(call('numpy','std',x)),
 'var(values)':lambda x:float(call('numpy','var',x)),'median(values)':lambda x:float(call('numpy','median',x)),
 'sort(values)':lambda x:call('numpy','sort',x).tolist(),
 'reshape(values,rows,cols)':lambda x,r,c:call('numpy','reshape',x,(r,c)).tolist(),
 'transpose(values)':lambda x:call('numpy','transpose',x).tolist(),
 'matmul(a,b)':lambda a,b:call('numpy','matmul',a,b).tolist(),
 'add(a,b)':lambda a,b:convert_out(call('numpy','add',a,b)),'sub(a,b)':lambda a,b:convert_out(call('numpy','subtract',a,b)),
 'mul(a,b)':lambda a,b:convert_out(call('numpy','multiply',a,b)),'div(a,b)':lambda a,b:convert_out(call('numpy','divide',a,b)),
 'clip(values,lo,hi)':lambda x,lo,hi:call('numpy','clip',x,lo,hi).tolist(),
 'unique(values)':lambda x:call('numpy','unique',x).tolist(),
 'concatenate(a,b)':lambda a,b:call('numpy','concatenate',[a,b]).tolist(),
 'shape(values)':lambda x:list(call('numpy','shape',x)),
 'version()':lambda:importlib.import_module('numpy').__version__},
'pandas':{'columns(rows)':lambda x:list(call('pandas','DataFrame',x).columns),'sort(rows,key)':lambda x,k:call('pandas','DataFrame',x).sort_values(k).to_dict('records'),
 'read_csv(path)':lambda p:convert_out(call('pandas','read_csv',p)),
 'write_csv(path,rows)':lambda p,rows:pandas_frame(rows).to_csv(p,index=False) or True,
 'head(rows,n)':lambda x,n:pandas_frame(x).head(n).to_dict('records'),
 'tail(rows,n)':lambda x,n:pandas_frame(x).tail(n).to_dict('records'),
 'describe(rows,key)':lambda x,k:convert_out(pandas_frame(x)[k].describe().to_dict()),
 'group_mean(rows,group,key)':lambda x,g,k:convert_out(pandas_frame(x).groupby(g)[k].mean().to_dict()),
 'value_counts(rows,key)':lambda x,k:convert_out(pandas_frame(x)[k].value_counts().to_dict()),
 'filter_eq(rows,key,value)':lambda x,k,v:pandas_frame(x)[pandas_frame(x)[k]==v].to_dict('records'),
 'drop_nulls(rows)':lambda x:pandas_frame(x).dropna().to_dict('records'),
 'version()':lambda:importlib.import_module('pandas').__version__},
'pillow':{'size(path)':image_size,'create(path,width,height,color)':save_image,'info(path)':pillow_info,
 'resize(src,dst,width,height)':lambda s,d,w,h:pillow_op(s,d,'resize',w,h),
 'rotate(src,dst,degrees)':lambda s,d,n:pillow_op(s,d,'rotate',n),
 'crop(src,dst,left,upper,right,lower)':lambda s,d,a,b,c,e:pillow_op(s,d,'crop',a,b,c,e),
 'flip(src,dst)':lambda s,d:pillow_op(s,d,'flip'),'grayscale(src,dst)':lambda s,d:pillow_op(s,d,'grayscale'),
 'blur(src,dst,radius)':lambda s,d,r:pillow_op(s,d,'blur',r),
 'sharpen(src,dst)':lambda s,d:pillow_op(s,d,'sharpen'),
 'thumbnail(src,dst,width,height)':lambda s,d,w,h:pillow_op(s,d,'thumbnail',w,h),
 'convert(src,dst,mode)':lambda s,d,m:pillow_op(s,d,'convert',m)},
'pygame':{'image(path,width,height,color)':pygame_image,'collide(a,b)':lambda a,b:bool(call('pygame','Rect',a).colliderect(b)),
 'rect(x,y,w,h)':lambda x,y,w,h:{'x':x,'y':y,'width':w,'height':h,'area':w*h,'center':[x+w//2,y+h//2]},
 'contains(rect,point)':lambda r,p:bool(call('pygame','Rect',r).collidepoint(p)),
 'intersection(a,b)':lambda a,b:list(call('pygame','Rect',a).clip(b)),
 'move(rect,dx,dy)':lambda r,dx,dy:list(call('pygame','Rect',r).move(dx,dy)),
 'version()':lambda:importlib.import_module('pygame').version.ver},
'mysql':{'query(sql,params)':mysql_query,'version()':lambda:importlib.import_module('pymysql').__version__,
 'execute(sql,params)':mysql_execute,'insert(table,row)':mysql_insert,
 'tables()':lambda:[next(iter(r.values())) for r in mysql_query('SHOW TABLES',[])],
 'columns(table)':lambda t:mysql_query(f'SHOW COLUMNS FROM {t}',[]) if __import__('re').fullmatch(r'[A-Za-z_]\w*',str(t)) else (_ for _ in ()).throw(ValueError('テーブル名が不正です'))},
'yaml':{'parse(text)':pick('yaml','safe_load'),'stringify(value)':pick('yaml','safe_dump'),
 'parse_all(text)':lambda s:list(call('yaml','safe_load_all',s)),
 'valid(text)':lambda s:_try(lambda:call('yaml','safe_load',s))},
'excel':{'save(path,rows)':excel,'read(path)':excel_read,'sheets(path)':excel_sheets,
 'save_sheet(path,sheet,rows)':lambda p,s,rows:_excel_sheet(p,s,rows)},
'plot':{'line(path,values)':lineplot,'bar(path,values)':lambda p,v:plot_kind('bar',p,v,''),
 'scatter(path,points)':lambda p,v:plot_kind('scatter',p,v,''),
 'hist(path,values)':lambda p,v:plot_kind('hist',p,v,''),'pie(path,values)':lambda p,v:plot_kind('pie',p,v,''),
 'line_titled(path,values,title)':lambda p,v,t:plot_kind('line',p,v,t)},
'scipy':{'norm(values)':lambda x:float(call('scipy.linalg','norm',x)),
 'distance(a,b)':lambda a,b:float(call('scipy.spatial.distance','euclidean',a,b)),
 'det(matrix)':lambda m:float(call('scipy.linalg','det',m)),
 'inv(matrix)':lambda m:call('scipy.linalg','inv',m).tolist(),
 'solve(matrix,values)':lambda m,v:call('scipy.linalg','solve',m,v).tolist(),
 'fft_mag(values)':lambda x:[float(abs(v)) for v in call('scipy.fft','fft',x)],
 'version()':lambda:importlib.import_module('scipy').__version__},
}
def _try(fn):
    try:fn();return True
    except Exception:return False
def _heapify(values):
    import heapq
    out=list(values);heapq.heapify(out);return out
def _insort(values,x):
    import bisect
    out=list(values);bisect.insort(out,x);return out
def _bisect_find(values,x):
    import bisect
    i=bisect.bisect_left(values,x)
    return i if i<len(values) and values[i]==x else -1
def _excel_sheet(path,sheet,rows):
    import openpyxl
    book=openpyxl.Workbook();ws=book.active;ws.title=sheet
    for row in rows:ws.append(row)
    book.save(path);book.close();return True
MODULES.update({'gui':'tkinter','browser':'playwright.sync_api','audio':'sounddevice'})
TABLE.update({'gui':{},'browser':{},'audio':{}})
def _extra():
    out={}
    for pkg,methods in TABLE.items():
        entry={sig.split('(')[0]:fn for sig,fn in methods.items()}
        if pkg in MODULES:
            for sig,fn in GENERIC.items():
                entry[sig.split('(')[0]]=partial(fn,pkg)
        out[pkg]=entry
    return out
EXTRA=_extra()
# --- dynamic web server queue (flask/fastapi framework layer) ---
_web={'server':None,'queue':None,'pending':{}}
def web_listen(port,host='0.0.0.0'):
    import threading,queue
    from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
    from urllib.parse import urlsplit,parse_qsl
    if _web['server']:raise ValueError('Webサーバーは起動中です')
    _web['queue']=queue.Queue(256);_web['pending']={}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def _handle(self):
            import uuid
            length=int(self.headers.get('Content-Length') or 0)
            body=self.rfile.read(length) if length else b''
            parts=urlsplit(self.path)
            rid=str(uuid.uuid4())
            event=threading.Event();box={}
            _web['pending'][rid]=(event,box)
            _web['queue'].put({'id':rid,'method':self.command,'path':parts.path,
                'query':dict(parse_qsl(parts.query)),
                'headers':dict(self.headers.items()),
                'body':body.decode('utf8','replace')})
            if not event.wait(30):
                self.send_response(504);self.end_headers();return
            status,resp_body,content_type=box['status'],box['body'],box['content_type']
            raw=resp_body.encode() if isinstance(resp_body,str) else resp_body
            self.send_response(status)
            self.send_header('Content-Type',content_type)
            self.send_header('Content-Length',str(len(raw)))
            for k,v in (box.get('headers') or {}).items():self.send_header(k,str(v))
            self.end_headers();self.wfile.write(raw)
        do_GET=_handle;do_POST=_handle;do_PUT=_handle;do_PATCH=_handle;do_DELETE=_handle
    _web['server']=ThreadingHTTPServer((host,int(port)),Handler)
    threading.Thread(target=_web['server'].serve_forever,daemon=True).start()
    return True
def web_next(timeout_ms):
    import queue
    if _web['queue'] is None:raise ValueError('先に listen が必要です')
    try:return _web['queue'].get(timeout=timeout_ms/1000)
    except queue.Empty:return None
def web_respond(rid,status,body,content_type):
    entry=_web['pending'].pop(rid,None)
    if not entry:return False
    event,box=entry
    box.update({'status':int(status),'body':body,'content_type':content_type})
    event.set();return True
def web_stop():
    if _web['server']:_web['server'].shutdown();_web['server']=None
    return True
# --- telegram extras ---
def tg_inline_keyboard(rows):
    return {'inline_keyboard':[[{'text':str(b[0]),'callback_data':str(b[1])} for b in row] for row in rows]}
def tg_reply_keyboard(rows):
    return {'keyboard':[[{'text':str(b)} for b in row] for row in rows],'resize_keyboard':True}
def tg_download_file(file_id,path):
    import urllib.request as url,re
    info=tg('getFile',file_id=str(file_id))
    file_path=(info.get('result') or {}).get('file_path')
    if not file_path:raise ValueError('ファイル情報を取得できませんでした')
    token=os.environ.get('TELEGRAM_BOT_TOKEN','')
    req=url.Request('https://api.telegram.org/file/bot'+token+'/'+file_path)
    with url.urlopen(req,timeout=60) as r,open(path,'wb') as f:
        data=r.read();f.write(data)
    return len(data)
# --- pygame helpers ---
_pg={'screen':None,'clock':None}
def pg_init(width,height,title):
    import pygame
    pygame.init()
    _pg['screen']=pygame.display.set_mode((int(width),int(height)))
    pygame.display.set_caption(str(title))
    _pg['clock']=pygame.time.Clock()
    return True
def pg_poll():
    import pygame
    events=[]
    for event in pygame.event.get():
        item={'type':event.type,'quit':event.type==pygame.QUIT}
        if hasattr(event,'key'):item['key']=event.key
        if hasattr(event,'pos'):item['pos']=list(event.pos)
        if hasattr(event,'button'):item['button']=event.button
        events.append(item)
    return events
def pg_fill(r,g,b):
    _pg['screen'].fill((int(r),int(g),int(b)));return True
def pg_rect(x,y,w,h,r,g,b):
    import pygame
    pygame.draw.rect(_pg['screen'],(int(r),int(g),int(b)),(int(x),int(y),int(w),int(h)));return True
def pg_circle(x,y,radius,r,g,b):
    import pygame
    pygame.draw.circle(_pg['screen'],(int(r),int(g),int(b)),(int(x),int(y)),int(radius));return True
def pg_flip():
    import pygame
    pygame.display.flip();return True
def pg_tick(fps):
    return _pg['clock'].tick(int(fps))
def pg_key_down(name):
    import pygame
    code=getattr(pygame,'K_'+str(name).upper(),None)
    if code is None:raise ValueError('キー名が不正です')
    return bool(pygame.key.get_pressed()[code])
# --- mysql transaction (single shared connection) ---
_mysql_conn=None
def mysql_shared():
    global _mysql_conn
    import pymysql
    if _mysql_conn is None:
        _mysql_conn=pymysql.connect(host=os.getenv('MYSQL_HOST','localhost'),
            user=os.environ['MYSQL_USER'],password=os.environ['MYSQL_PASSWORD'],
            database=os.environ['MYSQL_DATABASE'],connect_timeout=10,
            cursorclass=pymysql.cursors.DictCursor,autocommit=False)
    return _mysql_conn
def mysql_tx(sql,args):
    db=mysql_shared()
    with db.cursor() as cur:
        cur.execute(sql,tuple(args))
        return list(cur.fetchmany(10000)) if cur.description else cur.rowcount
EXTRA['flask'].update({'listen':web_listen,'next_request':web_next,
 'respond':web_respond,'stop':web_stop})
EXTRA['fastapi'].update({'listen':web_listen,'next_request':web_next,
 'respond':web_respond,'stop':web_stop})
EXTRA['telegram'].update({
 'inline_keyboard':tg_inline_keyboard,'reply_keyboard':tg_reply_keyboard,
 'remove_keyboard':lambda:{'remove_keyboard':True},
 'edit_caption':lambda c,m,t:tg('editMessageCaption',chat_id=str(c),message_id=m,caption=t),
 'send_location':lambda c,a,o:tg('sendLocation',chat_id=str(c),latitude=a,longitude=o),
 'send_contact':lambda c,p,n:tg('sendContact',chat_id=str(c),phone_number=p,first_name=n),
 'restrict':lambda c,u,p:tg_api('restrictChatMember',{'chat_id':str(c),'user_id':int(u),**p}),
 'promote':lambda c,u,p:tg_api('promoteChatMember',{'chat_id':str(c),'user_id':int(u),**p}),
 'answer_inline':lambda i,r:tg('answerInlineQuery',inline_query_id=str(i),results=r),
 'get_file':lambda f:tg('getFile',file_id=str(f)),
 'download_file':tg_download_file,
 'send_message_keyboard':lambda c,t,k:tg('sendMessage',chat_id=str(c),text=t,reply_markup=k)})
EXTRA['pygame'].update({'init':pg_init,'poll':pg_poll,
 'fill':pg_fill,'draw_rect':pg_rect,
 'draw_circle':pg_circle,'flip':pg_flip,'tick':pg_tick,
 'key_down':pg_key_down})
EXTRA['mysql'].update({'begin':lambda:mysql_shared().begin() or True,
 'commit':lambda:mysql_shared().commit() or True,
 'rollback':lambda:mysql_shared().rollback() or True,
 'tx_query':mysql_tx,
 'query_one':lambda s,a:(mysql_query(s,a) or [None])[0]})
EXTRA['numpy'].update({'item':lambda h,i:convert_out(_handle_obj(h)[i]),
 'items':lambda h:convert_out(_handle_obj(h))})
EXTRA['pandas'].update({'item':lambda h,i:convert_out(_handle_obj(h).iloc[i]),
 'records':lambda h:_handle_obj(h).to_dict('records')})
# --- remaining gaps: webhook/upload, web middleware helpers, pygame text/music ---
def web_listen_tls(port,cert,key):
    import ssl
    web_listen(port)
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.load_cert_chain(cert,key)
    _web['server'].socket=ctx.wrap_socket(_web['server'].socket,server_side=True)
    return True
def web_respond_headers(rid,status,body,content_type,headers):
    entry=_web['pending'].pop(rid,None)
    if not entry:return False
    event,box=entry
    box.update({'status':int(status),'body':body,'content_type':content_type,'headers':headers})
    event.set();return True
def web_parse_multipart(body,content_type):
    import email
    from email import policy
    msg=email.message_from_string(
        'Content-Type: '+content_type+'\r\nMIME-Version: 1.0\r\n\r\n'+body,
        policy=policy.default)
    fields={};files={}
    if msg.is_multipart():
        for part in msg.iter_parts():
            name=part.get_param('name',header='content-disposition')
            filename=part.get_filename()
            payload=part.get_payload(decode=True) or b''
            if filename:
                import base64
                files[name]={'filename':filename,'base64':base64.b64encode(payload).decode()}
            else:
                fields[name]=payload.decode('utf8','replace')
    return {'fields':fields,'files':files}
def web_render(template,values):
    import html,re
    def sub(m):
        key=m.group(1).strip()
        return html.escape(str(values.get(key,'')))
    return re.sub(r'\{\{\s*([\w.]+)\s*\}\}',sub,template)
def web_sign_cookie(secret,value):
    import hashlib,hmac
    sig=hmac.new(secret.encode(),value.encode(),hashlib.sha256).hexdigest()
    return value+'.'+sig
def web_verify_cookie(secret,signed):
    import hashlib,hmac
    if '.' not in signed:return None
    value,sig=signed.rsplit('.',1)
    expect=hmac.new(secret.encode(),value.encode(),hashlib.sha256).hexdigest()
    return value if hmac.compare_digest(sig,expect) else None
def tg_upload(method,chat,field,path,caption):
    import uuid,urllib.request as req,json as _json
    token=os.environ.get('TELEGRAM_BOT_TOKEN','')
    boundary='nexa-'+uuid.uuid4().hex
    chunks=[f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{chat}\r\n'.encode()]
    if caption:
        chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="caption"\r\n\r\n{caption}\r\n'.encode())
    data=Path(path).read_bytes()
    chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{Path(path).name}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode()+data+b'\r\n')
    chunks.append(f'--{boundary}--\r\n'.encode())
    r=req.Request('https://api.telegram.org/bot'+token+'/'+method,
        data=b''.join(chunks),method='POST',
        headers={'Content-Type':'multipart/form-data; boundary='+boundary})
    with req.urlopen(r,timeout=60) as resp:
        return _json.loads(resp.read())
def pg_text(text,x,y,size,r,g,b):
    import pygame
    font=pygame.font.SysFont(None,int(size))
    surface=font.render(str(text),True,(int(r),int(g),int(b)))
    _pg['screen'].blit(surface,(int(x),int(y)));return True
def pg_music(path):
    import pygame
    pygame.mixer.init();pygame.mixer.music.load(str(path));pygame.mixer.music.play();return True
def pg_sound(path):
    import pygame
    pygame.mixer.init();pygame.mixer.Sound(str(path)).play();return True
_mysql_pool=[]
def mysql_pool_query(sql,args):
    import pymysql,queue
    if not _mysql_pool:
        for _ in range(int(os.getenv('MYSQL_POOL','4'))):
            _mysql_pool.append(pymysql.connect(host=os.getenv('MYSQL_HOST','localhost'),
                user=os.environ['MYSQL_USER'],password=os.environ['MYSQL_PASSWORD'],
                database=os.environ['MYSQL_DATABASE'],connect_timeout=10,
                cursorclass=pymysql.cursors.DictCursor,autocommit=True))
    db=_mysql_pool.pop()
    try:
        with db.cursor() as cur:
            cur.execute(sql,tuple(args))
            return list(cur.fetchmany(10000)) if cur.description else cur.rowcount
    finally:
        _mysql_pool.append(db)
for _pkg in ('flask','fastapi'):
    EXTRA[_pkg].update({'listen_tls':web_listen_tls,
     'respond_headers':web_respond_headers,'parse_multipart':web_parse_multipart,
     'render_template':web_render,'sign_cookie':web_sign_cookie,
     'verify_cookie':web_verify_cookie})
EXTRA['telegram'].update({
 'listen':web_listen,'next_request':web_next,'respond':web_respond,'stop':web_stop,
 'send_photo_file':lambda c,p,t:tg_upload('sendPhoto',c,'photo',p,t),
 'send_document_file':lambda c,p,t:tg_upload('sendDocument',c,'document',p,t),
 'send_audio_file':lambda c,p,t:tg_upload('sendAudio',c,'audio',p,t),
 'send_video_file':lambda c,p,t:tg_upload('sendVideo',c,'video',p,t)})
EXTRA['pygame'].update({'draw_text':pg_text,'play_music':pg_music,'play_sound':pg_sound,
 'stop_music':lambda:__import__('pygame').mixer.music.stop() or True})
EXTRA['mysql'].update({'pool_query':mysql_pool_query})
# --- handle operators / indexing / attribute access (language-level) ---
_BINOPS={'+':lambda a,b:a+b,'-':lambda a,b:a-b,'*':lambda a,b:a*b,'/':lambda a,b:a/b,
 '%':lambda a,b:a%b,'==':lambda a,b:a==b,'!=':lambda a,b:a!=b,'<':lambda a,b:a<b,
 '<=':lambda a,b:a<=b,'>':lambda a,b:a>b,'>=':lambda a,b:a>=b}
def _convert_keep(v,pkg):
    if type(v).__name__ in ('DataFrame','Series'):return _register(v,pkg)
    if hasattr(v,'tolist') and getattr(v,'ndim',0)>0:return _register(v,pkg)
    return convert_out(v)
def _dunder_binary(pkg,x,op,y):
    _current_pkg[0]=pkg
    return _convert_keep(_BINOPS[op](convert_in(x),convert_in(y)),pkg)
def _dunder_index(pkg,handle,key):
    _current_pkg[0]=pkg
    return _convert_keep(_handle_obj(handle)[convert_in(key)],pkg)
def _dunder_attr(pkg,handle,name):
    _current_pkg[0]=pkg
    value=getattr(_handle_obj(handle),name)
    if callable(value):return {'__method__':name,'__handle__':handle}
    return _convert_keep(value,pkg)
def _dunder_method(pkg,handle,name,args):
    _current_pkg[0]=pkg
    fn=getattr(_handle_obj(handle),name)
    converted=convert_in(args)
    # 登録系メソッドを関数なしで呼んだらデコレータ用マーカーを返す
    if name in ('command','on','event','callback','route','get','post','use','slash_command'):
        import inspect
        try:
            params=[p for p in inspect.signature(fn).parameters.values()
                    if p.kind in (p.POSITIONAL_ONLY,p.POSITIONAL_OR_KEYWORD)]
            required=sum(1 for p in params if p.default is p.empty)
        except (TypeError,ValueError):
            required=0
        if required and len(converted)==required-1:
            return {'__method__':name,'__handle__':handle,'__bound_args__':list(args)}
    try:
        return _convert_keep(fn(*converted),pkg)
    except TypeError:
        if converted and isinstance(converted[-1],dict):
            return _convert_keep(fn(*converted[:-1],**converted[-1]),pkg)
        raise
def _dunder_setindex(pkg,handle,key,value):
    _handle_obj(handle)[convert_in(key)]=convert_in(value);return True
def _dunder_len(pkg,handle):return len(_handle_obj(handle))
def _dunder_slice(pkg,handle,start,stop,step):
    _current_pkg[0]=pkg
    return _convert_keep(_handle_obj(handle)[slice(start,stop,step)],pkg)
for _pkg in MODULES:
    if _pkg in EXTRA:
        EXTRA[_pkg].update({
         '__binary__':partial(_dunder_binary,_pkg),'__index__':partial(_dunder_index,_pkg),
         '__attr__':partial(_dunder_attr,_pkg),'__method__':partial(_dunder_method,_pkg),
         '__setindex__':partial(_dunder_setindex,_pkg),'__len__':partial(_dunder_len,_pkg),
         '__slice__':partial(_dunder_slice,_pkg)})
# --- Python風オブジェクト: telegram.Bot / flask.Flask / fastapi.FastAPI ---
class _TgCtx:
    def __init__(self,update,args):
        self.update=update;self.args=args
        msg=update.get('message') or update.get('callback_query',{}).get('message') or {}
        self.chat_id=str((msg.get('chat') or {}).get('id',''))
        self.text=msg.get('text','')
        self.from_id=str(((update.get('message') or {}).get('from') or {}).get('id',''))
    def reply(self,text):
        return tg('sendMessage',chat_id=self.chat_id,text=str(text),
                  reply_to_message_id=(self.update.get('message') or {}).get('message_id'))
    def send(self,text):
        return tg('sendMessage',chat_id=self.chat_id,text=str(text))
class _TgBot:
    def __init__(self):
        self.commands={};self.handlers={};self.callbacks={}
    def command(self,name,fn):
        self.commands[name.lstrip('/')]=fn;return True
    def on(self,name,fn):
        self.handlers[name]=fn;return True
    def event(self,name,fn):
        self.handlers[name]=fn;return True
    def callback(self,data,fn):
        self.callbacks[data]=fn;return True
    def _dispatch(self,update):
        if 'callback_query' in update:
            data=update['callback_query'].get('data','')
            fn=self.callbacks.get(data) or self.handlers.get('callback')
            if fn:fn(_register(_TgCtx(update,[]),'telegram'))
            tg('answerCallbackQuery',callback_query_id=update['callback_query']['id'])
            return
        msg=update.get('message') or {}
        text=msg.get('text','')
        if text.startswith('/'):
            parts=text[1:].split()
            if parts and parts[0].split('@')[0] in self.commands:
                self.commands[parts[0].split('@')[0]](_register(_TgCtx(update,parts[1:]),'telegram'))
                return
        fn=self.handlers.get('message') or self.handlers.get('on_message')
        if fn:fn(_register(_TgCtx(update,[]),'telegram'))
    def run_polling(self):
        offset=0
        while True:
            result=tg('getUpdates',offset=offset,timeout=30)
            for update in result.get('result',[]):
                offset=update['update_id']+1
                try:self._dispatch(update)
                except Exception as exc:print('handler error:',exc,flush=True)
    def run(self):
        return self.run_polling()
def _tg_bot():
    return _register(_TgBot(),'telegram')
class _WebReq:
    def __init__(self,event,params):
        self.method=event['method'];self.path=event['path'];self.query=event['query']
        self.headers=event['headers'];self.body=event['body'];self.params=params
    def json(self):
        return json.loads(self.body) if self.body else {}
class _WebApp:
    def __init__(self,name='app'):
        self.name=name;self.routes=[];self.middlewares=[]
    def route(self,path,fn):
        self.routes.append((None,path,fn));return True
    def get(self,path,fn):
        self.routes.append(('GET',path,fn));return True
    def post(self,path,fn):
        self.routes.append(('POST',path,fn));return True
    def use(self,fn):
        self.middlewares.append(fn);return True
    def _match(self,pattern,path):
        pp=pattern.strip('/').split('/') if pattern.strip('/') else []
        ap=path.strip('/').split('/') if path.strip('/') else []
        if len(pp)!=len(ap):return None
        params={}
        for want,got in zip(pp,ap):
            if want.startswith('<') and want.endswith('>'):
                params[want[1:-1]]=got
            elif want!=got:
                return None
        return params
    def run(self,*args):
        # app.run(8000) / app.run("127.0.0.1",8000)
        if len(args)>=2:web_listen(int(args[1]),str(args[0]))
        else:web_listen(int(args[0]) if args else 8000)
        while True:
            event=web_next(1000)
            if event is None:continue
            status,body,ctype=404,'not found','text/plain'
            for verb,pattern,fn in self.routes:
                if verb and verb!=event['method']:continue
                params=self._match(pattern,event['path'])
                if params is None:continue
                try:
                    result=fn(_register(_WebReq(event,params),'flask'))
                    if isinstance(result,dict) and 'status' in result and 'body' in result:
                        status,body=result['status'],result['body']
                        ctype=result.get('content_type','text/plain')
                    elif isinstance(result,(dict,list)):
                        status,body,ctype=200,json.dumps(result,ensure_ascii=False),'application/json'
                    else:
                        status,body,ctype=200,str(result),'text/html'
                except Exception as exc:
                    status,body,ctype=500,str(exc),'text/plain'
                break
            web_respond(event['id'],status,body,ctype)
def _flask_app(name):
    return _register(_WebApp(name),'flask')
def _fastapi_app():
    return _register(_WebApp('app'),'fastapi')
EXTRA['telegram'].update({'Bot':_tg_bot,
 '__method__':partial(_dunder_method,'telegram'),'__attr__':partial(_dunder_attr,'telegram')})
EXTRA['flask'].update({'Flask':_flask_app})
EXTRA['fastapi'].update({'FastAPI':_fastapi_app})

# --- Python standard library: every public module via the generic bridge ---
# Bridge: call/attr/new/method/prop/dispose/functions + handle operators.
# Frequently used modules also get thin convenience wrappers below.
# pickle: only load data from trusted sources (arbitrary code execution risk).
def _sl_b64(raw):
    import base64;return base64.b64encode(raw).decode()
def _sl_unb64(text):
    import base64;return base64.b64decode(text)
def _sl_argparse(spec,argv):
    import argparse
    parser=argparse.ArgumentParser()
    for name,opts in spec.items():
        opts=opts or {}
        if name.startswith('-'):
            kw={}
            if opts.get('action'):kw['action']=opts['action']
            if 'default' in opts:kw['default']=opts['default']
            if opts.get('type')=='int':kw['type']=int
            elif opts.get('type')=='float':kw['type']=float
            if opts.get('help'):kw['help']=opts['help']
            parser.add_argument(name,**kw)
        else:
            parser.add_argument(name,nargs=opts.get('nargs'))
    return vars(parser.parse_args(list(argv)))
def _sl_tar_names(path):
    import tarfile
    with tarfile.open(path) as t:return t.getnames()
def _sl_tar_extract(path,dest):
    import tarfile
    with tarfile.open(path) as t:t.extractall(dest,filter='data')
    return True
def _sl_tar_create(path,sources):
    import tarfile,os
    with tarfile.open(path,'w:gz') as t:
        for src in sources:t.add(src,arcname=os.path.basename(str(src)))
    return True
def _sl_email_make(sender,recipient,subject,body):
    from email.message import EmailMessage
    msg=EmailMessage();msg['From']=sender;msg['To']=recipient;msg['Subject']=subject
    msg.set_content(body);return str(msg)
def _sl_email_parse(text):
    import email
    from email import policy
    msg=email.message_from_string(text,policy=policy.default)
    body=''
    if msg.is_multipart():
        part=msg.get_body(preferencelist=('plain',))
        body=part.get_content() if part else ''
    else:
        try:body=msg.get_content()
        except Exception:body=str(msg.get_payload())
    return {'from':str(msg.get('From','')),'to':str(msg.get('To','')),
            'subject':str(msg.get('Subject','')),'body':body}
def _sl_smtp_send(host,port,sender,recipient,subject,body):
    import smtplib
    from email.message import EmailMessage
    msg=EmailMessage();msg['From']=sender;msg['To']=recipient;msg['Subject']=subject
    msg.set_content(body)
    with smtplib.SMTP(host,int(port),timeout=30) as server:
        server.send_message(msg)
    return True
def _sl_thread_spawn(fn):
    import threading
    thread=threading.Thread(target=fn,daemon=True);thread.start()
    return _register(thread,'threading')
def _sl_queue_new():
    import queue
    return _register(queue.Queue(),'queue')
def _sl_unittest_check(name,condition):
    return {'name':name,'ok':bool(condition)}
def _sl_unittest_summary(results):
    passed=sum(1 for r in results if r.get('ok'))
    return {'total':len(results),'passed':passed,'failed':len(results)-passed,
            'failures':[r.get('name') for r in results if not r.get('ok')]}
def _sl_ssl_info(host,port):
    import ssl,socket
    ctx=ssl.create_default_context()
    with socket.create_connection((host,int(port)),timeout=15) as sock:
        with ctx.wrap_socket(sock,server_hostname=host) as tls:
            cert=tls.getpeercert()
            return {'version':tls.version(),'cipher':tls.cipher()[0],
                    'subject':str(cert.get('subject')),'not_after':cert.get('notAfter')}
def _sl_socket_exchange(host,port,text):
    import socket
    with socket.create_connection((host,int(port)),timeout=15) as sock:
        sock.sendall(text.encode());return sock.recv(65536).decode('utf8','replace')
def _sl_path_read(path):
    from pathlib import Path
    return Path(path).read_text()
def _sl_path_write(path,text):
    from pathlib import Path
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);return True
def _sl_path_list(path):
    from pathlib import Path
    return sorted(str(p) for p in Path(path).iterdir())
def _sl_datetime_now():
    import datetime
    return datetime.datetime.now().isoformat()
def _sl_datetime_today():
    import datetime
    return datetime.date.today().isoformat()
def _sl_datetime_parse(text):
    import datetime
    return datetime.datetime.fromisoformat(text).isoformat()
def _sl_functools_reduce(fn,values,initial):
    import functools
    return functools.reduce(fn,list(values),initial)
def _sl_copy_deep(value):
    import copy
    return copy.deepcopy(convert_in(value))
def _sl_pprint_format(value):
    import pprint
    return pprint.pformat(convert_in(value))
def _sl_array_create(typecode,values):
    import array
    return _register(array.array(typecode,list(values)),'array')
def _sl_struct_pack(fmt,values):
    import struct
    return _sl_b64(struct.pack(fmt,*values))
def _sl_struct_unpack(fmt,data):
    import struct
    return list(struct.unpack(fmt,_sl_unb64(data)))
def _sl_codecs_encode(text,encoding):
    import codecs
    return _sl_b64(codecs.encode(text,encoding))
def _sl_codecs_decode(data,encoding):
    import codecs
    return codecs.decode(_sl_unb64(data),encoding)
def _sl_locale_info():
    import locale
    return {'locale':str(locale.getlocale()),'encoding':locale.getpreferredencoding(False)}
def _sl_gettext_translate(text):
    import gettext
    return gettext.gettext(text)
def _sl_signal_names():
    import signal
    return sorted(n for n in dir(signal) if n.startswith('SIG') and not n.startswith('SIG_'))
def _sl_concurrent_submit(fn):
    from concurrent.futures import ThreadPoolExecutor
    pool=ThreadPoolExecutor(max_workers=4)
    return _register(pool.submit(fn),'concurrent_futures')
def _sl_asyncio_sleep(seconds):
    import asyncio
    asyncio.run(asyncio.sleep(float(seconds)));return True
def _sl_http_get(host,path):
    import http.client
    conn=http.client.HTTPSConnection(host,timeout=15)
    conn.request('GET',path);res=conn.getresponse()
    body=res.read().decode('utf8','replace');conn.close()
    return {'status':res.status,'body':body}
def _sl_urllib_get(url):
    import urllib.request
    with urllib.request.urlopen(url,timeout=15) as res:
        return res.read().decode('utf8','replace')
def _sl_platform_info():
    import platform,sys
    return {'system':platform.system(),'release':platform.release(),
            'machine':platform.machine(),'python':sys.version.split()[0]}
def _sl_sysconfig_paths():
    import sysconfig
    return sysconfig.get_paths()
def _sl_venv_create(path):
    import venv
    venv.create(path,with_pip=True);return True
def _sl_pkgutil_modules():
    import pkgutil,sys
    return sorted({m.name for m in pkgutil.iter_modules()} | set(sys.stdlib_module_names))
def _sl_importlib_import(name):
    return _register(importlib.import_module(name),'importlib')
def _sl_ast_dump(source):
    import ast
    return ast.dump(ast.parse(source),indent=2)
def _sl_dis_text(source):
    import dis,io,contextlib
    out=io.StringIO()
    with contextlib.redirect_stdout(out):dis.dis(compile(source,'<nexa>','exec'))
    return out.getvalue()
def _sl_tokenize_text(source):
    import tokenize,io
    return [[tokenize.tok_name[t.type],t.string] for t in
            tokenize.generate_tokens(io.StringIO(source).readline)]
def _sl_keyword_list():
    import keyword
    return list(keyword.kwlist)
def _sl_compileall_dir(path):
    import compileall
    return bool(compileall.compile_dir(path,quiet=1))
def _sl_py_compile_file(path):
    import py_compile
    return py_compile.compile(path)
def _sl_linecache_get(path,line):
    import linecache
    return linecache.getline(path,int(line))
def _sl_doctest_run(text):
    import doctest
    result=doctest.testmod.__self__ if False else None
    parser=doctest.DocTestParser()
    test=parser.get_doctest(text,{},'nexa','<nexa>',0)
    runner=doctest.DocTestRunner(verbose=False)
    runner.run(test)
    return {'attempted':runner.tries,'failed':runner.failures}
def _sl_profile_run(fn):
    import cProfile,io,pstats
    profiler=cProfile.Profile();profiler.enable();result=fn();profiler.disable()
    out=io.StringIO();pstats.Stats(profiler,stream=out).sort_stats('cumulative').print_stats(10)
    return {'result':convert_out(result),'stats':out.getvalue()}
def _sl_timeit_run(fn,number):
    import timeit
    return timeit.timeit(fn,number=int(number))
def _sl_tracemalloc_top(limit):
    import tracemalloc
    if not tracemalloc.is_tracing():tracemalloc.start()
    snapshot=tracemalloc.take_snapshot()
    return [str(s) for s in snapshot.statistics('lineno')[:int(limit)]]
def _sl_gc_collect():
    import gc
    return gc.collect()
def _sl_atexit_register(fn):
    import atexit
    atexit.register(fn);return True
def _sl_os_info():
    return {'cwd':os.getcwd(),'pid':os.getpid(),'environ_keys':sorted(os.environ)}
def _sl_io_string(text):
    import io
    return _register(io.StringIO(text),'io')
def _sl_tempfile_write(text):
    import tempfile
    fd,path=tempfile.mkstemp(prefix='nexa-')
    with os.fdopen(fd,'w') as f:f.write(text)
    return path
def _sl_shutil_disk(path):
    import shutil
    usage=shutil.disk_usage(path)
    return {'total':usage.total,'used':usage.used,'free':usage.free}
def _sl_filecmp_compare(a,b):
    import filecmp
    return filecmp.cmp(a,b,shallow=False)
def _sl_stat_info(path):
    import stat
    info=os.stat(path)
    return {'mode':stat.filemode(info.st_mode),'size':info.st_size,'mtime':info.st_mtime}
def _sl_errno_lookup(code):
    import errno
    return errno.errorcode.get(int(code),'')
def _sl_ctypes_sizeof(name):
    import ctypes
    return ctypes.sizeof(getattr(ctypes,name))
def _sl_dbm_put(path,key,value):
    import dbm
    with dbm.open(path,'c') as db:db[key]=value
    return True
def _sl_dbm_get(path,key):
    import dbm
    with dbm.open(path,'r') as db:
        value=db.get(key)
    return value.decode() if isinstance(value,bytes) else value
def _sl_marshal_dumps(value):
    import marshal
    return _sl_b64(marshal.dumps(convert_in(value)))
def _sl_marshal_loads(data):
    import marshal
    return convert_out(marshal.loads(_sl_unb64(data)))
def _sl_plist_dumps(value):
    import plistlib
    return _sl_b64(plistlib.dumps(convert_in(value)))
def _sl_plist_loads(data):
    import plistlib
    return convert_out(plistlib.loads(_sl_unb64(data)))
def _sl_netrc_hosts(path):
    import netrc
    return sorted(netrc.netrc(path).hosts)
def _sl_xmlrpc_call(url,method,args):
    import xmlrpc.client
    proxy=xmlrpc.client.ServerProxy(url)
    return convert_out(getattr(proxy,method)(*args))
def _sl_wave_info(path):
    import wave
    with wave.open(path,'rb') as w:
        return {'channels':w.getnchannels(),'framerate':w.getframerate(),
                'frames':w.getnframes(),'sampwidth':w.getsampwidth()}
def _sl_binascii_hex(text):
    import binascii
    return binascii.hexlify(text.encode()).decode()
def _sl_quopri_encode(text):
    import quopri,io
    out=io.BytesIO();quopri.encode(io.BytesIO(text.encode()),out);return out.getvalue().decode()
def _sl_quopri_decode(text):
    import quopri,io
    out=io.BytesIO();quopri.decode(io.BytesIO(text.encode()),out);return out.getvalue().decode()
def _sl_pickle_dumps(value):
    # 信頼できるデータにだけ使うこと。loadsは任意コード実行の危険がある。
    import pickle
    return _sl_b64(pickle.dumps(convert_in(value)))
def _sl_pickle_loads(data):
    import pickle
    return convert_out(pickle.loads(_sl_unb64(data)))
def _sl_zipapp_create(source,target):
    import zipapp
    zipapp.create_archive(source,target);return True
def _sl_ensurepip_version():
    import ensurepip
    return ensurepip.version()
def _sl_pydoc_render(name):
    import pydoc
    return pydoc.render_doc(name)
def _sl_warnings_warn(message):
    import warnings
    warnings.warn(str(message));return True
def _sl_traceback_format():
    import traceback,sys
    return ''.join(traceback.format_exception(*sys.exc_info()))
def _sl_enum_names(module_name,class_name):
    mod=importlib.import_module(module_name)
    return [member.name for member in getattr(mod,class_name)]
def _sl_typing_names():
    import typing
    return sorted(n for n in dir(typing) if not n.startswith('_'))
def _sl_dataclass_fields(module_name,class_name):
    import dataclasses
    cls=getattr(importlib.import_module(module_name),class_name)
    return [f.name for f in dataclasses.fields(cls)]
def _sl_contextlib_suppress(fn):
    import contextlib
    with contextlib.suppress(Exception):return convert_out(fn())
    return None
def _sl_operator_apply(name,a,b):
    import operator
    return convert_out(getattr(operator,name)(convert_in(a),convert_in(b)))
def _sl_string_constants():
    import string
    return {'ascii_letters':string.ascii_letters,'digits':string.digits,
            'punctuation':string.punctuation,'whitespace':string.whitespace}
def _sl_zoneinfo_now(name):
    import datetime,zoneinfo
    return datetime.datetime.now(zoneinfo.ZoneInfo(name)).isoformat()
def _sl_zlib_compress(text):
    import zlib
    return _sl_b64(zlib.compress(text.encode()))
def _sl_zlib_decompress(data):
    import zlib
    return zlib.decompress(_sl_unb64(data)).decode()
def _sl_bz2_compress(text):
    import bz2
    return _sl_b64(bz2.compress(text.encode()))
def _sl_lzma_compress(text):
    import lzma
    return _sl_b64(lzma.compress(text.encode()))
def _sl_hashlib_digest(name,text):
    import hashlib
    return hashlib.new(name,text.encode()).hexdigest()
def _sl_hmac_digest(name,key,text):
    import hmac,hashlib
    return hmac.new(key.encode(),text.encode(),getattr(hashlib,name)).hexdigest()
def _sl_re_findall(pattern,text):
    import re
    return re.findall(pattern,text)
def _sl_sys_info():
    import sys
    return {'version':sys.version,'platform':sys.platform,'executable':sys.executable,
            'argv':list(sys.argv),'path':list(sys.path)}
def _sl_subprocess_run(argv):
    import subprocess
    done=subprocess.run(list(argv),capture_output=True,text=True,timeout=120)
    return {'code':done.returncode,'stdout':done.stdout,'stderr':done.stderr}
def _sl_sqlite_query(path,sql,args):
    import sqlite3
    with sqlite3.connect(path) as db:
        rows=db.execute(sql,list(args)).fetchall()
    return [list(row) for row in rows]
def _sl_urllib_parse(url):
    import urllib.parse
    parts=urllib.parse.urlparse(url)
    return {'scheme':parts.scheme,'netloc':parts.netloc,'path':parts.path,
            'query':dict(urllib.parse.parse_qsl(parts.query))}
def _sl_webbrowser_open(url):
    import webbrowser
    return bool(webbrowser.open(url))
STDLIB={
 'abc':'abc','argparse':'argparse','array':'array','ast':'ast','asyncio':'asyncio',
 'atexit':'atexit','bdb':'bdb','binascii':'binascii','builtins':'builtins','bz2':'bz2',
 'cProfile':'cProfile','cmath':'cmath','cmd':'cmd','code':'code','codecs':'codecs',
 'codeop':'codeop','colorsys':'colorsys','compileall':'compileall','concurrent':'concurrent',
 'concurrent_futures':'concurrent.futures','configparser':'configparser',
 'contextlib':'contextlib','contextvars':'contextvars','copy':'copy','copyreg':'copyreg',
 'ctypes':'ctypes','curses':'curses','dataclasses':'dataclasses','datetime':'datetime',
 'dbm':'dbm','difflib':'difflib','dis':'dis','doctest':'doctest','email':'email',
 'encodings':'encodings','ensurepip':'ensurepip','enum':'enum','errno':'errno',
 'faulthandler':'faulthandler','fcntl':'fcntl','filecmp':'filecmp','fileinput':'fileinput',
 'ftplib':'ftplib','functools':'functools','gc':'gc','getopt':'getopt','getpass':'getpass',
 'gettext':'gettext','graphlib':'graphlib','grp':'grp','hashlib':'hashlib','heapq':'heapq',
 'hmac':'hmac','http_client':'http.client','http_cookiejar':'http.cookiejar',
 'http_cookies':'http.cookies','http_server':'http.server','imaplib':'imaplib',
 'importlib':'importlib','inspect':'inspect','io':'io','keyword':'keyword',
 'linecache':'linecache','locale':'locale','logging_config':'logging.config',
 'logging_handlers':'logging.handlers','lzma':'lzma','mailbox':'mailbox','marshal':'marshal',
 'mimetypes':'mimetypes','mmap':'mmap','modulefinder':'modulefinder',
 'multiprocessing':'multiprocessing','netrc':'netrc','numbers':'numbers','opcode':'opcode',
 'operator':'operator','optparse':'optparse','os':'os','ossaudiodev':'ossaudiodev',
 'pathlib':'pathlib','pdb':'pdb','pickle':'pickle','pickletools':'pickletools',
 'pkgutil':'pkgutil','platform':'platform','plistlib':'plistlib','poplib':'poplib',
 'pprint':'pprint','profile':'profile','pstats':'pstats','pty':'pty','pwd':'pwd',
 'py_compile':'py_compile','pyclbr':'pyclbr','pydoc':'pydoc','queue':'queue',
 'quopri':'quopri','readline':'readline','re':'re','reprlib':'reprlib','resource':'resource',
 'rlcompleter':'rlcompleter','runpy':'runpy','sched':'sched','select':'select',
 'selectors':'selectors','shelve':'shelve','shutil':'shutil','signal':'signal',
 'smtplib':'smtplib','socket':'socket','socketserver':'socketserver','sqlite3':'sqlite3',
 'ssl':'ssl','stat':'stat','statistics':'statistics','string':'string',
 'stringprep':'stringprep','struct':'struct','subprocess':'subprocess','symtable':'symtable',
 'sys':'sys','sysconfig':'sysconfig','syslog':'syslog','tabnanny':'tabnanny',
 'tarfile':'tarfile','tempfile':'tempfile','termios':'termios','threading':'threading',
 'timeit':'timeit','tkinter':'tkinter','token':'token','tokenize':'tokenize',
 'tomllib':'tomllib','trace':'trace','traceback':'traceback','tracemalloc':'tracemalloc',
 'tty':'tty','turtle':'turtle','types':'types','typing':'typing','unicodedata':'unicodedata',
 'unittest':'unittest','urllib':'urllib','urllib_error':'urllib.error',
 'urllib_parse':'urllib.parse','urllib_request':'urllib.request',
 'urllib_robotparser':'urllib.robotparser','venv':'venv','warnings':'warnings','wave':'wave',
 'weakref':'weakref','webbrowser':'webbrowser','wsgiref':'wsgiref.simple_server','xml_dom':'xml.dom',
 'xml_etree':'xml.etree.ElementTree','xml_sax':'xml.sax','xmlrpc':'xmlrpc.client','xmlrpc_server':'xmlrpc.server','zipapp':'zipapp',
 'zipfile':'zipfile','zipimport':'zipimport','zlib':'zlib','zoneinfo':'zoneinfo'}
STDLIB_WRAPPERS={
 'argparse':{'parse(spec,argv)':_sl_argparse},
 'tarfile':{'names(path)':_sl_tar_names,'extract(path,dest)':_sl_tar_extract,
            'create(path,sources)':_sl_tar_create},
 'email':{'make(sender,recipient,subject,body)':_sl_email_make,'parse(text)':_sl_email_parse},
 'smtplib':{'send(host,port,sender,recipient,subject,body)':_sl_smtp_send},
 'threading':{'spawn(callback)':_sl_thread_spawn},
 'queue':{'new_queue()':_sl_queue_new},
 'unittest':{'check(name,condition)':_sl_unittest_check,'summary(results)':_sl_unittest_summary},
 'ssl':{'cert_info(host,port)':_sl_ssl_info},
 'socket':{'exchange(host,port,text)':_sl_socket_exchange},
 'pathlib':{'read_text(path)':_sl_path_read,'write_text(path,text)':_sl_path_write,
            'list_dir(path)':_sl_path_list},
 'datetime':{'now()':_sl_datetime_now,'today()':_sl_datetime_today,'parse(text)':_sl_datetime_parse},
 'functools':{'reduce(callback,values,initial)':_sl_functools_reduce},
 'copy':{'deep(value)':_sl_copy_deep},
 'pprint':{'format(value)':_sl_pprint_format},
 'array':{'create(typecode,values)':_sl_array_create},
 'struct':{'pack(fmt,values)':_sl_struct_pack,'unpack(fmt,data)':_sl_struct_unpack},
 'codecs':{'encode(text,encoding)':_sl_codecs_encode,'decode(data,encoding)':_sl_codecs_decode},
 'locale':{'info()':_sl_locale_info},
 'gettext':{'translate(text)':_sl_gettext_translate},
 'signal':{'names()':_sl_signal_names},
 'concurrent_futures':{'submit(callback)':_sl_concurrent_submit},
 'asyncio':{'sleep(seconds)':_sl_asyncio_sleep},
 'http_client':{'get(host,path)':_sl_http_get},
 'urllib_request':{'get_text(url)':_sl_urllib_get},
 'platform':{'info()':_sl_platform_info},
 'sysconfig':{'paths()':_sl_sysconfig_paths},
 'venv':{'create(path)':_sl_venv_create},
 'pkgutil':{'modules()':_sl_pkgutil_modules},
 'importlib':{'import_module(name)':_sl_importlib_import},
 'ast':{'dump(source)':_sl_ast_dump},
 'dis':{'text(source)':_sl_dis_text},
 'tokenize':{'tokens(source)':_sl_tokenize_text},
 'keyword':{'list()':_sl_keyword_list},
 'compileall':{'compile_dir(path)':_sl_compileall_dir},
 'py_compile':{'compile_file(path)':_sl_py_compile_file},
 'linecache':{'get_line(path,line)':_sl_linecache_get},
 'doctest':{'run_text(text)':_sl_doctest_run},
 'cProfile':{'run_fn(callback)':_sl_profile_run},
 'profile':{'run_fn(callback)':_sl_profile_run},
 'timeit':{'run_fn(callback,number)':_sl_timeit_run},
 'tracemalloc':{'top(limit)':_sl_tracemalloc_top},
 'gc':{'collect_now()':_sl_gc_collect},
 'atexit':{'register(callback)':_sl_atexit_register},
 'os':{'info()':_sl_os_info},
 'io':{'string_io(text)':_sl_io_string},
 'tempfile':{'write_temp(text)':_sl_tempfile_write},
 'shutil':{'disk(path)':_sl_shutil_disk},
 'filecmp':{'compare(a,b)':_sl_filecmp_compare},
 'stat':{'info(path)':_sl_stat_info},
 'errno':{'lookup(code)':_sl_errno_lookup},
 'ctypes':{'sizeof(name)':_sl_ctypes_sizeof},
 'dbm':{'put(path,key,value)':_sl_dbm_put,'get(path,key)':_sl_dbm_get},
 'marshal':{'dumps(value)':_sl_marshal_dumps,'loads(data)':_sl_marshal_loads},
 'plistlib':{'dumps(value)':_sl_plist_dumps,'loads(data)':_sl_plist_loads},
 'netrc':{'hosts(path)':_sl_netrc_hosts},
 'xmlrpc':{'call_method(url,method,args)':_sl_xmlrpc_call},
 'wave':{'info(path)':_sl_wave_info},
 'binascii':{'hexlify_text(text)':_sl_binascii_hex},
 'quopri':{'encode(text)':_sl_quopri_encode,'decode(text)':_sl_quopri_decode},
 'pickle':{'dumps(value)':_sl_pickle_dumps,'loads(data)':_sl_pickle_loads},
 'zipapp':{'create(source,target)':_sl_zipapp_create},
 'ensurepip':{'version()':_sl_ensurepip_version},
 'pydoc':{'render(name)':_sl_pydoc_render},
 'warnings':{'warn(message)':_sl_warnings_warn},
 'traceback':{'format_current()':_sl_traceback_format},
 'enum':{'names(module_name,class_name)':_sl_enum_names},
 'typing':{'names()':_sl_typing_names},
 'dataclasses':{'fields_of(module_name,class_name)':_sl_dataclass_fields},
 'contextlib':{'suppress(callback)':_sl_contextlib_suppress},
 'operator':{'apply(name,a,b)':_sl_operator_apply},
 'string':{'constants()':_sl_string_constants},
 'zoneinfo':{'now(name)':_sl_zoneinfo_now},
 'zlib':{'compress_text(text)':_sl_zlib_compress,'decompress_text(data)':_sl_zlib_decompress},
 'bz2':{'compress_text(text)':_sl_bz2_compress},
 'lzma':{'compress_text(text)':_sl_lzma_compress},
 'hashlib':{'digest(name,text)':_sl_hashlib_digest},
 'hmac':{'digest(name,key,text)':_sl_hmac_digest},
 're':{'findall(pattern,text)':_sl_re_findall},
 'sys':{'info()':_sl_sys_info},
 'subprocess':{'run_argv(argv)':_sl_subprocess_run},
 'sqlite3':{'query(path,sql,args)':_sl_sqlite_query},
 'urllib_parse':{'parse(url)':_sl_urllib_parse},
 'webbrowser':{'open_url(url)':_sl_webbrowser_open},
}
for _pkg,_module in STDLIB.items():
    MODULES[_pkg]=_module
    _wrappers=STDLIB_WRAPPERS.get(_pkg,{})
    TABLE[_pkg]=dict(_wrappers)
    _entry={sig.split('(')[0]:fn for sig,fn in _wrappers.items()}
    for _sig,_fn in GENERIC.items():
        _entry[_sig.split('(')[0]]=partial(_fn,_pkg)
    _entry.update({'__binary__':partial(_dunder_binary,_pkg),
     '__index__':partial(_dunder_index,_pkg),'__attr__':partial(_dunder_attr,_pkg),
     '__method__':partial(_dunder_method,_pkg),'__setindex__':partial(_dunder_setindex,_pkg),
     '__len__':partial(_dunder_len,_pkg),'__slice__':partial(_dunder_slice,_pkg)})
    EXTRA[_pkg]=_entry


if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    docs=['# 追加ライブラリ','','引数は位置順です。追加のPython依存が必要なものは nexa extras パッケージ名 でインストールできます。','',
          'telegram 以外は汎用ブリッジを持ちます。call(name,args,kwargs) は本家モジュールの任意の関数、',
          'attr(name) は定数、new(name,args,kwargs) はクラス生成、method(handle,name,args,kwargs) と',
          'prop(handle,name) は生成したオブジェクトの操作、dispose(handle) は解放、functions() は公開名一覧です。',
          '例: numpy.call("linalg.norm", [[3,4]], {}) / pillow.call("open", ["a.png"], {}) の戻り値ハンドルに method で resize して save。',
          'Flask/FastAPI は new_app / route / run_app のフレームワーク層で動的ルートが書けます。telegram は new_bot / command / run_polling のBot層があります。','']
    opts=json.loads((root/'tools/extras.json').read_text())
    import inspect
    versions={'mysql':'1.3.0','numpy':'1.2.0','pandas':'1.2.0','pygame':'1.3.0','telegram':'1.3.0','flask':'1.3.0','fastapi':'1.3.0'}
    frameworks={'telegram':'framework_telegram.nx','flask':'framework_web.nx','fastapi':'framework_web.nx'}
    for name,methods in TABLE.items():
        version=versions.get(name,'1.0.0' if name in STDLIB else '1.1.0')
        d=root/'registry'/name/version;d.mkdir(parents=True,exist_ok=True)
        (d/'nexa.json').write_text(json.dumps(dict(name=name,version=version,dependencies={'json':'^1.0.0','fs':'^1.0.0'} if name in ('flask','fastapi') else {'json':'^1.0.0'} if name=='telegram' else {}))+'\n')
        lines=[];docs.append('## '+name+(' （追加導入）' if name in opts else '')+'\n')
        sigs=list(methods)+(list(GENERIC) if name in MODULES else [])
        known={sig.split('(')[0] for sig in sigs}
        for key,fn in EXTRA[name].items():
            if key in known or key.startswith('__'):continue
            params=','.join(k for k,v in inspect.signature(fn).parameters.items() if v.default is inspect.Parameter.empty and v.kind in (v.POSITIONAL_ONLY,v.POSITIONAL_OR_KEYWORD))
            sigs.append(f'{key}({params})')
        for sig in sigs:
            key,params=sig[:-1].split('(',1)
            lines.append(f'fn {sig} => __host("{name}.{key}", [{params}])')
            docs.append('- `'+name+'.'+sig+'`')
        text='\n'.join(lines)+'\n'
        if name in frameworks:
            framework=(root/'tools'/frameworks[name]).read_text()
            if framework.startswith('import '):
                first,rest=framework.split('\n',1)
                text=first+'\n'+text+rest
            else:
                text+=framework
            docs.append('- フレームワーク層は LIBRARIES.md を参照')
        (d/'main.nx').write_text(text)
        docs.append('')
    (root/'EXTRA.md').write_text('\n'.join(docs))
    print(len(TABLE),sum(len(v) for v in EXTRA.values()))
