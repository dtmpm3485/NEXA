# NEXA

Python並みの書きやすさ、C++並みの速さ、Lua並みの軽さを目指す自作プログラミング言語。
本体はC++17実装の単体バイナリ（約0.5MB）で、240パッケージ・2530関数のライブラリが付属します。

```nexa
print("こんにちは、NEXA")
let nums = [1, 2, 3]
print(nums.map(x => x * 10))
```

## インストール

Linux / macOS / Android（Termux）— OSとCPUを自動判別します:

```bash
curl -fsSL https://raw.githubusercontent.com/dtmpm3485/NEXA/main/install.sh | sh
```

Windows（PowerShell）:

```powershell
irm https://raw.githubusercontent.com/dtmpm3485/NEXA/main/install.ps1 | iex
```

手動の場合は [Releases](https://github.com/dtmpm3485/NEXA/releases) から環境に合うzipを展開してください。
素の言語機能はPythonなしで動き、`pkg:` パッケージを使う時だけ Python 3 が必要です。

## 使い方

```bash
nexa hello.nx       # 実行
nexa repl           # 対話モード
nexa check file.nx  # 構文チェック
nexa new myapp      # プロジェクト作成
nexa build app.nx -o app   # 単体実行ファイル化
nexa --help         # ヘルプ
```

詳しい使い方は **[USAGE.md](USAGE.md)** に全部書いてあります。
ターミナルでの使い方、言語の基本、Discord/Telegram Bot、Webアプリ、numpy/pandas、パッケージ管理、よくあるエラーまで。

## できること

- **言語**: 型推論、文字列補間、三項演算子、多重代入、スライス・負添字、ラムダ、クラスと単一継承、例外、async/await（並行実行）、確率分岐 `chance`
- **Discord**: discord.py相当の171関数。Botフレームワーク層、スラッシュコマンド、ボタン・モーダル・オートコンプリート、音声（再生・録音、DAVE対応）、シャーディング、キャッシュ
- **Telegram**: Bot層＋55関数、Webhook受信、インラインモード
- **Web**: flask/fastapiで動的ルート、ミドルウェア、静的ファイル、OpenAPI生成。ハンドラは並行実行
- **データ**: numpy/pandas/scipy/pillow等へ演算子・添字・メソッドがそのまま使えるブリッジ。NEXAラムダをPythonコールバックとして渡せる
- **その他**: http、websocket（サーバー含む）、tcpサーバー、sqlite、mysql、暗号（XChaCha20-Poly1305/AES-GCM/RSA）、外部コマンド実行、GUI、ブラウザ自動化、音声入出力
- **配布**: Linux / macOS / Windows / Android 向けバイナリ、自動判別インストーラ、`nexa build` で単体実行ファイル化
- **省メモリ**: 本体待機時 実質約1.25MB（PSS実測）

```nexa
import "pkg:discord" as botlib
let bot = botlib.new_bot("!")
bot = botlib.command(bot, "ping", ctx => { botlib.ctx_reply(ctx, "Pong!") return true })
botlib.run_bot(bot, botlib.intents().guild_messages + botlib.intents().message_content)
```

```nexa
import "pkg:pandas" as pd
let df = pd.new("DataFrame", [{x: [1, 5, 9], y: [2, 4, 6]}], {})
print(df[df.x > 3].y.sum())   // 10
```

## ドキュメント

- [USAGE.md](USAGE.md) — 使い方ガイド（全部入り）
- [START.md](START.md) — はじめに
- [LIBRARIES.md](LIBRARIES.md) — 全240パッケージ一覧
- [API.md](API.md) — 関数リファレンス
- `demos/` `examples/` — 実行できるサンプル集

## 状態

1.0.0-rc.1。Linux x64で検証済み。Windows / macOS / Android バイナリはクロスビルド＋依存確認までで、実機検証はこれからです。
