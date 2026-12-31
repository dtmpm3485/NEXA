# NEXA 使い方ガイド

NEXA は「Python並みの書きやすさ、C++並みの速さ、Lua並みの軽さ」を目指す自作プログラミング言語です。
本体はC++17実装の単体バイナリ（約0.5MB、待機時メモリ実質約1.25MB）で、240パッケージ・2530関数のライブラリが付属します。

- [インストール](#インストール)
- [ターミナルでの使い方](#ターミナルでの使い方)
- [最初のプログラム](#最初のプログラム)
- [言語の基本](#言語の基本)
- [パッケージの使い方](#パッケージの使い方)
- [Discord Bot](#discord-bot)
- [Telegram Bot](#telegram-bot)
- [Webアプリ](#webアプリ)
- [numpy / pandas](#numpy--pandas)
- [プロジェクト作成とパッケージ管理](#プロジェクト作成とパッケージ管理)
- [実行ファイル化（build）](#実行ファイル化build)
- [VS Code](#vs-code)
- [よくあるエラー](#よくあるエラー)

## インストール

### 自動判別インストーラ（推奨）

Linux / macOS / Android（Termux）:

```bash
curl -fsSL https://raw.githubusercontent.com/dtmpm3485/NEXA/main/install.sh | sh
```

Windows（PowerShell）:

```powershell
irm https://raw.githubusercontent.com/dtmpm3485/NEXA/main/install.ps1 | iex
```

OSとCPUを自動判別して、合うビルドをダウンロードします。
Linux/macOSでは `~/.local/bin/nexa`、Termuxでは `$PREFIX/bin/nexa`、Windowsでは `%USERPROFILE%\.nexa\NEXA` に入り、PATHにも追加されます。
新しいターミナルを開いて `nexa --help` が出れば完了です。

### 手動インストール

[Releases](https://github.com/dtmpm3485/NEXA/releases) から自分の環境のzipをダウンロードして展開します。

| 環境 | zip |
|---|---|
| Linux x86_64 | `nexa-linux-x64.zip` |
| Linux ARM64 | `nexa-linux-arm64.zip` |
| macOS Apple Silicon | `nexa-macos-arm64.zip` |
| macOS Intel | `nexa-macos-x64.zip` |
| Windows x64 | `nexa-windows-x64.zip` |
| Android / Termux（ARM64） | `nexa-android.zip` |
| Android / Termux（ARMv7） | `nexa-android-armv7a.zip` |

展開したフォルダの中で使います。実行ファイルの隣に `tools` と `registry` が必要なので、フォルダごと置いてください。

```bash
cd NEXA
chmod +x nexa
./nexa --help
```

Windowsは `nexa.exe --help` です。未署名のため、WindowsではSmartScreen警告、macOSでは「開発元を確認できません」が出る場合があります。
macOSは右クリック→「開く」、または `xattr -d com.apple.quarantine nexa` で解除できます。

### Pythonについて

素の言語機能（変数・関数・クラス・非同期など）はPythonなしで動きます。
`pkg:` パッケージ（discord、numpy、flaskなど）を使う場合だけ Python 3 が必要です。

- Termux: `pkg install python`
- Windows: python.org からインストールし、`python.exe` がPATHにある状態にする
- macOS / Linux: `python3` が入っていればOK

追加ライブラリ（numpyなど）は `nexa extras` で入れます（後述）。

## ターミナルでの使い方

```bash
nexa file.nx            # ファイルを実行
nexa run file.nx        # 同じ
nexa check file.nx      # 実行せず構文チェックだけ
nexa repl               # 対話モード（1行ずつ試せる）
nexa new myapp          # 新規プロジェクト作成
nexa build file.nx -o app   # 単体実行ファイルに変換
nexa test               # テスト実行
nexa fmt file.nx        # 整形
nexa --help             # ヘルプ
nexa --version          # バージョン
```

パッケージ管理:

```bash
nexa init                       # プロジェクト初期化
nexa search discord             # パッケージ検索
nexa list                       # 導入済み一覧
nexa install discord            # インストール
nexa install discord@^1.0.0     # バージョン指定
nexa install --github owner/repo  # GitHubから直接
nexa update                     # 更新
nexa remove discord             # 削除
nexa extras numpy pandas        # Python側の追加ライブラリを導入
```

オプション:

```bash
nexa file.nx --frozen     # ロックファイルどおりに実行（再現性重視）
nexa file.nx -I ./lib     # importの検索パスを追加
```

## 最初のプログラム

`hello.nx` を作ります。

```nexa
print("こんにちは、NEXA")
let name = "世界"
print("こんにちは、{name}")
```

```bash
nexa hello.nx
```

文字列の中の `{name}` は変数の中身に置き換わります（文字列補間）。

## 言語の基本

### 変数と型

```nexa
let age = 18          // 変更できる変数
const rate = 20       // 定数
age = 19
print(age, rate)
```

型は自動で決まります。整数・小数・真偽値・文字列・配列・辞書が基本です。

```nexa
let n = 255
print(n.hex)          // 0xff（変換プロパティ）
print("42".int + 1)   // 43
print(3.14.str)       // "3.14"
```

### 条件分岐

```nexa
let age = 18
print("成人" if age >= 18 else "未成年")

if age >= 20 {
    print("二十歳以上")
} else if age >= 18 {
    print("成人")
} else {
    print("未成年")
}
```

### ループ

```nexa
for i in 1..=10 {          // 1から10まで（含む）
    print(i)
}
for i in 1..10 { }         // 1から9まで（含まない）
let items = ["りんご", "みかん"]
for item in items {
    print(item)
}
let count = 0
while count < 3 {
    count = count + 1
}
```

確率分岐 `chance` もあります。

```nexa
const rate = 20
let hits = []
for i in 1..=10 {
    chance rate% { hits.push(i) }
}
print("会心の一撃は{hits.len}回", hits)
```

### 配列と辞書

```nexa
let a = [3, 1, 2]
a.push(4)
print(a.len, a[0], a[-1])     // 4 3 4（負の添字は後ろから）
print(a.sort)                 // 並び替え
print(a[1..3])                // スライス

let user = {name: "あ", age: 18}
print(user.name, user["age"])
print(user.contains("name"))  // true
print(user.keys)
```

多重代入・入れ替え・展開:

```nexa
let a, b = 10, 20
a, b = b, a
print(a, b)                   // 20 10
```

### 関数とラムダ

```nexa
fn greet(name, suffix = "!") {
    return "こんにちは、{name}{suffix}"
}
print(greet("世界"))
print(greet("NEXA", "。"))

let double = x => x * 2
print(double(21))             // 42

let nums = [1, 2, 3]
print(nums.map(x => x * 10))
```

ブロックラムダ（複数行）:

```nexa
let handler = m => {
    print(m)
    return true
}
```

### クラス

```nexa
class Point:
    let x: i64
    let y: i64
    def sum(self):
        return self.x + self.y

let p = Point(3, 4)
print(p.sum())
```

継承は `class Dog: Animal:`（波括弧形式では `class Dog: Animal { ... }`）。
フィールドは `let 名前: 型` で宣言し、コンストラクタ引数はフィールド順です。

### 例外

```nexa
try:
    raise ValueError("bad")
except KeyError:
    print("key")
except ValueError as e:
    print("value", e, e.type)   # e.type は "ValueError"
finally:
    print("fin")
```

- 組み込み例外型: `ValueError` / `TypeError` / `KeyError` / `IndexError` /
  `ZeroDivisionError` / `RuntimeError` / `OSError`（`IOError`）/ `NameError` /
  `AttributeError` / `Exception` など。`except (ValueError, KeyError):` の複数指定、
  `except:`（全捕捉）、節内での `raise`（再送出）も使えます
- ランタイムエラーにも型が付きます（ゼロ除算→`ZeroDivisionError`、
  キー無し→`KeyError`、添字範囲外→`IndexError`、型不一致→`TypeError`）。
  Pythonホスト側の例外も型名を引き継ぎます
- 旧来の `try { ... } catch e { ... }` も使えます（`e` はメッセージ文字列）
- 注意: `finally` は正常終了と例外時に実行されます。`return` / `break` /
  `continue` で抜けた場合は実行されません

### 非同期

```nexa
async fn work(n) {
    sleep_ms(300)
    return n * 2
}
let t1 = work(1)
let t2 = work(2)
print(await t1, await t2)     // 並行に走る
```

`NEXA_THREADS` 環境変数でワーカー数（1〜32、既定4）を変えられます。

### モジュール

```nexa
import "lib/util.nx" as util
print(util.add(1, 2))
```

import文はファイルの先頭に書きます。

## Python表記

Pythonと同じ書き方が使えます。

```nexa
import json
import re
import random

def greet(name) {
    if name == None { return "名無し" }
    elif name == "x" { return "エックス" }
    else { return "こんにちは " + name }
}
print(True and not False, len([1, 2, 3]), str(42))
print(json.loads(json.dumps({a: 1})).a)
print(re.search("l+", "hello"), random.randint(1, 6))
```

- `def` / `elif` / `True` / `False` / `None` / `and` / `or` / `not`
- **インデントブロック**: `def f(x):` / `if cond:` / `for x in xs:` / `while cond:` /
  `try:` / `except:` / `finally:` / `class X:` / `with expr as name:` の後に字下げ。
  既存の `{}` ブロックと混在できます。タブは8カラムとして数えます
- **デコレータ**: `@bot.command("ping")` のように `def` の直前に書けます。
  戻り値が呼び出し可能でなければ元の関数を保持するので、登録系デコレータ
  （discord / telegram / flask / fastapi）もそのまま使えます
- **`lambda x: expr`**（複数引数・定数のデフォルト引数対応）
- **`bytes` 型**: `b"abc"`、`bytes([65, 66])`、`bytes("hi")`、添字で整数、
  スライスでbytes、`+` 連結、`.hex()`、`.decode()`、文字列の `.encode()`、
  `type(b)` は `"bytes"`。既存の `pkg:bytes`（base64文字列）と相互運用できます
- **`with` 文**: ブロック終了時に `close` / `dispose` があれば呼びます
  （例外時も。`return` で抜けた場合は呼ばれません）
- **ジェネレータ**: 関数内の `yield` でジェネレータになります。
  `next(g)` / `next(g, 既定値)` / `list(g)` / `for v in g:` が使えます
  （`for` は有限分を実体化します。無限ジェネレータは `next` で回してください）
- `pass` / `assert 条件, "メッセージ"` / `#` コメント / `'単一引用符'` 文字列

```nexa
import discord
let bot = discord.Bot("!")

@bot.command("ping")
def ping(ctx):
    ctx.reply("Pong!")

def squares(n):
    i = 0
    while i < n:
        yield i * i
        i = i + 1

print(list(squares(4)))        # [0, 1, 4, 9]
let b = b"abc" + "d".encode()
print(b, b[1], b.decode())     # b'abcd' 98 abcd
```
- `import discord` 形式（`import "pkg:discord" as discord` と同じ）。`re`→regex、`os`→env、`sys`→system、`sqlite3`→sqlite、`subprocess`→process、`pathlib`→path、`datetime`→date、`urllib`→url も変換されます
- 関数名もPython式: `json.loads/dumps`、`re.search/match/sub/findall`、`random.randint/random/uniform`、`time.time/strftime/strptime`

## パッケージの使い方

`pkg:` で付属パッケージを読み込みます。240パッケージ・2530関数あります。
全一覧は [LIBRARIES.md](LIBRARIES.md)、関数リファレンスは [API.md](API.md) を見てください。

```nexa
import "pkg:math" as math
import "pkg:json" as json
import "pkg:fs" as fs
import "pkg:http" as http

print(math.sqrt(144))                       // 12
let data = json.parse("{\"a\": 1}")
print(data.a)
fs.write("out.txt", "hello")
let res = http.get("https://example.com")
print(res.status)
```

主なパッケージ:

| 分野 | パッケージ |
|---|---|
| 基本 | math, strings, collections, time, random, regex, json, csv, fs, path, env |
| ネット | http, requests, websocket, tcp, udp, url, discord, telegram |
| Web | flask, fastapi |
| データ | numpy, pandas, scipy, plot, excel, sqlite, mysql, yaml |
| 画像・ゲーム | pillow, pygame, gui, audio, browser |
| その他 | process（外部コマンド）, crypto（暗号）, logging, args（引数解析）, tasks（並行実行）, zip, gzip |

Python製ライブラリ（numpy等）は初回に導入が必要です。

### Python標準ライブラリ

Python 3.12の公開標準モジュールは、廃止済み・内部専用を除いて全部入っています（165モジュール）。
`import argparse` のようにPython名そのままで読み込めます。サブモジュールは
`http_client`、`urllib_request`、`concurrent_futures`、`xml_etree` のように `_` 区切りの名前です。
`re` / `os` / `sys` / `sqlite3` / `subprocess` / `pathlib` / `datetime` / `urllib` は従来パッケージへの
変換が優先されるので、本家モジュールそのものが要る場合は `import "pkg:os" as pyos` の形で読み込んでください。

各モジュールは汎用ブリッジ（`call` / `attr` / `new` / `method` / `prop` / `dispose` / `functions`）で
本家の関数・クラスに届き、よく使うものには便利ラッパーも付いています。

```nexa
import argparse
import tarfile
import threading
let spec = {}
spec["--name"] = {}
print(argparse.parse(spec, ["--name", "nexa"]).name)
print(tarfile.names("archive.tar.gz"))
```

注意: `pickle.loads` は信頼できないデータに使うと任意コード実行の危険があります。
自分で作ったデータだけに使ってください。`marshal` も同様です。
対応表と対象外の理由は [MISSING.md](MISSING.md) を見てください。

```bash
nexa extras numpy pandas pillow
```

## Discord Bot

discord.pyと同じ書き方で書けます。

```nexa
import "pkg:discord" as discord

let bot = discord.Bot("!")

bot.command("ping", ctx => ctx.reply("Pong!"))
bot.command("echo", ctx => ctx.reply(ctx.args.join(" ")))
bot.slash_command("hello", "挨拶する", ctx => ctx.reply("こんにちは！"))
bot.event("message", m => {
    if m.content == "おはよう" { m.reply("おはようございます") }
    return true
})
bot.every(3600, ctx => { print("稼働中") return true })

bot.run()
```

- トークンは環境変数 `DISCORD_BOT_TOKEN`、または `bot.run("トークン")`
- `ctx.reply(文字列)` / `ctx.send(文字列)`、`ctx.args`（引数配列）、`ctx.options`（スラッシュの引数）、`ctx.author_id`、`ctx.channel_id`
- スラッシュコマンドは起動時に自動登録されます
- 音声（ボイスチャンネル再生・録音）を使う場合は `nexa extras discord` が必要です

低レベルAPIも使えます: メッセージ編集・削除・リアクション・embed・ボタン・セレクト・モーダル・スレッド・ロール・kick/ban・Webhook・履歴取得・キャッシュ・シャーディングなど。任意のエンドポイントは `discord.api(method, path, data)` で叩けます。

## Telegram Bot

```nexa
import telegram

let bot = telegram.Bot()
bot.command("start", ctx => ctx.reply("はじめまして"))
bot.on("message", m => m.reply(m.text))
bot.run_polling()
```

トークンは環境変数 `TELEGRAM_BOT_TOKEN` です。`ctx.reply / ctx.send / ctx.args / ctx.chat_id` が使えます。

## Webアプリ

Flask / FastAPI と同じ書き方です。辞書を返すとJSON、文字列を返すとHTMLになります。

```nexa
import flask

let app = flask.Flask("app")
app.get("/hello/<name>", req => { return {hello: req.params.name, q: req.query} })
app.post("/echo", req => req.body)
app.run(8000)
```

```bash
nexa app.nx
curl "http://127.0.0.1:8000/hello/nexa?x=1"
```

`req.params / req.query / req.body / req.method / req.headers`、`req.json()` が使えます。
パスパラメータは `<name>` 形式です（`{name}` は文字列補間と衝突するため）。

## numpy / pandas

ブリッジハンドルに演算子・添字・メソッドがそのまま使えます。

```nexa
import "pkg:numpy" as np
import "pkg:pandas" as pd

let a = np.new("array", [[1, 2, 3]], {})
let b = a + 10
print(b[0], b[-1], b.len, a.sum())        // 11 13 3 / 6

let df = pd.new("DataFrame", [{x: [1, 5, 9], y: [2, 4, 6]}], {})
print(df[df.x > 3].y.sum())               // 10
print(df.apply(row => row[0] * 2, {axis: 1}).tolist())   // [2, 10, 18]
```

NEXAのラムダをPython側のコールバックとして渡せます（`apply` の例）。
本家モジュールの関数へは `call / attr / new / method / prop` でも届きます。

```nexa
print(np.call("linalg.norm", [[3, 4]], {}))
```

## プロジェクト作成とパッケージ管理

```bash
nexa new myapp
cd myapp
nexa run
```

プロジェクトでは `nexa.json`（依存宣言）と `nexa.lock`（ロック）でパッケージを管理します。

```bash
nexa install discord@^1.4.0
nexa install --github owner/repo --ref v1.0.0
nexa update
nexa remove discord
nexa restore --frozen     # ロックどおりに復元
```

## 実行ファイル化（build）

NEXAが入っていない環境でも動く単体実行ファイルを作れます。

```bash
nexa build app.nx -o app
./app
nexa build app.nx -o app --size     # サイズ優先
nexa build app.nx -o app --release  # 最適化
```

WindowsではMinGW-w64（gcc.exe / g++.exe）が必要です。

## VS Code

`editor/` に補完データと拡張（`nexa-language.vsix`）が入っています。
VS Codeの「拡張機能 → … → VSIXからインストール」で入れると、シンタックスハイライトとパッケージ関数の補完が効きます。

## よくあるエラー

**`pkg:` パッケージが動かない**
Python 3 が入っているか確認してください。numpy等は `nexa extras numpy` で導入が必要です。

**登録したハンドラが動かない（Discord/Telegram/Web）**
登録関数は新しいbot/appを返します。再代入を忘れていないか確認してください。

```nexa
bot = botlib.command(bot, "ping", ctx => { ... })   // 再代入必須
```

**ラムダでエラーになる**
1行ラムダに文（printなど）は書けません。ブロックラムダにしてください。

```nexa
let f = m => { print(m) return true }
```

**辞書の中にラムダを直接書くとパースエラー**
先に変数へ入れてから辞書に入れてください。

**importが「未宣言の間接依存」になる**
パッケージの `main.nx` 内で他パッケージを使う場合は、manifestに依存宣言が必要です。import文はファイル先頭に置いてください。

**Windows / macOSで起動がブロックされる**
未署名バイナリのためです。WindowsはSmartScreenの「詳細情報 → 実行」、macOSは右クリック→「開く」か `xattr -d com.apple.quarantine nexa`。

## ドキュメント一覧

- [START.md](START.md) — はじめに（端末別の起動・新文法）
- [USAGE.md](USAGE.md) — このガイド
- [LIBRARIES.md](LIBRARIES.md) — 全240パッケージ一覧
- [API.md](API.md) — 関数リファレンス
- [EXTRA.md](EXTRA.md) — 追加ライブラリの説明
- `demos/` — 実行できるサンプル集（discord、telegram、web、voice、offlineなど）
- `examples/` — 言語機能のサンプル集

## バイト列と暗号

```nexa
import bytes
import crypto
let packed = bytes.pack("<Ih", [70000, -3])
print(bytes.unpack("<Ih", packed), bytes.to_hex(packed))
let token = crypto.jwt_sign({sub: "42"}, "secret")
print(crypto.jwt_verify(token, "secret").sub)
```

バイト列はbase64文字列で受け渡します。AES-CBC/ECB/CTRは `nexa extras crypto` が必要です。JWTはHS256のみ、追加導入なしで使えます。

## global / nonlocal・型注釈・match

```nexa
x = 1
def f():
    global x
    x = x + 1
    return x

def counter():
    n = 0
    def inc():
        nonlocal n
        n = n + 1
        return n
    return inc

def add(a: int, b: int) -> int:
    return a + b
let xs: list[int] = [1, 2]
y: Optional[str] = None

match 2:
    case 1:
        print("one")
    case 2 | 3:
        print("two-three")
    case _:
        print("other")
```

- `global` はモジュール変数の読み書き、`nonlocal` は外側関数の変数の書き換え（カウンタ等）。
  宣言しない変数は今まで通り値コピーで、関数内からはモジュール変数も見えません。
- 型注釈は `int` / `float` / `str` / `bool` / `bytes` / `list` / `dict` / `None` /
  `list[int]` / `dict[str, int]` / `Optional[str]` / `int | None` 等。
  `nexa check` でリテラルの不一致（`x: int = "a"`、注釈付き関数へのリテラル引数・戻り値）を
  エラーにし、実行時にも注釈違反を検出します。注釈なしは今まで通りです。
- `finally` と `with` のcloseは、`return` / `break` / `continue` で抜けた場合も実行されます。
- デコレータ付き関数の再帰呼び出しは装飾後の関数を呼びます。クラス内メソッドにも付けられます。
- `match` はインデント形式（`case` 節、`case x if cond:` のガード）にも対応します。

## LSP（言語サーバー）

`nexa lsp` で言語サーバーが起動します（stdio、JSON-RPC）。VS Code拡張（`editor/`）はこれを自動で起動し、構文エラー・型注釈のリテラル不一致の診断、補完（キーワード・組み込み・パッケージ名と関数）、ホバー、定義ジャンプ（同一ファイル内）が使えます。サーバーを起動できない場合は従来のローカル補完に切り替わります。

設定（VS Code）: `nexa.lsp.enabled`（既定 true）、`nexa.lsp.command`（既定 `nexa`）、`nexa.lsp.args`（既定 `["lsp"]`）。チェックアウトから直接動かす場合は command を `python3`、args を `["tools/lsp.py"]` にしてください。サーバー単体は `python3 tools/lsp.py` でも起動できます。
