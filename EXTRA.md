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
