# 追加ライブラリ

引数は位置順です。追加のPython依存が必要なものは nexa extras パッケージ名 でインストールできます。

telegram 以外は汎用ブリッジを持ちます。call(name,args,kwargs) は本家モジュールの任意の関数、
attr(name) は定数、new(name,args,kwargs) はクラス生成、method(handle,name,args,kwargs) と
prop(handle,name) は生成したオブジェクトの操作、dispose(handle) は解放、functions() は公開名一覧です。
例: numpy.call("linalg.norm", [[3,4]], {}) / pillow.call("open", ["a.png"], {}) の戻り値ハンドルに method で resize して save。
Flask/FastAPI は new_app / route / run_app のフレームワーク層で動的ルートが書けます。telegram は new_bot / command / run_polling のBot層があります。

## stats

- `stats.mean(values)`
- `stats.median(values)`
- `stats.stdev(values)`
- `stats.mode(values)`
- `stats.multimode(values)`
- `stats.variance(values)`
- `stats.pvariance(values)`
- `stats.pstdev(values)`
- `stats.fmean(values)`
- `stats.harmonic_mean(values)`
- `stats.geometric_mean(values)`
- `stats.quantiles(values,n)`
- `stats.median_low(values)`
- `stats.median_high(values)`
- `stats.call(name,args,kwargs)`
- `stats.attr(name)`
- `stats.new(name,args,kwargs)`
- `stats.method(handle,name,args,kwargs)`
- `stats.prop(handle,name)`
- `stats.dispose(handle)`
- `stats.functions()`

## decimal

- `decimal.add(a,b)`
- `decimal.mul(a,b)`
- `decimal.sub(a,b)`
- `decimal.div(a,b)`
- `decimal.compare(a,b)`
- `decimal.quantize(a,exp)`
- `decimal.sqrt(a)`
- `decimal.neg(a)`
- `decimal.abs(a)`
- `decimal.to_float(a)`
- `decimal.call(name,args,kwargs)`
- `decimal.attr(name)`
- `decimal.new(name,args,kwargs)`
- `decimal.method(handle,name,args,kwargs)`
- `decimal.prop(handle,name)`
- `decimal.dispose(handle)`
- `decimal.functions()`

## fractions

- `fractions.reduce(a,b)`
- `fractions.add(a,b,c,d)`
- `fractions.sub(a,b,c,d)`
- `fractions.mul(a,b,c,d)`
- `fractions.div(a,b,c,d)`
- `fractions.parts(a,b)`
- `fractions.limit_denominator(a,b,max_denominator)`
- `fractions.to_float(a,b)`
- `fractions.call(name,args,kwargs)`
- `fractions.attr(name)`
- `fractions.new(name,args,kwargs)`
- `fractions.method(handle,name,args,kwargs)`
- `fractions.prop(handle,name)`
- `fractions.dispose(handle)`
- `fractions.functions()`

## geometry

- `geometry.distance(a,b)`
- `geometry.hypot(x,y)`
- `geometry.circle_area(r)`
- `geometry.circle_circumference(r)`
- `geometry.triangle_area(base,height)`
- `geometry.rect_area(w,h)`
- `geometry.midpoint(a,b)`
- `geometry.slope(a,b)`
- `geometry.manhattan(a,b)`
- `geometry.call(name,args,kwargs)`
- `geometry.attr(name)`
- `geometry.new(name,args,kwargs)`
- `geometry.method(handle,name,args,kwargs)`
- `geometry.prop(handle,name)`
- `geometry.dispose(handle)`
- `geometry.functions()`

## combinatorics

- `combinatorics.choose(n,k)`
- `combinatorics.perm(n,k)`
- `combinatorics.factorial(n)`
- `combinatorics.permutations(items)`
- `combinatorics.combinations(items,k)`
- `combinatorics.product(a,b)`
- `combinatorics.call(name,args,kwargs)`
- `combinatorics.attr(name)`
- `combinatorics.new(name,args,kwargs)`
- `combinatorics.method(handle,name,args,kwargs)`
- `combinatorics.prop(handle,name)`
- `combinatorics.dispose(handle)`
- `combinatorics.functions()`

## calendar

- `calendar.leap(year)`
- `calendar.weekday(year,month,day)`
- `calendar.month_days(year,month)`
- `calendar.month_name(month)`
- `calendar.day_name(weekday)`
- `calendar.month_calendar(year,month)`
- `calendar.is_weekend(year,month,day)`
- `calendar.call(name,args,kwargs)`
- `calendar.attr(name)`
- `calendar.new(name,args,kwargs)`
- `calendar.method(handle,name,args,kwargs)`
- `calendar.prop(handle,name)`
- `calendar.dispose(handle)`
- `calendar.functions()`

## date

- `date.add(iso,days)`
- `date.today()`
- `date.parts(iso)`
- `date.add_months(iso,months)`
- `date.diff_days(a,b)`
- `date.weekday(iso)`
- `date.now()`
- `date.timestamp()`
- `date.from_timestamp(sec)`
- `date.format(iso,fmt)`
- `date.call(name,args,kwargs)`
- `date.attr(name)`
- `date.new(name,args,kwargs)`
- `date.method(handle,name,args,kwargs)`
- `date.prop(handle,name)`
- `date.dispose(handle)`
- `date.functions()`

## path

- `path.join(a,b)`
- `path.basename(path)`
- `path.suffix(path)`
- `path.join_many(parts)`
- `path.dirname(path)`
- `path.stem(path)`
- `path.with_suffix(path,suffix)`
- `path.absolute(path)`
- `path.expand_user(path)`
- `path.parts(path)`
- `path.is_absolute(path)`
- `path.exists(path)`
- `path.common(a,b)`
- `path.call(name,args,kwargs)`
- `path.attr(name)`
- `path.new(name,args,kwargs)`
- `path.method(handle,name,args,kwargs)`
- `path.prop(handle,name)`
- `path.dispose(handle)`
- `path.functions()`

## glob

- `glob.match(path,pattern)`
- `glob.files(pattern)`
- `glob.recursive(pattern)`
- `glob.translate(pattern)`
- `glob.call(name,args,kwargs)`
- `glob.attr(name)`
- `glob.new(name,args,kwargs)`
- `glob.method(handle,name,args,kwargs)`
- `glob.prop(handle,name)`
- `glob.dispose(handle)`
- `glob.functions()`

## html

- `html.escape(text)`
- `html.unescape(text)`
- `html.text(source)`
- `html.escape_attr(text)`
- `html.call(name,args,kwargs)`
- `html.attr(name)`
- `html.new(name,args,kwargs)`
- `html.method(handle,name,args,kwargs)`
- `html.prop(handle,name)`
- `html.dispose(handle)`
- `html.functions()`

## ini

- `ini.parse(text)`
- `ini.stringify(data)`
- `ini.valid(text)`
- `ini.call(name,args,kwargs)`
- `ini.attr(name)`
- `ini.new(name,args,kwargs)`
- `ini.method(handle,name,args,kwargs)`
- `ini.prop(handle,name)`
- `ini.dispose(handle)`
- `ini.functions()`

## toml

- `toml.parse(text)`
- `toml.stringify(data)`
- `toml.valid(text)`
- `toml.call(name,args,kwargs)`
- `toml.attr(name)`
- `toml.new(name,args,kwargs)`
- `toml.method(handle,name,args,kwargs)`
- `toml.prop(handle,name)`
- `toml.dispose(handle)`
- `toml.functions()`

## unicode

- `unicode.normalize(form,text)`
- `unicode.category(ch)`
- `unicode.name(ch)`
- `unicode.east_asian_width(ch)`
- `unicode.combining(ch)`
- `unicode.is_printable(text)`
- `unicode.digit(ch)`
- `unicode.numeric(ch)`
- `unicode.call(name,args,kwargs)`
- `unicode.attr(name)`
- `unicode.new(name,args,kwargs)`
- `unicode.method(handle,name,args,kwargs)`
- `unicode.prop(handle,name)`
- `unicode.dispose(handle)`
- `unicode.functions()`

## textwrap

- `textwrap.wrap(text,width)`
- `textwrap.dedent(text)`
- `textwrap.fill(text,width)`
- `textwrap.indent(text,prefix)`
- `textwrap.shorten(text,width)`
- `textwrap.call(name,args,kwargs)`
- `textwrap.attr(name)`
- `textwrap.new(name,args,kwargs)`
- `textwrap.method(handle,name,args,kwargs)`
- `textwrap.prop(handle,name)`
- `textwrap.dispose(handle)`
- `textwrap.functions()`

## diff

- `diff.lines(a,b)`
- `diff.ratio(a,b)`
- `diff.unified(a,b)`
- `diff.close_matches(word,candidates)`
- `diff.call(name,args,kwargs)`
- `diff.attr(name)`
- `diff.new(name,args,kwargs)`
- `diff.method(handle,name,args,kwargs)`
- `diff.prop(handle,name)`
- `diff.dispose(handle)`
- `diff.functions()`

## colors

- `colors.hsv(r,g,b)`
- `colors.rgb(h,s,v)`
- `colors.hex_to_rgb(text)`
- `colors.rgb_to_hex(r,g,b)`
- `colors.hls(r,g,b)`
- `colors.lighten(r,g,b,factor)`
- `colors.darken(r,g,b,factor)`
- `colors.call(name,args,kwargs)`
- `colors.attr(name)`
- `colors.new(name,args,kwargs)`
- `colors.method(handle,name,args,kwargs)`
- `colors.prop(handle,name)`
- `colors.dispose(handle)`
- `colors.functions()`

## emoji

- `emoji.lookup(name)`
- `emoji.name(ch)`
- `emoji.codepoints(text)`
- `emoji.from_codepoint(n)`
- `emoji.is_emoji(ch)`
- `emoji.call(name,args,kwargs)`
- `emoji.attr(name)`
- `emoji.new(name,args,kwargs)`
- `emoji.method(handle,name,args,kwargs)`
- `emoji.prop(handle,name)`
- `emoji.dispose(handle)`
- `emoji.functions()`

## counter

- `counter.counts(items)`
- `counter.most_common(items,n)`
- `counter.total(items)`
- `counter.merge(a,b)`
- `counter.call(name,args,kwargs)`
- `counter.attr(name)`
- `counter.new(name,args,kwargs)`
- `counter.method(handle,name,args,kwargs)`
- `counter.prop(handle,name)`
- `counter.dispose(handle)`
- `counter.functions()`

## heap

- `heap.largest(n,values)`
- `heap.smallest(n,values)`
- `heap.heapify(values)`
- `heap.push(values,x)`
- `heap.pop(values)`
- `heap.merge(a,b)`
- `heap.call(name,args,kwargs)`
- `heap.attr(name)`
- `heap.new(name,args,kwargs)`
- `heap.method(handle,name,args,kwargs)`
- `heap.prop(handle,name)`
- `heap.dispose(handle)`
- `heap.functions()`

## bisect

- `bisect.left(values,x)`
- `bisect.right(values,x)`
- `bisect.insort(values,x)`
- `bisect.find(values,x)`
- `bisect.count(values,x)`
- `bisect.call(name,args,kwargs)`
- `bisect.attr(name)`
- `bisect.new(name,args,kwargs)`
- `bisect.method(handle,name,args,kwargs)`
- `bisect.prop(handle,name)`
- `bisect.dispose(handle)`
- `bisect.functions()`

## system

- `system.os()`
- `system.arch()`
- `system.cores()`
- `system.version()`
- `system.release()`
- `system.python_version()`
- `system.processor()`
- `system.home()`
- `system.executable()`
- `system.pid()`
- `system.call(name,args,kwargs)`
- `system.attr(name)`
- `system.new(name,args,kwargs)`
- `system.method(handle,name,args,kwargs)`
- `system.prop(handle,name)`
- `system.dispose(handle)`
- `system.functions()`

## gzip

- `gzip.compress(text)`
- `gzip.decompress(data)`
- `gzip.compress_level(text,level)`
- `gzip.call(name,args,kwargs)`
- `gzip.attr(name)`
- `gzip.new(name,args,kwargs)`
- `gzip.method(handle,name,args,kwargs)`
- `gzip.prop(handle,name)`
- `gzip.dispose(handle)`
- `gzip.functions()`

## zip

- `zip.names(path)`
- `zip.valid(path)`
- `zip.read_text(path,name)`
- `zip.write_text(path,name,text)`
- `zip.infos(path)`
- `zip.extract(path,dest)`
- `zip.call(name,args,kwargs)`
- `zip.attr(name)`
- `zip.new(name,args,kwargs)`
- `zip.method(handle,name,args,kwargs)`
- `zip.prop(handle,name)`
- `zip.dispose(handle)`
- `zip.functions()`

## mime

- `mime.type(path)`
- `mime.extension(mime_type)`
- `mime.all_extensions(mime_type)`
- `mime.call(name,args,kwargs)`
- `mime.attr(name)`
- `mime.new(name,args,kwargs)`
- `mime.method(handle,name,args,kwargs)`
- `mime.prop(handle,name)`
- `mime.dispose(handle)`
- `mime.functions()`

## telegram

- `telegram.payload(chat,text)`
- `telegram.send(chat,text)`
- `telegram.api(method,params)`
- `telegram.me()`
- `telegram.send_message(chat,text)`
- `telegram.send_options(chat,params)`
- `telegram.send_photo(chat,url)`
- `telegram.send_document(chat,url)`
- `telegram.send_audio(chat,url)`
- `telegram.send_video(chat,url)`
- `telegram.send_sticker(chat,file_id)`
- `telegram.edit_message(chat,message_id,text)`
- `telegram.delete_message(chat,message_id)`
- `telegram.forward(chat,from_chat,message_id)`
- `telegram.copy_message(chat,from_chat,message_id)`
- `telegram.answer_callback(callback_id,text)`
- `telegram.get_updates(offset,timeout)`
- `telegram.set_webhook(url)`
- `telegram.delete_webhook()`
- `telegram.webhook_info()`
- `telegram.get_chat(chat)`
- `telegram.get_member(chat,user)`
- `telegram.member_count(chat)`
- `telegram.ban(chat,user)`
- `telegram.unban(chat,user)`
- `telegram.pin(chat,message_id)`
- `telegram.unpin(chat,message_id)`
- `telegram.chat_action(chat,action)`
- `telegram.send_poll(chat,question,options)`
- `telegram.send_dice(chat)`
- `telegram.set_my_commands(commands)`
- `telegram.get_my_commands()`
- `telegram.leave_chat(chat)`
- `telegram.set_chat_title(chat,title)`
- `telegram.set_chat_description(chat,text)`
- `telegram.inline_keyboard(rows)`
- `telegram.reply_keyboard(rows)`
- `telegram.remove_keyboard()`
- `telegram.edit_caption(c,m,t)`
- `telegram.send_location(c,a,o)`
- `telegram.send_contact(c,p,n)`
- `telegram.restrict(c,u,p)`
- `telegram.promote(c,u,p)`
- `telegram.answer_inline(i,r)`
- `telegram.get_file(f)`
- `telegram.download_file(file_id,path)`
- `telegram.send_message_keyboard(c,t,k)`
- `telegram.listen(port)`
- `telegram.next_request(timeout_ms)`
- `telegram.respond(rid,status,body,content_type)`
- `telegram.stop()`
- `telegram.send_photo_file(c,p,t)`
- `telegram.send_document_file(c,p,t)`
- `telegram.send_audio_file(c,p,t)`
- `telegram.send_video_file(c,p,t)`
- `telegram.Bot()`
- フレームワーク層は LIBRARIES.md を参照

## flask （追加導入）

- `flask.serve(port,path,data)`
- `flask.get(path,data)`
- `flask.serve_routes(port,routes)`
- `flask.version()`
- `flask.call(name,args,kwargs)`
- `flask.attr(name)`
- `flask.new(name,args,kwargs)`
- `flask.method(handle,name,args,kwargs)`
- `flask.prop(handle,name)`
- `flask.dispose(handle)`
- `flask.functions()`
- `flask.listen(port)`
- `flask.next_request(timeout_ms)`
- `flask.respond(rid,status,body,content_type)`
- `flask.stop()`
- `flask.listen_tls(port,cert,key)`
- `flask.respond_headers(rid,status,body,content_type,headers)`
- `flask.parse_multipart(body,content_type)`
- `flask.render_template(template,values)`
- `flask.sign_cookie(secret,value)`
- `flask.verify_cookie(secret,signed)`
- `flask.Flask(name)`
- フレームワーク層は LIBRARIES.md を参照

## fastapi （追加導入）

- `fastapi.serve(port,path,data)`
- `fastapi.schema(path,data)`
- `fastapi.serve_routes(port,routes)`
- `fastapi.version()`
- `fastapi.call(name,args,kwargs)`
- `fastapi.attr(name)`
- `fastapi.new(name,args,kwargs)`
- `fastapi.method(handle,name,args,kwargs)`
- `fastapi.prop(handle,name)`
- `fastapi.dispose(handle)`
- `fastapi.functions()`
- `fastapi.listen(port)`
- `fastapi.next_request(timeout_ms)`
- `fastapi.respond(rid,status,body,content_type)`
- `fastapi.stop()`
- `fastapi.listen_tls(port,cert,key)`
- `fastapi.respond_headers(rid,status,body,content_type,headers)`
- `fastapi.parse_multipart(body,content_type)`
- `fastapi.render_template(template,values)`
- `fastapi.sign_cookie(secret,value)`
- `fastapi.verify_cookie(secret,signed)`
- `fastapi.FastAPI()`
- フレームワーク層は LIBRARIES.md を参照

## numpy （追加導入）

- `numpy.mean(values)`
- `numpy.dot(a,b)`
- `numpy.zeros(n)`
- `numpy.ones(n)`
- `numpy.arange(n)`
- `numpy.linspace(a,b,n)`
- `numpy.sum(values)`
- `numpy.min(values)`
- `numpy.max(values)`
- `numpy.std(values)`
- `numpy.var(values)`
- `numpy.median(values)`
- `numpy.sort(values)`
- `numpy.reshape(values,rows,cols)`
- `numpy.transpose(values)`
- `numpy.matmul(a,b)`
- `numpy.add(a,b)`
- `numpy.sub(a,b)`
- `numpy.mul(a,b)`
- `numpy.div(a,b)`
- `numpy.clip(values,lo,hi)`
- `numpy.unique(values)`
- `numpy.concatenate(a,b)`
- `numpy.shape(values)`
- `numpy.version()`
- `numpy.call(name,args,kwargs)`
- `numpy.attr(name)`
- `numpy.new(name,args,kwargs)`
- `numpy.method(handle,name,args,kwargs)`
- `numpy.prop(handle,name)`
- `numpy.dispose(handle)`
- `numpy.functions()`
- `numpy.item(h,i)`
- `numpy.items(h)`

## pandas （追加導入）

- `pandas.columns(rows)`
- `pandas.sort(rows,key)`
- `pandas.read_csv(path)`
- `pandas.write_csv(path,rows)`
- `pandas.head(rows,n)`
- `pandas.tail(rows,n)`
- `pandas.describe(rows,key)`
- `pandas.group_mean(rows,group,key)`
- `pandas.value_counts(rows,key)`
- `pandas.filter_eq(rows,key,value)`
- `pandas.drop_nulls(rows)`
- `pandas.version()`
- `pandas.call(name,args,kwargs)`
- `pandas.attr(name)`
- `pandas.new(name,args,kwargs)`
- `pandas.method(handle,name,args,kwargs)`
- `pandas.prop(handle,name)`
- `pandas.dispose(handle)`
- `pandas.functions()`
- `pandas.item(h,i)`
- `pandas.records(h)`

## pillow （追加導入）

- `pillow.size(path)`
- `pillow.create(path,width,height,color)`
- `pillow.info(path)`
- `pillow.resize(src,dst,width,height)`
- `pillow.rotate(src,dst,degrees)`
- `pillow.crop(src,dst,left,upper,right,lower)`
- `pillow.flip(src,dst)`
- `pillow.grayscale(src,dst)`
- `pillow.blur(src,dst,radius)`
- `pillow.sharpen(src,dst)`
- `pillow.thumbnail(src,dst,width,height)`
- `pillow.convert(src,dst,mode)`
- `pillow.call(name,args,kwargs)`
- `pillow.attr(name)`
- `pillow.new(name,args,kwargs)`
- `pillow.method(handle,name,args,kwargs)`
- `pillow.prop(handle,name)`
- `pillow.dispose(handle)`
- `pillow.functions()`

## pygame （追加導入）

- `pygame.image(path,width,height,color)`
- `pygame.collide(a,b)`
- `pygame.rect(x,y,w,h)`
- `pygame.contains(rect,point)`
- `pygame.intersection(a,b)`
- `pygame.move(rect,dx,dy)`
- `pygame.version()`
- `pygame.call(name,args,kwargs)`
- `pygame.attr(name)`
- `pygame.new(name,args,kwargs)`
- `pygame.method(handle,name,args,kwargs)`
- `pygame.prop(handle,name)`
- `pygame.dispose(handle)`
- `pygame.functions()`
- `pygame.init(width,height,title)`
- `pygame.poll()`
- `pygame.fill(r,g,b)`
- `pygame.draw_rect(x,y,w,h,r,g,b)`
- `pygame.draw_circle(x,y,radius,r,g,b)`
- `pygame.flip()`
- `pygame.tick(fps)`
- `pygame.key_down(name)`
- `pygame.draw_text(text,x,y,size,r,g,b)`
- `pygame.play_music(path)`
- `pygame.play_sound(path)`
- `pygame.stop_music()`

## mysql （追加導入）

- `mysql.query(sql,params)`
- `mysql.version()`
- `mysql.execute(sql,params)`
- `mysql.insert(table,row)`
- `mysql.tables()`
- `mysql.columns(table)`
- `mysql.call(name,args,kwargs)`
- `mysql.attr(name)`
- `mysql.new(name,args,kwargs)`
- `mysql.method(handle,name,args,kwargs)`
- `mysql.prop(handle,name)`
- `mysql.dispose(handle)`
- `mysql.functions()`
- `mysql.begin()`
- `mysql.commit()`
- `mysql.rollback()`
- `mysql.tx_query(sql,args)`
- `mysql.query_one(s,a)`
- `mysql.pool_query(sql,args)`

## yaml （追加導入）

- `yaml.parse(text)`
- `yaml.stringify(value)`
- `yaml.parse_all(text)`
- `yaml.valid(text)`
- `yaml.call(name,args,kwargs)`
- `yaml.attr(name)`
- `yaml.new(name,args,kwargs)`
- `yaml.method(handle,name,args,kwargs)`
- `yaml.prop(handle,name)`
- `yaml.dispose(handle)`
- `yaml.functions()`

## excel （追加導入）

- `excel.save(path,rows)`
- `excel.read(path)`
- `excel.sheets(path)`
- `excel.save_sheet(path,sheet,rows)`
- `excel.call(name,args,kwargs)`
- `excel.attr(name)`
- `excel.new(name,args,kwargs)`
- `excel.method(handle,name,args,kwargs)`
- `excel.prop(handle,name)`
- `excel.dispose(handle)`
- `excel.functions()`

## plot （追加導入）

- `plot.line(path,values)`
- `plot.bar(path,values)`
- `plot.scatter(path,points)`
- `plot.hist(path,values)`
- `plot.pie(path,values)`
- `plot.line_titled(path,values,title)`
- `plot.call(name,args,kwargs)`
- `plot.attr(name)`
- `plot.new(name,args,kwargs)`
- `plot.method(handle,name,args,kwargs)`
- `plot.prop(handle,name)`
- `plot.dispose(handle)`
- `plot.functions()`

## scipy （追加導入）

- `scipy.norm(values)`
- `scipy.distance(a,b)`
- `scipy.det(matrix)`
- `scipy.inv(matrix)`
- `scipy.solve(matrix,values)`
- `scipy.fft_mag(values)`
- `scipy.version()`
- `scipy.call(name,args,kwargs)`
- `scipy.attr(name)`
- `scipy.new(name,args,kwargs)`
- `scipy.method(handle,name,args,kwargs)`
- `scipy.prop(handle,name)`
- `scipy.dispose(handle)`
- `scipy.functions()`

## gui

- `gui.call(name,args,kwargs)`
- `gui.attr(name)`
- `gui.new(name,args,kwargs)`
- `gui.method(handle,name,args,kwargs)`
- `gui.prop(handle,name)`
- `gui.dispose(handle)`
- `gui.functions()`

## browser （追加導入）

- `browser.call(name,args,kwargs)`
- `browser.attr(name)`
- `browser.new(name,args,kwargs)`
- `browser.method(handle,name,args,kwargs)`
- `browser.prop(handle,name)`
- `browser.dispose(handle)`
- `browser.functions()`

## audio （追加導入）

- `audio.call(name,args,kwargs)`
- `audio.attr(name)`
- `audio.new(name,args,kwargs)`
- `audio.method(handle,name,args,kwargs)`
- `audio.prop(handle,name)`
- `audio.dispose(handle)`
- `audio.functions()`

## abc

- `abc.call(name,args,kwargs)`
- `abc.attr(name)`
- `abc.new(name,args,kwargs)`
- `abc.method(handle,name,args,kwargs)`
- `abc.prop(handle,name)`
- `abc.dispose(handle)`
- `abc.functions()`

## argparse

- `argparse.parse(spec,argv)`
- `argparse.call(name,args,kwargs)`
- `argparse.attr(name)`
- `argparse.new(name,args,kwargs)`
- `argparse.method(handle,name,args,kwargs)`
- `argparse.prop(handle,name)`
- `argparse.dispose(handle)`
- `argparse.functions()`

## array

- `array.create(typecode,values)`
- `array.call(name,args,kwargs)`
- `array.attr(name)`
- `array.new(name,args,kwargs)`
- `array.method(handle,name,args,kwargs)`
- `array.prop(handle,name)`
- `array.dispose(handle)`
- `array.functions()`

## ast

- `ast.dump(source)`
- `ast.call(name,args,kwargs)`
- `ast.attr(name)`
- `ast.new(name,args,kwargs)`
- `ast.method(handle,name,args,kwargs)`
- `ast.prop(handle,name)`
- `ast.dispose(handle)`
- `ast.functions()`

## asyncio

- `asyncio.sleep(seconds)`
- `asyncio.call(name,args,kwargs)`
- `asyncio.attr(name)`
- `asyncio.new(name,args,kwargs)`
- `asyncio.method(handle,name,args,kwargs)`
- `asyncio.prop(handle,name)`
- `asyncio.dispose(handle)`
- `asyncio.functions()`

## atexit

- `atexit.register(callback)`
- `atexit.call(name,args,kwargs)`
- `atexit.attr(name)`
- `atexit.new(name,args,kwargs)`
- `atexit.method(handle,name,args,kwargs)`
- `atexit.prop(handle,name)`
- `atexit.dispose(handle)`
- `atexit.functions()`

## bdb

- `bdb.call(name,args,kwargs)`
- `bdb.attr(name)`
- `bdb.new(name,args,kwargs)`
- `bdb.method(handle,name,args,kwargs)`
- `bdb.prop(handle,name)`
- `bdb.dispose(handle)`
- `bdb.functions()`

## binascii

- `binascii.hexlify_text(text)`
- `binascii.call(name,args,kwargs)`
- `binascii.attr(name)`
- `binascii.new(name,args,kwargs)`
- `binascii.method(handle,name,args,kwargs)`
- `binascii.prop(handle,name)`
- `binascii.dispose(handle)`
- `binascii.functions()`

## builtins

- `builtins.call(name,args,kwargs)`
- `builtins.attr(name)`
- `builtins.new(name,args,kwargs)`
- `builtins.method(handle,name,args,kwargs)`
- `builtins.prop(handle,name)`
- `builtins.dispose(handle)`
- `builtins.functions()`

## bz2

- `bz2.compress_text(text)`
- `bz2.call(name,args,kwargs)`
- `bz2.attr(name)`
- `bz2.new(name,args,kwargs)`
- `bz2.method(handle,name,args,kwargs)`
- `bz2.prop(handle,name)`
- `bz2.dispose(handle)`
- `bz2.functions()`

## cProfile

- `cProfile.run_fn(callback)`
- `cProfile.call(name,args,kwargs)`
- `cProfile.attr(name)`
- `cProfile.new(name,args,kwargs)`
- `cProfile.method(handle,name,args,kwargs)`
- `cProfile.prop(handle,name)`
- `cProfile.dispose(handle)`
- `cProfile.functions()`

## cmath

- `cmath.call(name,args,kwargs)`
- `cmath.attr(name)`
- `cmath.new(name,args,kwargs)`
- `cmath.method(handle,name,args,kwargs)`
- `cmath.prop(handle,name)`
- `cmath.dispose(handle)`
- `cmath.functions()`

## cmd

- `cmd.call(name,args,kwargs)`
- `cmd.attr(name)`
- `cmd.new(name,args,kwargs)`
- `cmd.method(handle,name,args,kwargs)`
- `cmd.prop(handle,name)`
- `cmd.dispose(handle)`
- `cmd.functions()`

## code

- `code.call(name,args,kwargs)`
- `code.attr(name)`
- `code.new(name,args,kwargs)`
- `code.method(handle,name,args,kwargs)`
- `code.prop(handle,name)`
- `code.dispose(handle)`
- `code.functions()`

## codecs

- `codecs.encode(text,encoding)`
- `codecs.decode(data,encoding)`
- `codecs.call(name,args,kwargs)`
- `codecs.attr(name)`
- `codecs.new(name,args,kwargs)`
- `codecs.method(handle,name,args,kwargs)`
- `codecs.prop(handle,name)`
- `codecs.dispose(handle)`
- `codecs.functions()`

## codeop

- `codeop.call(name,args,kwargs)`
- `codeop.attr(name)`
- `codeop.new(name,args,kwargs)`
- `codeop.method(handle,name,args,kwargs)`
- `codeop.prop(handle,name)`
- `codeop.dispose(handle)`
- `codeop.functions()`

## colorsys

- `colorsys.call(name,args,kwargs)`
- `colorsys.attr(name)`
- `colorsys.new(name,args,kwargs)`
- `colorsys.method(handle,name,args,kwargs)`
- `colorsys.prop(handle,name)`
- `colorsys.dispose(handle)`
- `colorsys.functions()`

## compileall

- `compileall.compile_dir(path)`
- `compileall.call(name,args,kwargs)`
- `compileall.attr(name)`
- `compileall.new(name,args,kwargs)`
- `compileall.method(handle,name,args,kwargs)`
- `compileall.prop(handle,name)`
- `compileall.dispose(handle)`
- `compileall.functions()`

## concurrent

- `concurrent.call(name,args,kwargs)`
- `concurrent.attr(name)`
- `concurrent.new(name,args,kwargs)`
- `concurrent.method(handle,name,args,kwargs)`
- `concurrent.prop(handle,name)`
- `concurrent.dispose(handle)`
- `concurrent.functions()`

## concurrent_futures

- `concurrent_futures.submit(callback)`
- `concurrent_futures.call(name,args,kwargs)`
- `concurrent_futures.attr(name)`
- `concurrent_futures.new(name,args,kwargs)`
- `concurrent_futures.method(handle,name,args,kwargs)`
- `concurrent_futures.prop(handle,name)`
- `concurrent_futures.dispose(handle)`
- `concurrent_futures.functions()`

## configparser

- `configparser.call(name,args,kwargs)`
- `configparser.attr(name)`
- `configparser.new(name,args,kwargs)`
- `configparser.method(handle,name,args,kwargs)`
- `configparser.prop(handle,name)`
- `configparser.dispose(handle)`
- `configparser.functions()`

## contextlib

- `contextlib.suppress(callback)`
- `contextlib.call(name,args,kwargs)`
- `contextlib.attr(name)`
- `contextlib.new(name,args,kwargs)`
- `contextlib.method(handle,name,args,kwargs)`
- `contextlib.prop(handle,name)`
- `contextlib.dispose(handle)`
- `contextlib.functions()`

## contextvars

- `contextvars.call(name,args,kwargs)`
- `contextvars.attr(name)`
- `contextvars.new(name,args,kwargs)`
- `contextvars.method(handle,name,args,kwargs)`
- `contextvars.prop(handle,name)`
- `contextvars.dispose(handle)`
- `contextvars.functions()`

## copy

- `copy.deep(value)`
- `copy.call(name,args,kwargs)`
- `copy.attr(name)`
- `copy.new(name,args,kwargs)`
- `copy.method(handle,name,args,kwargs)`
- `copy.prop(handle,name)`
- `copy.dispose(handle)`
- `copy.functions()`

## copyreg

- `copyreg.call(name,args,kwargs)`
- `copyreg.attr(name)`
- `copyreg.new(name,args,kwargs)`
- `copyreg.method(handle,name,args,kwargs)`
- `copyreg.prop(handle,name)`
- `copyreg.dispose(handle)`
- `copyreg.functions()`

## ctypes

- `ctypes.sizeof(name)`
- `ctypes.call(name,args,kwargs)`
- `ctypes.attr(name)`
- `ctypes.new(name,args,kwargs)`
- `ctypes.method(handle,name,args,kwargs)`
- `ctypes.prop(handle,name)`
- `ctypes.dispose(handle)`
- `ctypes.functions()`

## curses

- `curses.call(name,args,kwargs)`
- `curses.attr(name)`
- `curses.new(name,args,kwargs)`
- `curses.method(handle,name,args,kwargs)`
- `curses.prop(handle,name)`
- `curses.dispose(handle)`
- `curses.functions()`

## dataclasses

- `dataclasses.fields_of(module_name,class_name)`
- `dataclasses.call(name,args,kwargs)`
- `dataclasses.attr(name)`
- `dataclasses.new(name,args,kwargs)`
- `dataclasses.method(handle,name,args,kwargs)`
- `dataclasses.prop(handle,name)`
- `dataclasses.dispose(handle)`
- `dataclasses.functions()`

## datetime

- `datetime.now()`
- `datetime.today()`
- `datetime.parse(text)`
- `datetime.call(name,args,kwargs)`
- `datetime.attr(name)`
- `datetime.new(name,args,kwargs)`
- `datetime.method(handle,name,args,kwargs)`
- `datetime.prop(handle,name)`
- `datetime.dispose(handle)`
- `datetime.functions()`

## dbm

- `dbm.put(path,key,value)`
- `dbm.get(path,key)`
- `dbm.call(name,args,kwargs)`
- `dbm.attr(name)`
- `dbm.new(name,args,kwargs)`
- `dbm.method(handle,name,args,kwargs)`
- `dbm.prop(handle,name)`
- `dbm.dispose(handle)`
- `dbm.functions()`

## difflib

- `difflib.call(name,args,kwargs)`
- `difflib.attr(name)`
- `difflib.new(name,args,kwargs)`
- `difflib.method(handle,name,args,kwargs)`
- `difflib.prop(handle,name)`
- `difflib.dispose(handle)`
- `difflib.functions()`

## dis

- `dis.text(source)`
- `dis.call(name,args,kwargs)`
- `dis.attr(name)`
- `dis.new(name,args,kwargs)`
- `dis.method(handle,name,args,kwargs)`
- `dis.prop(handle,name)`
- `dis.dispose(handle)`
- `dis.functions()`

## doctest

- `doctest.run_text(text)`
- `doctest.call(name,args,kwargs)`
- `doctest.attr(name)`
- `doctest.new(name,args,kwargs)`
- `doctest.method(handle,name,args,kwargs)`
- `doctest.prop(handle,name)`
- `doctest.dispose(handle)`
- `doctest.functions()`

## email

- `email.make(sender,recipient,subject,body)`
- `email.parse(text)`
- `email.call(name,args,kwargs)`
- `email.attr(name)`
- `email.new(name,args,kwargs)`
- `email.method(handle,name,args,kwargs)`
- `email.prop(handle,name)`
- `email.dispose(handle)`
- `email.functions()`

## encodings

- `encodings.call(name,args,kwargs)`
- `encodings.attr(name)`
- `encodings.new(name,args,kwargs)`
- `encodings.method(handle,name,args,kwargs)`
- `encodings.prop(handle,name)`
- `encodings.dispose(handle)`
- `encodings.functions()`

## ensurepip

- `ensurepip.version()`
- `ensurepip.call(name,args,kwargs)`
- `ensurepip.attr(name)`
- `ensurepip.new(name,args,kwargs)`
- `ensurepip.method(handle,name,args,kwargs)`
- `ensurepip.prop(handle,name)`
- `ensurepip.dispose(handle)`
- `ensurepip.functions()`

## enum

- `enum.names(module_name,class_name)`
- `enum.call(name,args,kwargs)`
- `enum.attr(name)`
- `enum.new(name,args,kwargs)`
- `enum.method(handle,name,args,kwargs)`
- `enum.prop(handle,name)`
- `enum.dispose(handle)`
- `enum.functions()`

## errno

- `errno.lookup(code)`
- `errno.call(name,args,kwargs)`
- `errno.attr(name)`
- `errno.new(name,args,kwargs)`
- `errno.method(handle,name,args,kwargs)`
- `errno.prop(handle,name)`
- `errno.dispose(handle)`
- `errno.functions()`

## faulthandler

- `faulthandler.call(name,args,kwargs)`
- `faulthandler.attr(name)`
- `faulthandler.new(name,args,kwargs)`
- `faulthandler.method(handle,name,args,kwargs)`
- `faulthandler.prop(handle,name)`
- `faulthandler.dispose(handle)`
- `faulthandler.functions()`

## fcntl

- `fcntl.call(name,args,kwargs)`
- `fcntl.attr(name)`
- `fcntl.new(name,args,kwargs)`
- `fcntl.method(handle,name,args,kwargs)`
- `fcntl.prop(handle,name)`
- `fcntl.dispose(handle)`
- `fcntl.functions()`

## filecmp

- `filecmp.compare(a,b)`
- `filecmp.call(name,args,kwargs)`
- `filecmp.attr(name)`
- `filecmp.new(name,args,kwargs)`
- `filecmp.method(handle,name,args,kwargs)`
- `filecmp.prop(handle,name)`
- `filecmp.dispose(handle)`
- `filecmp.functions()`

## fileinput

- `fileinput.call(name,args,kwargs)`
- `fileinput.attr(name)`
- `fileinput.new(name,args,kwargs)`
- `fileinput.method(handle,name,args,kwargs)`
- `fileinput.prop(handle,name)`
- `fileinput.dispose(handle)`
- `fileinput.functions()`

## ftplib

- `ftplib.call(name,args,kwargs)`
- `ftplib.attr(name)`
- `ftplib.new(name,args,kwargs)`
- `ftplib.method(handle,name,args,kwargs)`
- `ftplib.prop(handle,name)`
- `ftplib.dispose(handle)`
- `ftplib.functions()`

## functools

- `functools.reduce(callback,values,initial)`
- `functools.call(name,args,kwargs)`
- `functools.attr(name)`
- `functools.new(name,args,kwargs)`
- `functools.method(handle,name,args,kwargs)`
- `functools.prop(handle,name)`
- `functools.dispose(handle)`
- `functools.functions()`

## gc

- `gc.collect_now()`
- `gc.call(name,args,kwargs)`
- `gc.attr(name)`
- `gc.new(name,args,kwargs)`
- `gc.method(handle,name,args,kwargs)`
- `gc.prop(handle,name)`
- `gc.dispose(handle)`
- `gc.functions()`

## getopt

- `getopt.call(name,args,kwargs)`
- `getopt.attr(name)`
- `getopt.new(name,args,kwargs)`
- `getopt.method(handle,name,args,kwargs)`
- `getopt.prop(handle,name)`
- `getopt.dispose(handle)`
- `getopt.functions()`

## getpass

- `getpass.call(name,args,kwargs)`
- `getpass.attr(name)`
- `getpass.new(name,args,kwargs)`
- `getpass.method(handle,name,args,kwargs)`
- `getpass.prop(handle,name)`
- `getpass.dispose(handle)`
- `getpass.functions()`

## gettext

- `gettext.translate(text)`
- `gettext.call(name,args,kwargs)`
- `gettext.attr(name)`
- `gettext.new(name,args,kwargs)`
- `gettext.method(handle,name,args,kwargs)`
- `gettext.prop(handle,name)`
- `gettext.dispose(handle)`
- `gettext.functions()`

## graphlib

- `graphlib.call(name,args,kwargs)`
- `graphlib.attr(name)`
- `graphlib.new(name,args,kwargs)`
- `graphlib.method(handle,name,args,kwargs)`
- `graphlib.prop(handle,name)`
- `graphlib.dispose(handle)`
- `graphlib.functions()`

## grp

- `grp.call(name,args,kwargs)`
- `grp.attr(name)`
- `grp.new(name,args,kwargs)`
- `grp.method(handle,name,args,kwargs)`
- `grp.prop(handle,name)`
- `grp.dispose(handle)`
- `grp.functions()`

## hashlib

- `hashlib.digest(name,text)`
- `hashlib.call(name,args,kwargs)`
- `hashlib.attr(name)`
- `hashlib.new(name,args,kwargs)`
- `hashlib.method(handle,name,args,kwargs)`
- `hashlib.prop(handle,name)`
- `hashlib.dispose(handle)`
- `hashlib.functions()`

## heapq

- `heapq.call(name,args,kwargs)`
- `heapq.attr(name)`
- `heapq.new(name,args,kwargs)`
- `heapq.method(handle,name,args,kwargs)`
- `heapq.prop(handle,name)`
- `heapq.dispose(handle)`
- `heapq.functions()`

## hmac

- `hmac.digest(name,key,text)`
- `hmac.call(name,args,kwargs)`
- `hmac.attr(name)`
- `hmac.new(name,args,kwargs)`
- `hmac.method(handle,name,args,kwargs)`
- `hmac.prop(handle,name)`
- `hmac.dispose(handle)`
- `hmac.functions()`

## http_client

- `http_client.get(host,path)`
- `http_client.call(name,args,kwargs)`
- `http_client.attr(name)`
- `http_client.new(name,args,kwargs)`
- `http_client.method(handle,name,args,kwargs)`
- `http_client.prop(handle,name)`
- `http_client.dispose(handle)`
- `http_client.functions()`

## http_cookiejar

- `http_cookiejar.call(name,args,kwargs)`
- `http_cookiejar.attr(name)`
- `http_cookiejar.new(name,args,kwargs)`
- `http_cookiejar.method(handle,name,args,kwargs)`
- `http_cookiejar.prop(handle,name)`
- `http_cookiejar.dispose(handle)`
- `http_cookiejar.functions()`

## http_cookies

- `http_cookies.call(name,args,kwargs)`
- `http_cookies.attr(name)`
- `http_cookies.new(name,args,kwargs)`
- `http_cookies.method(handle,name,args,kwargs)`
- `http_cookies.prop(handle,name)`
- `http_cookies.dispose(handle)`
- `http_cookies.functions()`

## http_server

- `http_server.call(name,args,kwargs)`
- `http_server.attr(name)`
- `http_server.new(name,args,kwargs)`
- `http_server.method(handle,name,args,kwargs)`
- `http_server.prop(handle,name)`
- `http_server.dispose(handle)`
- `http_server.functions()`

## imaplib

- `imaplib.call(name,args,kwargs)`
- `imaplib.attr(name)`
- `imaplib.new(name,args,kwargs)`
- `imaplib.method(handle,name,args,kwargs)`
- `imaplib.prop(handle,name)`
- `imaplib.dispose(handle)`
- `imaplib.functions()`

## importlib

- `importlib.import_module(name)`
- `importlib.call(name,args,kwargs)`
- `importlib.attr(name)`
- `importlib.new(name,args,kwargs)`
- `importlib.method(handle,name,args,kwargs)`
- `importlib.prop(handle,name)`
- `importlib.dispose(handle)`
- `importlib.functions()`

## inspect

- `inspect.call(name,args,kwargs)`
- `inspect.attr(name)`
- `inspect.new(name,args,kwargs)`
- `inspect.method(handle,name,args,kwargs)`
- `inspect.prop(handle,name)`
- `inspect.dispose(handle)`
- `inspect.functions()`

## io

- `io.string_io(text)`
- `io.call(name,args,kwargs)`
- `io.attr(name)`
- `io.new(name,args,kwargs)`
- `io.method(handle,name,args,kwargs)`
- `io.prop(handle,name)`
- `io.dispose(handle)`
- `io.functions()`

## keyword

- `keyword.list()`
- `keyword.call(name,args,kwargs)`
- `keyword.attr(name)`
- `keyword.new(name,args,kwargs)`
- `keyword.method(handle,name,args,kwargs)`
- `keyword.prop(handle,name)`
- `keyword.dispose(handle)`
- `keyword.functions()`

## linecache

- `linecache.get_line(path,line)`
- `linecache.call(name,args,kwargs)`
- `linecache.attr(name)`
- `linecache.new(name,args,kwargs)`
- `linecache.method(handle,name,args,kwargs)`
- `linecache.prop(handle,name)`
- `linecache.dispose(handle)`
- `linecache.functions()`

## locale

- `locale.info()`
- `locale.call(name,args,kwargs)`
- `locale.attr(name)`
- `locale.new(name,args,kwargs)`
- `locale.method(handle,name,args,kwargs)`
- `locale.prop(handle,name)`
- `locale.dispose(handle)`
- `locale.functions()`

## logging_config

- `logging_config.call(name,args,kwargs)`
- `logging_config.attr(name)`
- `logging_config.new(name,args,kwargs)`
- `logging_config.method(handle,name,args,kwargs)`
- `logging_config.prop(handle,name)`
- `logging_config.dispose(handle)`
- `logging_config.functions()`

## logging_handlers

- `logging_handlers.call(name,args,kwargs)`
- `logging_handlers.attr(name)`
- `logging_handlers.new(name,args,kwargs)`
- `logging_handlers.method(handle,name,args,kwargs)`
- `logging_handlers.prop(handle,name)`
- `logging_handlers.dispose(handle)`
- `logging_handlers.functions()`

## lzma

- `lzma.compress_text(text)`
- `lzma.call(name,args,kwargs)`
- `lzma.attr(name)`
- `lzma.new(name,args,kwargs)`
- `lzma.method(handle,name,args,kwargs)`
- `lzma.prop(handle,name)`
- `lzma.dispose(handle)`
- `lzma.functions()`

## mailbox

- `mailbox.call(name,args,kwargs)`
- `mailbox.attr(name)`
- `mailbox.new(name,args,kwargs)`
- `mailbox.method(handle,name,args,kwargs)`
- `mailbox.prop(handle,name)`
- `mailbox.dispose(handle)`
- `mailbox.functions()`

## marshal

- `marshal.dumps(value)`
- `marshal.loads(data)`
- `marshal.call(name,args,kwargs)`
- `marshal.attr(name)`
- `marshal.new(name,args,kwargs)`
- `marshal.method(handle,name,args,kwargs)`
- `marshal.prop(handle,name)`
- `marshal.dispose(handle)`
- `marshal.functions()`

## mimetypes

- `mimetypes.call(name,args,kwargs)`
- `mimetypes.attr(name)`
- `mimetypes.new(name,args,kwargs)`
- `mimetypes.method(handle,name,args,kwargs)`
- `mimetypes.prop(handle,name)`
- `mimetypes.dispose(handle)`
- `mimetypes.functions()`

## mmap

- `mmap.call(name,args,kwargs)`
- `mmap.attr(name)`
- `mmap.new(name,args,kwargs)`
- `mmap.method(handle,name,args,kwargs)`
- `mmap.prop(handle,name)`
- `mmap.dispose(handle)`
- `mmap.functions()`

## modulefinder

- `modulefinder.call(name,args,kwargs)`
- `modulefinder.attr(name)`
- `modulefinder.new(name,args,kwargs)`
- `modulefinder.method(handle,name,args,kwargs)`
- `modulefinder.prop(handle,name)`
- `modulefinder.dispose(handle)`
- `modulefinder.functions()`

## multiprocessing

- `multiprocessing.call(name,args,kwargs)`
- `multiprocessing.attr(name)`
- `multiprocessing.new(name,args,kwargs)`
- `multiprocessing.method(handle,name,args,kwargs)`
- `multiprocessing.prop(handle,name)`
- `multiprocessing.dispose(handle)`
- `multiprocessing.functions()`

## netrc

- `netrc.hosts(path)`
- `netrc.call(name,args,kwargs)`
- `netrc.attr(name)`
- `netrc.new(name,args,kwargs)`
- `netrc.method(handle,name,args,kwargs)`
- `netrc.prop(handle,name)`
- `netrc.dispose(handle)`
- `netrc.functions()`

## numbers

- `numbers.call(name,args,kwargs)`
- `numbers.attr(name)`
- `numbers.new(name,args,kwargs)`
- `numbers.method(handle,name,args,kwargs)`
- `numbers.prop(handle,name)`
- `numbers.dispose(handle)`
- `numbers.functions()`

## opcode

- `opcode.call(name,args,kwargs)`
- `opcode.attr(name)`
- `opcode.new(name,args,kwargs)`
- `opcode.method(handle,name,args,kwargs)`
- `opcode.prop(handle,name)`
- `opcode.dispose(handle)`
- `opcode.functions()`

## operator

- `operator.apply(name,a,b)`
- `operator.call(name,args,kwargs)`
- `operator.attr(name)`
- `operator.new(name,args,kwargs)`
- `operator.method(handle,name,args,kwargs)`
- `operator.prop(handle,name)`
- `operator.dispose(handle)`
- `operator.functions()`

## optparse

- `optparse.call(name,args,kwargs)`
- `optparse.attr(name)`
- `optparse.new(name,args,kwargs)`
- `optparse.method(handle,name,args,kwargs)`
- `optparse.prop(handle,name)`
- `optparse.dispose(handle)`
- `optparse.functions()`

## os

- `os.info()`
- `os.call(name,args,kwargs)`
- `os.attr(name)`
- `os.new(name,args,kwargs)`
- `os.method(handle,name,args,kwargs)`
- `os.prop(handle,name)`
- `os.dispose(handle)`
- `os.functions()`

## ossaudiodev

- `ossaudiodev.call(name,args,kwargs)`
- `ossaudiodev.attr(name)`
- `ossaudiodev.new(name,args,kwargs)`
- `ossaudiodev.method(handle,name,args,kwargs)`
- `ossaudiodev.prop(handle,name)`
- `ossaudiodev.dispose(handle)`
- `ossaudiodev.functions()`

## pathlib

- `pathlib.read_text(path)`
- `pathlib.write_text(path,text)`
- `pathlib.list_dir(path)`
- `pathlib.call(name,args,kwargs)`
- `pathlib.attr(name)`
- `pathlib.new(name,args,kwargs)`
- `pathlib.method(handle,name,args,kwargs)`
- `pathlib.prop(handle,name)`
- `pathlib.dispose(handle)`
- `pathlib.functions()`

## pdb

- `pdb.call(name,args,kwargs)`
- `pdb.attr(name)`
- `pdb.new(name,args,kwargs)`
- `pdb.method(handle,name,args,kwargs)`
- `pdb.prop(handle,name)`
- `pdb.dispose(handle)`
- `pdb.functions()`

## pickle

- `pickle.dumps(value)`
- `pickle.loads(data)`
- `pickle.call(name,args,kwargs)`
- `pickle.attr(name)`
- `pickle.new(name,args,kwargs)`
- `pickle.method(handle,name,args,kwargs)`
- `pickle.prop(handle,name)`
- `pickle.dispose(handle)`
- `pickle.functions()`

## pickletools

- `pickletools.call(name,args,kwargs)`
- `pickletools.attr(name)`
- `pickletools.new(name,args,kwargs)`
- `pickletools.method(handle,name,args,kwargs)`
- `pickletools.prop(handle,name)`
- `pickletools.dispose(handle)`
- `pickletools.functions()`

## pkgutil

- `pkgutil.modules()`
- `pkgutil.call(name,args,kwargs)`
- `pkgutil.attr(name)`
- `pkgutil.new(name,args,kwargs)`
- `pkgutil.method(handle,name,args,kwargs)`
- `pkgutil.prop(handle,name)`
- `pkgutil.dispose(handle)`
- `pkgutil.functions()`

## platform

- `platform.info()`
- `platform.call(name,args,kwargs)`
- `platform.attr(name)`
- `platform.new(name,args,kwargs)`
- `platform.method(handle,name,args,kwargs)`
- `platform.prop(handle,name)`
- `platform.dispose(handle)`
- `platform.functions()`

## plistlib

- `plistlib.dumps(value)`
- `plistlib.loads(data)`
- `plistlib.call(name,args,kwargs)`
- `plistlib.attr(name)`
- `plistlib.new(name,args,kwargs)`
- `plistlib.method(handle,name,args,kwargs)`
- `plistlib.prop(handle,name)`
- `plistlib.dispose(handle)`
- `plistlib.functions()`

## poplib

- `poplib.call(name,args,kwargs)`
- `poplib.attr(name)`
- `poplib.new(name,args,kwargs)`
- `poplib.method(handle,name,args,kwargs)`
- `poplib.prop(handle,name)`
- `poplib.dispose(handle)`
- `poplib.functions()`

## pprint

- `pprint.format(value)`
- `pprint.call(name,args,kwargs)`
- `pprint.attr(name)`
- `pprint.new(name,args,kwargs)`
- `pprint.method(handle,name,args,kwargs)`
- `pprint.prop(handle,name)`
- `pprint.dispose(handle)`
- `pprint.functions()`

## profile

- `profile.run_fn(callback)`
- `profile.call(name,args,kwargs)`
- `profile.attr(name)`
- `profile.new(name,args,kwargs)`
- `profile.method(handle,name,args,kwargs)`
- `profile.prop(handle,name)`
- `profile.dispose(handle)`
- `profile.functions()`

## pstats

- `pstats.call(name,args,kwargs)`
- `pstats.attr(name)`
- `pstats.new(name,args,kwargs)`
- `pstats.method(handle,name,args,kwargs)`
- `pstats.prop(handle,name)`
- `pstats.dispose(handle)`
- `pstats.functions()`

## pty

- `pty.call(name,args,kwargs)`
- `pty.attr(name)`
- `pty.new(name,args,kwargs)`
- `pty.method(handle,name,args,kwargs)`
- `pty.prop(handle,name)`
- `pty.dispose(handle)`
- `pty.functions()`

## pwd

- `pwd.call(name,args,kwargs)`
- `pwd.attr(name)`
- `pwd.new(name,args,kwargs)`
- `pwd.method(handle,name,args,kwargs)`
- `pwd.prop(handle,name)`
- `pwd.dispose(handle)`
- `pwd.functions()`

## py_compile

- `py_compile.compile_file(path)`
- `py_compile.call(name,args,kwargs)`
- `py_compile.attr(name)`
- `py_compile.new(name,args,kwargs)`
- `py_compile.method(handle,name,args,kwargs)`
- `py_compile.prop(handle,name)`
- `py_compile.dispose(handle)`
- `py_compile.functions()`

## pyclbr

- `pyclbr.call(name,args,kwargs)`
- `pyclbr.attr(name)`
- `pyclbr.new(name,args,kwargs)`
- `pyclbr.method(handle,name,args,kwargs)`
- `pyclbr.prop(handle,name)`
- `pyclbr.dispose(handle)`
- `pyclbr.functions()`

## pydoc

- `pydoc.render(name)`
- `pydoc.call(name,args,kwargs)`
- `pydoc.attr(name)`
- `pydoc.new(name,args,kwargs)`
- `pydoc.method(handle,name,args,kwargs)`
- `pydoc.prop(handle,name)`
- `pydoc.dispose(handle)`
- `pydoc.functions()`

## queue

- `queue.new_queue()`
- `queue.call(name,args,kwargs)`
- `queue.attr(name)`
- `queue.new(name,args,kwargs)`
- `queue.method(handle,name,args,kwargs)`
- `queue.prop(handle,name)`
- `queue.dispose(handle)`
- `queue.functions()`

## quopri

- `quopri.encode(text)`
- `quopri.decode(text)`
- `quopri.call(name,args,kwargs)`
- `quopri.attr(name)`
- `quopri.new(name,args,kwargs)`
- `quopri.method(handle,name,args,kwargs)`
- `quopri.prop(handle,name)`
- `quopri.dispose(handle)`
- `quopri.functions()`

## readline

- `readline.call(name,args,kwargs)`
- `readline.attr(name)`
- `readline.new(name,args,kwargs)`
- `readline.method(handle,name,args,kwargs)`
- `readline.prop(handle,name)`
- `readline.dispose(handle)`
- `readline.functions()`

## re

- `re.findall(pattern,text)`
- `re.call(name,args,kwargs)`
- `re.attr(name)`
- `re.new(name,args,kwargs)`
- `re.method(handle,name,args,kwargs)`
- `re.prop(handle,name)`
- `re.dispose(handle)`
- `re.functions()`

## reprlib

- `reprlib.call(name,args,kwargs)`
- `reprlib.attr(name)`
- `reprlib.new(name,args,kwargs)`
- `reprlib.method(handle,name,args,kwargs)`
- `reprlib.prop(handle,name)`
- `reprlib.dispose(handle)`
- `reprlib.functions()`

## resource

- `resource.call(name,args,kwargs)`
- `resource.attr(name)`
- `resource.new(name,args,kwargs)`
- `resource.method(handle,name,args,kwargs)`
- `resource.prop(handle,name)`
- `resource.dispose(handle)`
- `resource.functions()`

## rlcompleter

- `rlcompleter.call(name,args,kwargs)`
- `rlcompleter.attr(name)`
- `rlcompleter.new(name,args,kwargs)`
- `rlcompleter.method(handle,name,args,kwargs)`
- `rlcompleter.prop(handle,name)`
- `rlcompleter.dispose(handle)`
- `rlcompleter.functions()`

## runpy

- `runpy.call(name,args,kwargs)`
- `runpy.attr(name)`
- `runpy.new(name,args,kwargs)`
- `runpy.method(handle,name,args,kwargs)`
- `runpy.prop(handle,name)`
- `runpy.dispose(handle)`
- `runpy.functions()`

## sched

- `sched.call(name,args,kwargs)`
- `sched.attr(name)`
- `sched.new(name,args,kwargs)`
- `sched.method(handle,name,args,kwargs)`
- `sched.prop(handle,name)`
- `sched.dispose(handle)`
- `sched.functions()`

## select

- `select.call(name,args,kwargs)`
- `select.attr(name)`
- `select.new(name,args,kwargs)`
- `select.method(handle,name,args,kwargs)`
- `select.prop(handle,name)`
- `select.dispose(handle)`
- `select.functions()`

## selectors

- `selectors.call(name,args,kwargs)`
- `selectors.attr(name)`
- `selectors.new(name,args,kwargs)`
- `selectors.method(handle,name,args,kwargs)`
- `selectors.prop(handle,name)`
- `selectors.dispose(handle)`
- `selectors.functions()`

## shelve

- `shelve.call(name,args,kwargs)`
- `shelve.attr(name)`
- `shelve.new(name,args,kwargs)`
- `shelve.method(handle,name,args,kwargs)`
- `shelve.prop(handle,name)`
- `shelve.dispose(handle)`
- `shelve.functions()`

## shutil

- `shutil.disk(path)`
- `shutil.call(name,args,kwargs)`
- `shutil.attr(name)`
- `shutil.new(name,args,kwargs)`
- `shutil.method(handle,name,args,kwargs)`
- `shutil.prop(handle,name)`
- `shutil.dispose(handle)`
- `shutil.functions()`

## signal

- `signal.names()`
- `signal.call(name,args,kwargs)`
- `signal.attr(name)`
- `signal.new(name,args,kwargs)`
- `signal.method(handle,name,args,kwargs)`
- `signal.prop(handle,name)`
- `signal.dispose(handle)`
- `signal.functions()`

## smtplib

- `smtplib.send(host,port,sender,recipient,subject,body)`
- `smtplib.call(name,args,kwargs)`
- `smtplib.attr(name)`
- `smtplib.new(name,args,kwargs)`
- `smtplib.method(handle,name,args,kwargs)`
- `smtplib.prop(handle,name)`
- `smtplib.dispose(handle)`
- `smtplib.functions()`

## socket

- `socket.exchange(host,port,text)`
- `socket.call(name,args,kwargs)`
- `socket.attr(name)`
- `socket.new(name,args,kwargs)`
- `socket.method(handle,name,args,kwargs)`
- `socket.prop(handle,name)`
- `socket.dispose(handle)`
- `socket.functions()`

## socketserver

- `socketserver.call(name,args,kwargs)`
- `socketserver.attr(name)`
- `socketserver.new(name,args,kwargs)`
- `socketserver.method(handle,name,args,kwargs)`
- `socketserver.prop(handle,name)`
- `socketserver.dispose(handle)`
- `socketserver.functions()`

## sqlite3

- `sqlite3.query(path,sql,args)`
- `sqlite3.call(name,args,kwargs)`
- `sqlite3.attr(name)`
- `sqlite3.new(name,args,kwargs)`
- `sqlite3.method(handle,name,args,kwargs)`
- `sqlite3.prop(handle,name)`
- `sqlite3.dispose(handle)`
- `sqlite3.functions()`

## ssl

- `ssl.cert_info(host,port)`
- `ssl.call(name,args,kwargs)`
- `ssl.attr(name)`
- `ssl.new(name,args,kwargs)`
- `ssl.method(handle,name,args,kwargs)`
- `ssl.prop(handle,name)`
- `ssl.dispose(handle)`
- `ssl.functions()`

## stat

- `stat.info(path)`
- `stat.call(name,args,kwargs)`
- `stat.attr(name)`
- `stat.new(name,args,kwargs)`
- `stat.method(handle,name,args,kwargs)`
- `stat.prop(handle,name)`
- `stat.dispose(handle)`
- `stat.functions()`

## statistics

- `statistics.call(name,args,kwargs)`
- `statistics.attr(name)`
- `statistics.new(name,args,kwargs)`
- `statistics.method(handle,name,args,kwargs)`
- `statistics.prop(handle,name)`
- `statistics.dispose(handle)`
- `statistics.functions()`

## string

- `string.constants()`
- `string.call(name,args,kwargs)`
- `string.attr(name)`
- `string.new(name,args,kwargs)`
- `string.method(handle,name,args,kwargs)`
- `string.prop(handle,name)`
- `string.dispose(handle)`
- `string.functions()`

## stringprep

- `stringprep.call(name,args,kwargs)`
- `stringprep.attr(name)`
- `stringprep.new(name,args,kwargs)`
- `stringprep.method(handle,name,args,kwargs)`
- `stringprep.prop(handle,name)`
- `stringprep.dispose(handle)`
- `stringprep.functions()`

## struct

- `struct.pack(fmt,values)`
- `struct.unpack(fmt,data)`
- `struct.call(name,args,kwargs)`
- `struct.attr(name)`
- `struct.new(name,args,kwargs)`
- `struct.method(handle,name,args,kwargs)`
- `struct.prop(handle,name)`
- `struct.dispose(handle)`
- `struct.functions()`

## subprocess

- `subprocess.run_argv(argv)`
- `subprocess.call(name,args,kwargs)`
- `subprocess.attr(name)`
- `subprocess.new(name,args,kwargs)`
- `subprocess.method(handle,name,args,kwargs)`
- `subprocess.prop(handle,name)`
- `subprocess.dispose(handle)`
- `subprocess.functions()`

## symtable

- `symtable.call(name,args,kwargs)`
- `symtable.attr(name)`
- `symtable.new(name,args,kwargs)`
- `symtable.method(handle,name,args,kwargs)`
- `symtable.prop(handle,name)`
- `symtable.dispose(handle)`
- `symtable.functions()`

## sys

- `sys.info()`
- `sys.call(name,args,kwargs)`
- `sys.attr(name)`
- `sys.new(name,args,kwargs)`
- `sys.method(handle,name,args,kwargs)`
- `sys.prop(handle,name)`
- `sys.dispose(handle)`
- `sys.functions()`

## sysconfig

- `sysconfig.paths()`
- `sysconfig.call(name,args,kwargs)`
- `sysconfig.attr(name)`
- `sysconfig.new(name,args,kwargs)`
- `sysconfig.method(handle,name,args,kwargs)`
- `sysconfig.prop(handle,name)`
- `sysconfig.dispose(handle)`
- `sysconfig.functions()`

## syslog

- `syslog.call(name,args,kwargs)`
- `syslog.attr(name)`
- `syslog.new(name,args,kwargs)`
- `syslog.method(handle,name,args,kwargs)`
- `syslog.prop(handle,name)`
- `syslog.dispose(handle)`
- `syslog.functions()`

## tabnanny

- `tabnanny.call(name,args,kwargs)`
- `tabnanny.attr(name)`
- `tabnanny.new(name,args,kwargs)`
- `tabnanny.method(handle,name,args,kwargs)`
- `tabnanny.prop(handle,name)`
- `tabnanny.dispose(handle)`
- `tabnanny.functions()`

## tarfile

- `tarfile.names(path)`
- `tarfile.extract(path,dest)`
- `tarfile.create(path,sources)`
- `tarfile.call(name,args,kwargs)`
- `tarfile.attr(name)`
- `tarfile.new(name,args,kwargs)`
- `tarfile.method(handle,name,args,kwargs)`
- `tarfile.prop(handle,name)`
- `tarfile.dispose(handle)`
- `tarfile.functions()`

## tempfile

- `tempfile.write_temp(text)`
- `tempfile.call(name,args,kwargs)`
- `tempfile.attr(name)`
- `tempfile.new(name,args,kwargs)`
- `tempfile.method(handle,name,args,kwargs)`
- `tempfile.prop(handle,name)`
- `tempfile.dispose(handle)`
- `tempfile.functions()`

## termios

- `termios.call(name,args,kwargs)`
- `termios.attr(name)`
- `termios.new(name,args,kwargs)`
- `termios.method(handle,name,args,kwargs)`
- `termios.prop(handle,name)`
- `termios.dispose(handle)`
- `termios.functions()`

## threading

- `threading.spawn(callback)`
- `threading.call(name,args,kwargs)`
- `threading.attr(name)`
- `threading.new(name,args,kwargs)`
- `threading.method(handle,name,args,kwargs)`
- `threading.prop(handle,name)`
- `threading.dispose(handle)`
- `threading.functions()`

## timeit

- `timeit.run_fn(callback,number)`
- `timeit.call(name,args,kwargs)`
- `timeit.attr(name)`
- `timeit.new(name,args,kwargs)`
- `timeit.method(handle,name,args,kwargs)`
- `timeit.prop(handle,name)`
- `timeit.dispose(handle)`
- `timeit.functions()`

## tkinter

- `tkinter.call(name,args,kwargs)`
- `tkinter.attr(name)`
- `tkinter.new(name,args,kwargs)`
- `tkinter.method(handle,name,args,kwargs)`
- `tkinter.prop(handle,name)`
- `tkinter.dispose(handle)`
- `tkinter.functions()`

## token

- `token.call(name,args,kwargs)`
- `token.attr(name)`
- `token.new(name,args,kwargs)`
- `token.method(handle,name,args,kwargs)`
- `token.prop(handle,name)`
- `token.dispose(handle)`
- `token.functions()`

## tokenize

- `tokenize.tokens(source)`
- `tokenize.call(name,args,kwargs)`
- `tokenize.attr(name)`
- `tokenize.new(name,args,kwargs)`
- `tokenize.method(handle,name,args,kwargs)`
- `tokenize.prop(handle,name)`
- `tokenize.dispose(handle)`
- `tokenize.functions()`

## tomllib

- `tomllib.call(name,args,kwargs)`
- `tomllib.attr(name)`
- `tomllib.new(name,args,kwargs)`
- `tomllib.method(handle,name,args,kwargs)`
- `tomllib.prop(handle,name)`
- `tomllib.dispose(handle)`
- `tomllib.functions()`

## trace

- `trace.call(name,args,kwargs)`
- `trace.attr(name)`
- `trace.new(name,args,kwargs)`
- `trace.method(handle,name,args,kwargs)`
- `trace.prop(handle,name)`
- `trace.dispose(handle)`
- `trace.functions()`

## traceback

- `traceback.format_current()`
- `traceback.call(name,args,kwargs)`
- `traceback.attr(name)`
- `traceback.new(name,args,kwargs)`
- `traceback.method(handle,name,args,kwargs)`
- `traceback.prop(handle,name)`
- `traceback.dispose(handle)`
- `traceback.functions()`

## tracemalloc

- `tracemalloc.top(limit)`
- `tracemalloc.call(name,args,kwargs)`
- `tracemalloc.attr(name)`
- `tracemalloc.new(name,args,kwargs)`
- `tracemalloc.method(handle,name,args,kwargs)`
- `tracemalloc.prop(handle,name)`
- `tracemalloc.dispose(handle)`
- `tracemalloc.functions()`

## tty

- `tty.call(name,args,kwargs)`
- `tty.attr(name)`
- `tty.new(name,args,kwargs)`
- `tty.method(handle,name,args,kwargs)`
- `tty.prop(handle,name)`
- `tty.dispose(handle)`
- `tty.functions()`

## turtle

- `turtle.call(name,args,kwargs)`
- `turtle.attr(name)`
- `turtle.new(name,args,kwargs)`
- `turtle.method(handle,name,args,kwargs)`
- `turtle.prop(handle,name)`
- `turtle.dispose(handle)`
- `turtle.functions()`

## types

- `types.call(name,args,kwargs)`
- `types.attr(name)`
- `types.new(name,args,kwargs)`
- `types.method(handle,name,args,kwargs)`
- `types.prop(handle,name)`
- `types.dispose(handle)`
- `types.functions()`

## typing

- `typing.names()`
- `typing.call(name,args,kwargs)`
- `typing.attr(name)`
- `typing.new(name,args,kwargs)`
- `typing.method(handle,name,args,kwargs)`
- `typing.prop(handle,name)`
- `typing.dispose(handle)`
- `typing.functions()`

## unicodedata

- `unicodedata.call(name,args,kwargs)`
- `unicodedata.attr(name)`
- `unicodedata.new(name,args,kwargs)`
- `unicodedata.method(handle,name,args,kwargs)`
- `unicodedata.prop(handle,name)`
- `unicodedata.dispose(handle)`
- `unicodedata.functions()`

## unittest

- `unittest.check(name,condition)`
- `unittest.summary(results)`
- `unittest.call(name,args,kwargs)`
- `unittest.attr(name)`
- `unittest.new(name,args,kwargs)`
- `unittest.method(handle,name,args,kwargs)`
- `unittest.prop(handle,name)`
- `unittest.dispose(handle)`
- `unittest.functions()`

## urllib

- `urllib.call(name,args,kwargs)`
- `urllib.attr(name)`
- `urllib.new(name,args,kwargs)`
- `urllib.method(handle,name,args,kwargs)`
- `urllib.prop(handle,name)`
- `urllib.dispose(handle)`
- `urllib.functions()`

## urllib_error

- `urllib_error.call(name,args,kwargs)`
- `urllib_error.attr(name)`
- `urllib_error.new(name,args,kwargs)`
- `urllib_error.method(handle,name,args,kwargs)`
- `urllib_error.prop(handle,name)`
- `urllib_error.dispose(handle)`
- `urllib_error.functions()`

## urllib_parse

- `urllib_parse.parse(url)`
- `urllib_parse.call(name,args,kwargs)`
- `urllib_parse.attr(name)`
- `urllib_parse.new(name,args,kwargs)`
- `urllib_parse.method(handle,name,args,kwargs)`
- `urllib_parse.prop(handle,name)`
- `urllib_parse.dispose(handle)`
- `urllib_parse.functions()`

## urllib_request

- `urllib_request.get_text(url)`
- `urllib_request.call(name,args,kwargs)`
- `urllib_request.attr(name)`
- `urllib_request.new(name,args,kwargs)`
- `urllib_request.method(handle,name,args,kwargs)`
- `urllib_request.prop(handle,name)`
- `urllib_request.dispose(handle)`
- `urllib_request.functions()`

## urllib_robotparser

- `urllib_robotparser.call(name,args,kwargs)`
- `urllib_robotparser.attr(name)`
- `urllib_robotparser.new(name,args,kwargs)`
- `urllib_robotparser.method(handle,name,args,kwargs)`
- `urllib_robotparser.prop(handle,name)`
- `urllib_robotparser.dispose(handle)`
- `urllib_robotparser.functions()`

## venv

- `venv.create(path)`
- `venv.call(name,args,kwargs)`
- `venv.attr(name)`
- `venv.new(name,args,kwargs)`
- `venv.method(handle,name,args,kwargs)`
- `venv.prop(handle,name)`
- `venv.dispose(handle)`
- `venv.functions()`

## warnings

- `warnings.warn(message)`
- `warnings.call(name,args,kwargs)`
- `warnings.attr(name)`
- `warnings.new(name,args,kwargs)`
- `warnings.method(handle,name,args,kwargs)`
- `warnings.prop(handle,name)`
- `warnings.dispose(handle)`
- `warnings.functions()`

## wave

- `wave.info(path)`
- `wave.call(name,args,kwargs)`
- `wave.attr(name)`
- `wave.new(name,args,kwargs)`
- `wave.method(handle,name,args,kwargs)`
- `wave.prop(handle,name)`
- `wave.dispose(handle)`
- `wave.functions()`

## weakref

- `weakref.call(name,args,kwargs)`
- `weakref.attr(name)`
- `weakref.new(name,args,kwargs)`
- `weakref.method(handle,name,args,kwargs)`
- `weakref.prop(handle,name)`
- `weakref.dispose(handle)`
- `weakref.functions()`

## webbrowser

- `webbrowser.open_url(url)`
- `webbrowser.call(name,args,kwargs)`
- `webbrowser.attr(name)`
- `webbrowser.new(name,args,kwargs)`
- `webbrowser.method(handle,name,args,kwargs)`
- `webbrowser.prop(handle,name)`
- `webbrowser.dispose(handle)`
- `webbrowser.functions()`

## wsgiref

- `wsgiref.call(name,args,kwargs)`
- `wsgiref.attr(name)`
- `wsgiref.new(name,args,kwargs)`
- `wsgiref.method(handle,name,args,kwargs)`
- `wsgiref.prop(handle,name)`
- `wsgiref.dispose(handle)`
- `wsgiref.functions()`

## xml_dom

- `xml_dom.call(name,args,kwargs)`
- `xml_dom.attr(name)`
- `xml_dom.new(name,args,kwargs)`
- `xml_dom.method(handle,name,args,kwargs)`
- `xml_dom.prop(handle,name)`
- `xml_dom.dispose(handle)`
- `xml_dom.functions()`

## xml_etree

- `xml_etree.call(name,args,kwargs)`
- `xml_etree.attr(name)`
- `xml_etree.new(name,args,kwargs)`
- `xml_etree.method(handle,name,args,kwargs)`
- `xml_etree.prop(handle,name)`
- `xml_etree.dispose(handle)`
- `xml_etree.functions()`

## xml_sax

- `xml_sax.call(name,args,kwargs)`
- `xml_sax.attr(name)`
- `xml_sax.new(name,args,kwargs)`
- `xml_sax.method(handle,name,args,kwargs)`
- `xml_sax.prop(handle,name)`
- `xml_sax.dispose(handle)`
- `xml_sax.functions()`

## xmlrpc

- `xmlrpc.call_method(url,method,args)`
- `xmlrpc.call(name,args,kwargs)`
- `xmlrpc.attr(name)`
- `xmlrpc.new(name,args,kwargs)`
- `xmlrpc.method(handle,name,args,kwargs)`
- `xmlrpc.prop(handle,name)`
- `xmlrpc.dispose(handle)`
- `xmlrpc.functions()`

## xmlrpc_server

- `xmlrpc_server.call(name,args,kwargs)`
- `xmlrpc_server.attr(name)`
- `xmlrpc_server.new(name,args,kwargs)`
- `xmlrpc_server.method(handle,name,args,kwargs)`
- `xmlrpc_server.prop(handle,name)`
- `xmlrpc_server.dispose(handle)`
- `xmlrpc_server.functions()`

## zipapp

- `zipapp.create(source,target)`
- `zipapp.call(name,args,kwargs)`
- `zipapp.attr(name)`
- `zipapp.new(name,args,kwargs)`
- `zipapp.method(handle,name,args,kwargs)`
- `zipapp.prop(handle,name)`
- `zipapp.dispose(handle)`
- `zipapp.functions()`

## zipfile

- `zipfile.call(name,args,kwargs)`
- `zipfile.attr(name)`
- `zipfile.new(name,args,kwargs)`
- `zipfile.method(handle,name,args,kwargs)`
- `zipfile.prop(handle,name)`
- `zipfile.dispose(handle)`
- `zipfile.functions()`

## zipimport

- `zipimport.call(name,args,kwargs)`
- `zipimport.attr(name)`
- `zipimport.new(name,args,kwargs)`
- `zipimport.method(handle,name,args,kwargs)`
- `zipimport.prop(handle,name)`
- `zipimport.dispose(handle)`
- `zipimport.functions()`

## zlib

- `zlib.compress_text(text)`
- `zlib.decompress_text(data)`
- `zlib.call(name,args,kwargs)`
- `zlib.attr(name)`
- `zlib.new(name,args,kwargs)`
- `zlib.method(handle,name,args,kwargs)`
- `zlib.prop(handle,name)`
- `zlib.dispose(handle)`
- `zlib.functions()`

## zoneinfo

- `zoneinfo.now(name)`
- `zoneinfo.call(name,args,kwargs)`
- `zoneinfo.attr(name)`
- `zoneinfo.new(name,args,kwargs)`
- `zoneinfo.method(handle,name,args,kwargs)`
- `zoneinfo.prop(handle,name)`
- `zoneinfo.dispose(handle)`
- `zoneinfo.functions()`
