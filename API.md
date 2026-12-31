# ライブラリ関数一覧

各行は import "pkg:名前" as 別名 で読み込めます。a, b, c, d は引数の順序を示します。
discord は REST の主要操作に加え、api(method,path,data) で任意の Discord API エンドポイントを呼べます。

## python

- `python.call(a, b)`
- `python.call_kwargs(a, b, c)`
- `python.allowed()`

## tcp

- `tcp.connect(a, b)`
- `tcp.send(a, b)`
- `tcp.recv(a, b)`
- `tcp.close(a)`
- `tcp.send_base64(a, b)`
- `tcp.recv_base64(a, b)`
- `tcp.set_timeout(a, b)`
- `tcp.listen(a)`
- `tcp.accept(a)`
- `tcp.client_recv(a)`
- `tcp.client_send(a, b)`
- `tcp.client_close(a)`
- `tcp.stop_server()`

## udp

- `udp.connect(a, b)`
- `udp.send(a, b)`
- `udp.recv(a)`
- `udp.close(a)`
- `udp.send_base64(a, b)`
- `udp.recv_base64(a)`
- `udp.set_timeout(a, b)`

## discord

- `discord.Bot(a)`
- `discord.bot(a)`
- `discord.me()`
- `discord.send(a, b)`
- `discord.recent(a, b)`
- `discord.channel(a)`
- `discord.connect(a)`
- `discord.next()`
- `discord.close()`
- `discord.payload(a)`
- `discord.register(a, b, c, d)`
- `discord.reply(a, b)`
- `discord.api(a, b, c)`
- `discord.next_event()`
- `discord.wait_for(a, b)`
- `discord.intents()`
- `discord.permissions()`
- `discord.send_options(a, b)`
- `discord.send_embed(a, b)`
- `discord.send_file(a, b, c)`
- `discord.reply_message(a, b, c)`
- `discord.message(a, b)`
- `discord.edit_message(a, b, c)`
- `discord.edit_options(a, b, c)`
- `discord.delete_message(a, b)`
- `discord.bulk_delete(a, b)`
- `discord.pin(a, b)`
- `discord.unpin(a, b)`
- `discord.pins(a)`
- `discord.react(a, b, c)`
- `discord.remove_reaction(a, b, c)`
- `discord.reactions(a, b, c)`
- `discord.clear_reactions(a, b)`
- `discord.crosspost(a, b)`
- `discord.typing(a)`
- `discord.modify_channel(a, b)`
- `discord.delete_channel(a)`
- `discord.guild_channels(a)`
- `discord.create_channel(a, b)`
- `discord.channel_invites(a)`
- `discord.create_invite(a, b)`
- `discord.create_thread(a, b)`
- `discord.thread_from_message(a, b, c)`
- `discord.join_thread(a)`
- `discord.leave_thread(a)`
- `discord.thread_members(a)`
- `discord.add_thread_member(a, b)`
- `discord.remove_thread_member(a, b)`
- `discord.active_threads(a)`
- `discord.archived_threads(a)`
- `discord.guild(a)`
- `discord.modify_guild(a, b)`
- `discord.guild_preview(a)`
- `discord.members(a, b)`
- `discord.member(a, b)`
- `discord.modify_member(a, b, c)`
- `discord.kick(a, b)`
- `discord.ban(a, b, c)`
- `discord.unban(a, b)`
- `discord.bans(a)`
- `discord.prune_count(a, b)`
- `discord.roles(a)`
- `discord.create_role(a, b)`
- `discord.modify_role(a, b, c)`
- `discord.delete_role(a, b)`
- `discord.add_role(a, b, c)`
- `discord.remove_role(a, b, c)`
- `discord.emojis(a)`
- `discord.emoji(a, b)`
- `discord.create_emoji(a, b)`
- `discord.modify_emoji(a, b, c)`
- `discord.delete_emoji(a, b)`
- `discord.stickers(a)`
- `discord.audit_log(a, b)`
- `discord.scheduled_events(a)`
- `discord.create_scheduled_event(a, b)`
- `discord.modify_scheduled_event(a, b, c)`
- `discord.delete_scheduled_event(a, b)`
- `discord.welcome_screen(a)`
- `discord.widget(a)`
- `discord.vanity(a)`
- `discord.integrations(a)`
- `discord.user(a)`
- `discord.modify_me(a)`
- `discord.my_guilds()`
- `discord.dm(a)`
- `discord.connections()`
- `discord.create_webhook(a, b)`
- `discord.webhooks(a)`
- `discord.guild_webhooks(a)`
- `discord.webhook(a)`
- `discord.modify_webhook(a, b)`
- `discord.delete_webhook(a)`
- `discord.execute_webhook(a, b, c, d)`
- `discord.invite(a)`
- `discord.delete_invite(a)`
- `discord.commands(a, b)`
- `discord.create_command(a, b, c)`
- `discord.modify_command(a, b, c, d)`
- `discord.delete_command(a, b, c)`
- `discord.bulk_commands(a, b, c)`
- `discord.register_options(a, b, c, d, e)`
- `discord.defer(a, b)`
- `discord.followup(a, b)`
- `discord.followup_options(a, b)`
- `discord.edit_reply(a, b)`
- `discord.delete_reply(a)`
- `discord.embed(a, b, c)`
- `discord.button(a, b, c)`
- `discord.link_button(a, b)`
- `discord.select(a, b)`
- `discord.action_row(a)`
- `discord.text_input(a, b, c)`
- `discord.modal(a, b, c)`
- `discord.option(a, b, c, d)`
- `discord.choice(a, b)`
- `discord.set_presence(a, b, c)`
- `discord.request_members(a, b, c)`
- `discord.voice_state(a, b, c, d)`
- `discord.connect_shards(a, b)`
- `discord.next_any()`
- `discord.next_any_timeout(a)`
- `discord.next_timeout(a)`
- `discord.next_event_timeout(a)`
- `discord.reply_options(a, b)`
- `discord.reply_ephemeral(a, b)`
- `discord.update_message(a, b)`
- `discord.update_options(a, b)`
- `discord.defer_update(a)`
- `discord.respond_modal(a, b)`
- `discord.autocomplete(a, b)`
- `discord.send_files(a, b, c)`
- `discord.history(a, b, c)`
- `discord.cached_guild(a)`
- `discord.cached_channel(a)`
- `discord.cached_user(a)`
- `discord.cached_member(a, b)`
- `discord.cache_stats()`
- `discord.cache_clear()`
- `discord.voice_connect(a, b)`
- `discord.voice_disconnect()`
- `discord.voice_status()`
- `discord.voice_play_file(a)`
- `discord.voice_pause()`
- `discord.voice_resume()`
- `discord.voice_stop()`
- `discord.voice_is_playing()`
- `discord.voice_wait()`
- `discord.voice_speaking(a)`
- `discord.voice_record(a, b)`
- `discord.voice_recv(a)`
- `discord.voice_users()`
- `discord.oauth_url(a, b, c)`
- `discord.oauth_token(a, b, c, d)`


Botフレームワーク層: new_bot / on / command / slash_command / component / view / check / cooldown / every / add_cog / help_text / ctx_send / ctx_reply / convert_value / wait_until / run_bot / run_bot_shards

## http

- `http.get(a)`
- `http.post(a, b)`
- `http.post_json(a, b)`
- `http.request(a, b, c, d)`
- `http.head(a)`
- `http.put(a, b)`
- `http.patch(a, b)`
- `http.delete(a)`
- `http.get_headers(a, b)`
- `http.request_json(a, b, c, d)`
- `http.download(a, b)`
- `http.session_get(a, b)`
- `http.session_post(a, b, c)`
- `http.session_request(a, b, c, d, e)`
- `http.session_cookies(a)`
- `http.session_clear(a)`
- `http.basic_auth(a, b)`
- `http.post_multipart(a, b, c)`
- `http.stream_to_file(a, b)`
- `http.retry_get(a, b)`

## websocket

- `websocket.open(a)`
- `websocket.send(a, b)`
- `websocket.recv(a)`
- `websocket.close(a)`
- `websocket.ping(a)`
- `websocket.serve(a)`
- `websocket.next_event(a)`
- `websocket.send_to(a, b)`
- `websocket.broadcast(a)`
- `websocket.close_client(a)`
- `websocket.stop_server()`
- `websocket.clients()`

## json

- `json.parse(a)`
- `json.stringify(a)`
- `json.pretty(a)`
- `json.valid(a)`
- `json.parse_or(a, b)`
- `json.read_file(a)`
- `json.write_file(a, b)`
- `json.get_path(a, b)`
- `json.merge(a, b)`
- `json.loads(a)`
- `json.dumps(a)`

## sqlite

- `sqlite.execute(a, b, c)`
- `sqlite.query(a, b, c)`
- `sqlite.execute_many(a, b, c)`
- `sqlite.scalar(a, b, c)`
- `sqlite.last_id(a)`
- `sqlite.tables(a)`
- `sqlite.columns(a, b)`
- `sqlite.begin(a)`
- `sqlite.commit(a)`
- `sqlite.rollback(a)`
- `sqlite.backup(a, b)`
- `sqlite.vacuum(a)`

## strings

- `strings.upper(a)`
- `strings.lower(a)`
- `strings.trim(a)`
- `strings.replace(a, b, c)`
- `strings.split(a, b)`
- `strings.join(a, b)`
- `strings.length(a)`
- `strings.contains(a, b)`
- `strings.starts(a, b)`
- `strings.ends(a, b)`
- `strings.count(a, b)`
- `strings.index(a, b)`
- `strings.title(a)`
- `strings.capitalize(a)`
- `strings.swapcase(a)`
- `strings.reverse(a)`
- `strings.repeat(a, b)`
- `strings.lines(a)`
- `strings.words(a)`
- `strings.pad_left(a, b, c)`
- `strings.pad_right(a, b, c)`
- `strings.center(a, b, c)`
- `strings.zfill(a, b)`
- `strings.is_digit(a)`
- `strings.is_alpha(a)`
- `strings.is_alnum(a)`
- `strings.is_space(a)`
- `strings.remove_prefix(a, b)`
- `strings.remove_suffix(a, b)`
- `strings.strip_chars(a, b)`

## time

- `time.now()`
- `time.millis()`
- `time.sleep(a)`
- `time.iso()`
- `time.date()`
- `time.monotonic()`
- `time.format(a, b)`
- `time.parse(a, b)`
- `time.from_unix(a)`
- `time.format_tz(a, b, c)`
- `time.parse_tz(a, b, c)`
- `time.now_tz(a)`
- `time.parts(a, b)`
- `time.add_days(a, b)`
- `time.weekday(a, b)`
- `time.time()`
- `time.strftime(a, b)`
- `time.strptime(a, b)`

## random

- `random.integer(a, b)`
- `random.choice(a)`
- `random.unit()`
- `random.seed(a)`
- `random.float_range(a, b)`
- `random.shuffle(a)`
- `random.sample(a, b)`
- `random.choices(a, b)`
- `random.boolean(a)`
- `random.bytes_base64(a)`
- `random.gauss(a, b)`
- `random.randint(a, b)`
- `random.random()`
- `random.uniform(a, b)`

## uuid

- `uuid.v4()`
- `uuid.v1()`
- `uuid.v3(a, b)`
- `uuid.v5(a, b)`
- `uuid.valid(a)`
- `uuid.nil()`

## base64

- `base64.encode(a)`
- `base64.decode(a)`
- `base64.url_encode(a)`
- `base64.url_decode(a)`
- `base64.hex_to_base64(a)`
- `base64.base64_to_hex(a)`

## hash

- `hash.sha256(a)`
- `hash.md5(a)`
- `hash.sha1(a)`
- `hash.sha224(a)`
- `hash.sha384(a)`
- `hash.sha512(a)`
- `hash.sha3_256(a)`
- `hash.blake2b(a)`
- `hash.hmac_sha256(a, b)`
- `hash.file_sha256(a)`
- `hash.hmac_md5(a, b)`
- `hash.hmac_sha1(a, b)`
- `hash.hmac_sha512(a, b)`
- `hash.hash_bytes(a, b)`
- `hash.hmac_bytes(a, b, c)`

## url

- `url.encode(a)`
- `url.decode(a)`
- `url.query(a)`
- `url.parse(a)`
- `url.join(a, b)`
- `url.host(a)`
- `url.path(a)`
- `url.query_parse(a)`

## env

- `env.get(a, b)`
- `env.has(a)`
- `env.set(a, b)`
- `env.unset(a)`
- `env.keys()`

## fs

- `fs.exists(a)`
- `fs.list(a)`
- `fs.read_text(a)`
- `fs.write_text(a, b)`
- `fs.is_file(a)`
- `fs.is_dir(a)`
- `fs.mkdir(a)`
- `fs.remove(a)`
- `fs.rename(a, b)`
- `fs.copy(a, b)`
- `fs.append_text(a, b)`
- `fs.size(a)`
- `fs.stat(a)`
- `fs.walk(a)`
- `fs.read_lines(a)`
- `fs.write_lines(a, b)`
- `fs.home()`
- `fs.cwd()`
- `fs.read_bytes_base64(a)`
- `fs.write_bytes_base64(a, b)`
- `fs.temp_dir()`

## math

- `math.sqrt(a)`
- `math.sin(a)`
- `math.cos(a)`
- `math.floor(a)`
- `math.ceil(a)`
- `math.power(a, b)`
- `math.pi()`
- `math.e()`
- `math.tau()`
- `math.abs(a)`
- `math.clamp(a, b, c)`
- `math.round(a, b)`
- `math.trunc(a)`
- `math.log(a)`
- `math.log10(a)`
- `math.log2(a)`
- `math.exp(a)`
- `math.tan(a)`
- `math.asin(a)`
- `math.acos(a)`
- `math.atan(a)`
- `math.atan2(a, b)`
- `math.sinh(a)`
- `math.cosh(a)`
- `math.tanh(a)`
- `math.degrees(a)`
- `math.radians(a)`
- `math.gcd(a, b)`
- `math.lcm(a, b)`
- `math.is_nan(a)`
- `math.is_inf(a)`
- `math.sign(a)`
- `math.sum(a)`
- `math.mean(a)`
- `math.min(a)`
- `math.max(a)`
- `math.factorial(a)`
- `math.comb(a, b)`
- `math.perm(a)`
- `math.hypot(a, b)`
- `math.fsum(a)`
- `math.prod(a)`
- `math.isclose(a, b)`

## convert

- `convert.integer(a)`
- `convert.float(a)`
- `convert.text(a)`
- `convert.boolean(a)`
- `convert.hex(a)`
- `convert.binary(a)`
- `convert.octal(a)`
- `convert.from_hex(a)`
- `convert.from_binary(a)`
- `convert.from_octal(a)`

## collections

- `collections.sort(a)`
- `collections.reverse(a)`
- `collections.keys(a)`
- `collections.values(a)`
- `collections.has(a, b)`
- `collections.unique(a)`
- `collections.count(a, b)`
- `collections.flatten(a)`
- `collections.chunk(a, b)`
- `collections.enumerate(a)`
- `collections.sort_by_key(a, b)`
- `collections.group_by_key(a, b)`
- `collections.get(a, b, c)`
- `collections.merge(a, b)`
- `collections.pick(a, b)`
- `collections.omit(a, b)`
- `collections.entries(a)`
- `collections.from_entries(a)`
- `collections.contains(a, b)`
- `collections.index_of(a, b)`
- `collections.min(a)`
- `collections.max(a)`
- `collections.sum(a)`

## csv

- `csv.parse(a)`
- `csv.stringify(a)`
- `csv.parse_dicts(a)`
- `csv.stringify_dicts(a, b)`
- `csv.read_file(a)`
- `csv.write_file(a, b)`
- `csv.parse_delim(a, b)`
- `csv.stringify_delim(a, b)`
- `csv.read_dicts_file(a)`
- `csv.write_dicts_file(a, b, c)`
- `csv.loads(a)`
- `csv.dumps(a)`

## regex

- `regex.matches(a, b)`
- `regex.replace(a, b, c)`
- `regex.find_all(a, b)`
- `regex.find(a, b)`
- `regex.split(a, b)`
- `regex.full_match(a, b)`
- `regex.escape(a)`
- `regex.count(a, b)`
- `regex.groups(a, b)`
- `regex.named_groups(a, b)`
- `regex.find_iter(a, b)`
- `regex.search(a, b)`
- `regex.match(a, b)`
- `regex.sub(a, b, c)`
- `regex.findall(a, b)`
- `regex.fullmatch(a, b)`

## process

- `process.run(a, b, c)`
- `process.spawn(a, b)`
- `process.poll(a)`
- `process.wait(a, b)`
- `process.kill(a)`
- `process.which(a)`

## crypto

- `crypto.random_bytes(a)`
- `crypto.random_key()`
- `crypto.pbkdf2(a, b, c)`
- `crypto.compare(a, b)`
- `crypto.xchacha_encrypt(a, b)`
- `crypto.xchacha_decrypt(a, b)`
- `crypto.aes_gcm_encrypt(a, b)`
- `crypto.aes_gcm_decrypt(a, b)`
- `crypto.rsa_keypair(a)`
- `crypto.rsa_sign(a, b)`
- `crypto.rsa_verify(a, b, c)`
- `crypto.aes_cbc_encrypt(a, b, c)`
- `crypto.aes_cbc_decrypt(a, b, c)`
- `crypto.aes_cbc_encrypt_bytes(a, b, c)`
- `crypto.aes_cbc_decrypt_bytes(a, b, c)`
- `crypto.aes_ecb_encrypt(a, b)`
- `crypto.aes_ecb_decrypt(a, b)`
- `crypto.aes_ecb_encrypt_bytes(a, b)`
- `crypto.aes_ecb_decrypt_bytes(a, b)`
- `crypto.aes_ctr_encrypt(a, b, c)`
- `crypto.aes_ctr_decrypt(a, b, c)`
- `crypto.aes_ctr_encrypt_bytes(a, b, c)`
- `crypto.aes_ctr_decrypt_bytes(a, b, c)`
- `crypto.jwt_sign(a, b)`
- `crypto.jwt_verify(a, b)`
- `crypto.jwt_decode(a)`

## logging

- `logging.set_level(a)`
- `logging.set_file(a)`
- `logging.debug(a)`
- `logging.info(a)`
- `logging.warn(a)`
- `logging.error(a)`

## args

- `args.parse(a, b)`
- `args.argv()`

## tasks

- `tasks.submit(a, b, c)`
- `tasks.done(a)`
- `tasks.result(a)`
- `tasks.wait(a, b)`
- `tasks.sleep(a)`

## bytes

- `bytes.from_string(a)`
- `bytes.to_string(a)`
- `bytes.from_list(a)`
- `bytes.to_list(a)`
- `bytes.from_hex(a)`
- `bytes.to_hex(a)`
- `bytes.from_base64(a)`
- `bytes.to_base64(a)`
- `bytes.length(a)`
- `bytes.concat(a)`
- `bytes.slice(a, b, c)`
- `bytes.get(a, b)`
- `bytes.find(a, b)`
- `bytes.contains(a, b)`
- `bytes.replace(a, b, c)`
- `bytes.repeat(a, b)`
- `bytes.reverse(a)`
- `bytes.zero(a)`
- `bytes.xor(a, b)`
- `bytes.pack(a, b)`
- `bytes.unpack(a, b)`
- `bytes.calcsize(a)`
- `bytes.read_int(a, b, c, d, e)`
- `bytes.write_int(a, b, c, d)`
- `bytes.read_u8(a, b)`
- `bytes.write_u8(a)`
- `bytes.read_i8(a, b)`
- `bytes.write_i8(a)`
- `bytes.read_u16le(a, b)`
- `bytes.write_u16le(a)`
- `bytes.read_u16be(a, b)`
- `bytes.write_u16be(a)`
- `bytes.read_i16le(a, b)`
- `bytes.write_i16le(a)`
- `bytes.read_u32le(a, b)`
- `bytes.write_u32le(a)`
- `bytes.read_u32be(a, b)`
- `bytes.write_u32be(a)`
- `bytes.read_i32le(a, b)`
- `bytes.write_i32le(a)`
- `bytes.read_i32be(a, b)`
- `bytes.write_i32be(a)`
- `bytes.read_u64le(a, b)`
- `bytes.write_u64le(a)`
- `bytes.read_u64be(a, b)`
- `bytes.write_u64be(a)`
- `bytes.read_i64le(a, b)`
- `bytes.write_i64le(a)`

## secrets

- `secrets.token_hex(a)`
- `secrets.token_urlsafe(a)`
- `secrets.token_bytes(a)`
- `secrets.randbelow(a)`
- `secrets.choice(a)`
- `secrets.compare_digest(a, b)`

## shlex

- `shlex.split(a)`
- `shlex.join(a)`
- `shlex.quote(a)`

## fnmatch

- `fnmatch.match(a, b)`
- `fnmatch.filter(a, b)`
- `fnmatch.translate(a)`

## ipaddress

- `ipaddress.parse(a)`
- `ipaddress.network(a)`
- `ipaddress.is_private(a)`
- `ipaddress.is_loopback(a)`
- `ipaddress.version(a)`
- `ipaddress.contains(a, b)`

## compress

- `compress.zlib_compress(a)`
- `compress.zlib_decompress(a)`
- `compress.gzip_compress(a)`
- `compress.gzip_decompress(a)`
- `compress.bz2_compress(a)`
- `compress.bz2_decompress(a)`
- `compress.lzma_compress(a)`
- `compress.lzma_decompress(a)`

## itertools

- `itertools.permutations(a, b)`
- `itertools.combinations(a, b)`
- `itertools.product(a, b)`
- `itertools.chain(a, b)`
- `itertools.accumulate(a)`
- `itertools.pairwise(a)`
- `itertools.repeat(a, b)`

## xml

- `xml.parse(a)`
- `xml.escape(a)`
- `xml.unescape(a)`

## requests

- `requests.get(url)`
- `requests.post(url, body)`
- `requests.post_json(url, data)`
- `requests.request(method, url, body, headers)`
- `requests.head(url)`
- `requests.put(url, body)`
- `requests.patch(url, body)`
- `requests.delete(url)`
- `requests.get_headers(url, headers)`
- `requests.request_json(method, url, data, headers)`

戻り値には status、status_code、body、text、headers が入ります。
