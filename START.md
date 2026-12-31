# NEXA 1.0.0-rc.1　はじめに

正式リリース候補です。ZIP全体を専用フォルダーに展開してください。実行ファイルの隣に tools と registry が必要です。

## 最短で試す

mobile/NEXA-Mobile.html をブラウザで開き、右上の「▶ 実行」を押します。サンプルの選択、コードの編集、入力、実行停止、ファイルの保存と読み込みができます。コードは端末内で実行します。エディタの内容はブラウザのローカルストレージに保存できる場合だけ自動保存します。重要なファイルは「保存」で書き出してください。

### iPhone・iPad

WebAssembly と Web Worker に対応した Safari を使用します。iOSの「ファイル」のプレビューでは実行できない場合があります。次の方法なら、同じ信頼できる Wi-Fi 上のPCから Safari で開けます。PCにはPython 3が必要です。

1. Windows は Start-Mobile.cmd をダブルクリック。Mac・Linux は ZIP の展開先で `python3 mobile/serve.py --lan` を実行します。
2. PCに表示された LAN の URL を iPhone の Safari で開きます。127.0.0.1 はPC自身のアドレスです。LANの表示がないときはPCのローカルIPとポート8765を使います。
3. 読み込み後はPC側で Ctrl+C を押して配信を終了できます。ページを再読み込みするときは再起動してください。

このコマンドは同一ネットワークにHTMLだけをHTTP配信します。インターネットへのポート公開は不要です。コードはサーバーへ送信しません。共有ネットワークでの利用や秘密情報の入力は避けてください。iOSアプリのインストールや脱獄は不要です。

ブラウザ版は同じC++パーサーとVMをWebAssemblyに変換しています。1回10秒、コードと標準入力は合計10万文字、出力は65,536文字、WebAssemblyメモリ上限は64MiBです。実行ごとに状態を初期化します。ファイル操作は一時的な仮想領域だけです。外部パッケージ、非同期タスク、ネイティブビルド、JITは使えません。ブラウザが古い場合はサポート対象のブラウザに更新してください。

### Android

ブラウザ版かTermux版を選べます。TermuxではAndroid 7.0（API 24）以降を対象にした ARM64 と ARMv7 のバイナリを同梱しています。実機動作やTermux自体の対応は機種によります。共有ストレージから直接実行せず、Termuxのホームに展開します。

    termux-setup-storage
    pkg install unzip python
    mkdir -p ~/nexa10
    cd ~/nexa10
    unzip ~/storage/downloads/NEXA-1.0.0-rc.1.zip
    sh setup.sh
    ./nexa repl

ソースからビルドする場合は clang と make も導入します。x86のAndroidはブラウザ版を利用してください。

### Windows x64

PowerShellで展開先に移動し、次を実行します。

    .\nexa.exe --version
    .\nexa.exe examples\modern.nx
    .\nexa.exe repl

Windows版は試験的です。拡張機能には python.exe、ビルドには MinGW-w64 の gcc.exe と g++.exe が必要です。パスは英数字を推奨します。正常に動かない場合は同梱HTMLをブラウザで開くか、WSLのホームに展開してLinuxの手順を利用してください。

### Mac・Linux

Macは macOS 13 以降の Apple Silicon と Intel 向け、Linuxは x86_64 と ARM64 向けです。展開先のターミナルで実行します。

    sh setup.sh
    ./nexa examples/modern.nx
    ./nexa repl

setup.sh はこの専用フォルダー内の nexa を端末向けバイナリに切り替え、サンプルを実行します。Mac版はAppleの公証を受けていません。起動がブロックされる場合はブラウザ版か、Xcode Command Line Tools のある環境で `make -B CXX=clang++` を使用してください。

## 新しい文法

    age = 18
    print("成人" if age >= 18 else "未成年")
    a, b = 10, 20
    a, b = b, a
    print([x * 2 for x in 1..=10 if x > 5])
    print("日本語"[::-1])
    print("hello" * 3, [5,2,2].sort.unique)
    print("Hello World".base64, 1024.bytes, 3600.duration)

    fn greet(name, prefix="Hello") => "{prefix} {name}"
    fn total(*values) => values.sum
    print(greet(prefix="Hi", name="NEXA"), total(1,2,3))
    let score: auto = 10
    score += 5

通常の変数は動的型です。auto は初期値の実行時の型を保持し、異なる型への代入を拒否します。関数の既定値は数値、文字列、真偽値、null のリテラルです。可変長引数は最後に置きます。スライスの終端は含まず、文字列はUnicodeコードポイント単位です。配列内包表記は単一ループと任意の if に対応します。

## 開発コマンド

PATHに登録するか、nexa を実行ファイルの絶対パスに置き換えます。

    nexa new demo
    cd demo
    nexa run
    nexa check
    nexa test
    nexa fmt
    nexa build --release
    nexa build --size -o compact
    nexa repl

fmt はインデントと行末を整えて .nx を上書きします。test は tests 以下や *_test.nx を実行し、失敗時に非ゼロで終了します。repl は1行ずつ実行します。終了は :q です。パッケージを使うコードはファイルで実行してください。VS Code 拡張は editor/nexa-language.vsix を「VSIXからインストール」で導入します。構文色分け、スニペットと簡易補完を提供します。

## ライブラリ

240パッケージ、2530関数のNEXA用インターフェースです。API.md に従来の種類、EXTRA.md に追加分（Python標準ライブラリ165モジュール含む）を記載しました。discord は173関数（任意エンドポイント用の api 含む）、telegram は Bot API の主要操作、Python系パッケージは call / new / method 等の汎用ブリッジで本家モジュールの関数・クラスへ届きます。discord には Botフレームワーク層（on / command / run_bot 等）と音声（DAVE対応、davey と ffmpeg が必要）もあります。flask / fastapi は new_app / get_route / run_app で動的ルートが書け、telegram にもBot層があります。ハンドルは演算子・添字・メソッドがそのまま書け、NEXAのラムダをPython側コールバックとして渡すこともできます。Python 3.11以上を推奨します。次のように利用できます。

    import stats
    print(stats.mean([10,20,30]))

import 時に同梱のNEXAパッケージと依存関係を導入します。外部のPythonパッケージは必要なものを選び、初回だけ明示的に導入します。例は `./nexa extras numpy pillow` です。pipの依存解決を利用し、ホームの .local/share/nexa/pyX.Y に保存します。これらのPython依存は nexa.lock の固定対象外です。端末やPythonの版によって利用可能なモジュールが異なります。toml はPython 3.11以降が必要です。

FlaskとFastAPIの serve はローカル開発用の固定応答専用です。Telegramの送信には TELEGRAM_BOT_TOKEN、MySQLの参照には MYSQL_USER、MYSQL_PASSWORD、MYSQL_DATABASE、任意で MYSQL_HOST を設定してください。パスワードやトークンをコードに書かないでください。mysql.query は結果を最大1万行まで取得します。

### 検証範囲

Linux x86_64で通常実行とビルド、ARM64 LinuxでQEMUによるサンプル実行、ブラウザ版でPlaywrightのWebKitとChromiumを確認しました。Android、iPhone、Windows、Macの実機は未検証です。Windows検証用Wine自体が起動時に停止しました。VS CodeはVSIX構造と補完の模擬テストまでです。Telegram・Discordの本番通信、MySQL実サーバーは未確認です。速度比較と測定条件は BENCHMARK.md を参照してください。

## プラットフォーム別
- Android（Termux）: `nexa-android-aarch64` を `nexa` にリネームして `chmod +x nexa`。パッケージ機能には `pkg install python` が必要です。
- Windows: `nexa.exe` をそのまま実行。パッケージ機能には Python 3（python.exe が PATH にある状態）が必要です。未署名のため SmartScreen 警告が出る場合があります。
- macOS: Apple Silicon は `nexa-macos-arm64`、Intel は `nexa-macos-x64` を `nexa` にリネームして `chmod +x nexa`。未署名のため初回は右クリック→開く、または `xattr -d com.apple.quarantine nexa` が必要な場合があります。パッケージ機能には Python 3 が必要です。
