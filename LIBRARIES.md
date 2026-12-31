# 既存36パッケージ（フレームワーク層含む）。追加204パッケージ（Python標準ライブラリ165モジュール含む）は EXTRA.md を参照してください。合計240パッケージ、2530関数です。
Python標準ライブラリ165モジュール（argparse、tarfile、threading、asyncio、email、ssl、ctypes、pickle等）も汎用ブリッジ＋便利ラッパーで入っています。`pickle.loads` は信頼できるデータ専用です。対応表は MISSING.md を参照してください。

import requests で requests.get(url) などを利用できます。戻り値の text は body、status_code は status と同じ値です。転送やタイムアウトの制限は http と共通です。

import "pkg:名前" as 別名 で導入し、別名.関数名(...) で呼びます。API.md に全関数の引数個数があります。
すべて同期呼び出しです。拡張関数との通信は1リクエスト・1応答それぞれ32MiBまでです。
値は整数、小数、真偽値、UTF-8文字列、配列、文字列キー辞書です。null は Python の None と相互変換されます。
符号付き64ビットを超えるIDは文字列で扱ってください。

## Python と Discord 1.3.0

python.call と discord.register、discord.reply の使い方は V6.md を参照してください。

## Discord

    import "pkg:discord" as bot
    bot.connect(33281)
    let m = bot.next()
    print(m.content)
    bot.close()

- connect(intents) で専用受信スレッドを開始し、next() で人間の新規投稿・スラッシュコマンド・ボタン等の操作を待ちます。intents() で discord.py の Intents 相当の定数表（default / all 含む）、permissions() で権限ビット表が取れます。
- next_event() は全 Gateway イベントを {type, data} で返し、wait_for(type, timeout_ms) は指定イベントだけを待ちます（他は保持され失われません。timeout_ms=0 で無期限）。set_presence、request_members、voice_state も使えます。
- メッセージ: send / send_options（embed・components 等の辞書をそのまま）/ send_embed / send_file（添付）/ reply_message / edit_message / delete_message / bulk_delete / pin / react / typing など。
- サーバー管理: guild / members / kick / ban / roles の作成・付与・剥奪 / channels・threads の作成・削除 / emojis / audit_log / scheduled_events / invites / webhooks（execute_webhook 含む）。
- コマンド: register_options（オプション付き）、commands / create_command / modify_command / delete_command / bulk_commands（guild_id に "" を渡すとグローバル）。応答は reply / defer / followup / edit_reply / delete_reply。
- 部品生成: embed / button / link_button / select / action_row / text_input / modal / option / choice。
- 上記にない操作は api(method, path, data) で任意の Discord API エンドポイントを直接呼べます。429の待機指定が30秒以内の場合に1回だけ再試行します。
- Botフレームワーク層: new_bot(prefix) に on / command / slash_command / component / view / check / cooldown / every（定期タスク）/ add_cog で登録し、run_bot(bot, intents) または run_bot_shards(bot, intents, 数) で実行します。登録関数は新しい bot を返すので再代入してください。ハンドラは ctx => { ... return true } のブロックラムダで書きます。ctx_send / ctx_reply / help_text / convert_value / wait_until もあります。
- 音声: voice_connect(guild_id, channel_id) → voice_play_file(path)（ffmpegでOpus変換、.ogg/.opusは直接）/ voice_pause / voice_resume / voice_stop / voice_wait / voice_record(path, 秒) / voice_recv(timeout_ms) / voice_status / voice_disconnect。DAVE E2EE には davey が必要で、./nexa extras discord で導入します。ffmpeg も必要です（.ogg/.opus再生のみなら不要）。
- Gateway は zlib-stream 圧縮・セッション再開・シャーディング（connect_shards / next_any）に対応。キャッシュは cached_guild / cached_channel / cached_user / cached_member。
- 認証は DISCORD_BOT_TOKEN 環境変数を使います。公式の discord.py とは別のNEXA用実装で、await やデコレータ構文ではなく登録関数と同期呼び出しです。

## 通信

- http.get(url)、post(url,text)、post_json(url,value)、request(method,url,text,headers) は status、body、headers を含む辞書を返します。HTTPエラーでもステータスを確認できます。自動転送なし、受信上限8MiB、タイムアウト15秒です。
- url.encode(text)、decode(text)、query(dict) でURL用の変換をします。
- websocket.open(url) はハンドルを返します。send(handle,text)、recv(handle)、close(handle) を使用します。テキストフレーム用で受信待ちは30秒です。
- tcp.connect(host,port)、udp.connect(host,port) はハンドルを返します。送信は send(handle,text)、終了は close(handle)。TCPは recv(handle,最大バイト数)、UDPは recv(handle)。受信待ちは15秒です。TCPの1回の受信は必ずしも1メッセージ単位ではありません。UTF-8の分割境界には注意してください。

## データとファイル

- json.parse(text)、stringify(value) は JSON と NEXA 値の変換です。
- csv.parse(text)、stringify(rows) は2次元配列とCSVを相互変換します。
- sqlite.execute(path,sql,params) は変更行数、query(path,sql,params) は各行を辞書にした配列を返します。1文ずつコミットし、同じパスの接続を再利用します。データ値には ? と引数配列を使ってください。BLOBは未対応です。
- fs.exists(path)、list(dir)、read_text(path)、write_text(path,text) を使用できます。書き込みは上書きです。
- env.get(name,default)、has(name) は環境変数を参照します。秘密の値は出力しないでください。

## 日常の処理

- strings.upper、lower、trim、length の引数は文字列です。length はUnicodeコードポイント数で、組み込み len のUTF-8バイト数とは異なります。replace(text,old,new)、split(text,separator)、join(separator,array)、contains(text,part)、starts(text,prefix) も使用できます。
- regex.matches(pattern,text) は部分一致の有無、replace(pattern,replacement,text) は置換結果を返します。Python re の形式です。
- collections.sort(array)、reverse(array)、keys(dict)、values(dict)、has(dict,key) を使えます。
- convert.integer(value)、float(value)、text(value) はPythonの変換規則を使います。
- math.sqrt、sin、cos、floor、ceil の引数は数値です。power(base,exponent) は累乗です。
- random.integer(min,max) は両端を含みます。choice(array)、unit() も利用できます。
- time.now() はUnix秒、millis() はミリ秒、iso() はUTC日時、sleep(ms) は指定ミリ秒待機です。
- uuid.v4() はランダムUUIDを文字列で生成します。
- base64.encode(text)、decode(text) はUTF-8テキスト用です。
- hash.sha256(text) はUTF-8データのSHA-256を16進文字列で返します。

## Web（flask / fastapi 1.2.0）
- new_app() に get_route / post_route / route で動的ルートを登録し、run_app(app, port) で起動します。パスパラメータは /hello/<name> 形式、ハンドラは req（method / path / params / query / headers / body）を受け取り、json_response / html_response / text_response / status_response か辞書を返します。demos/web.nx が使用例です。

## Telegram Bot層（1.2.0）
- new_bot() に command / on / callback で登録し、run_polling(bot) で実行します。inline_keyboard / reply_keyboard / ctx_reply_keyboard があります。demos/telegram_bot.nx が使用例です。

## ハンドルの演算子・添字・メソッドとコールバック
- ブリッジのハンドルは演算子（+ - * / % == != < <= > >=）、添字、スライス、属性、メソッド呼び出しがそのまま書けます。例: a + 10、df[df.x > 3]、df.y.sum()。
- NEXAのラムダをPython側コールバックとして渡せます。例: df.apply(row => row[0] * 2, {axis: 1})。末尾の辞書はキーワード引数として渡ります。
- Web / Discord / Telegram のハンドラは並行実行されます。重いハンドラが他のリクエストやイベントを止めません。

## bytes / crypto拡張 / 標準ライブラリ相当（2026-12-31追加）

バイト列は既存cryptoと同じくbase64文字列で受け渡します。

- `bytes`: 文字列/リスト/hex/base64相互変換、struct風 `pack`/`unpack`（`bBhHiIqQfd`、`< > !`、`s`）、`read_u32le`等の整数LE/BE読み書き、連結・スライス・検索・置換・xor
- `crypto` 1.1.0: AES-CBC/ECB/CTR（PKCS7、鍵/IVはbase64、文字列版とbytes版）、JWT HS256 `jwt_sign`/`jwt_verify`/`jwt_decode`
- `hash` 1.2.0: HMAC-MD5/SHA1/SHA512、バイト列ハッシュ/HMAC
- 新規: `secrets`（安全な乱数トークン）、`shlex`、`fnmatch`、`ipaddress`、`compress`（zlib/gzip/bz2/lzma）、`itertools`、`xml`

不足分は [MISSING.md](MISSING.md) にまとめています。
