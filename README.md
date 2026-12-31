# NEXA 1.0.0-rc.1

日本語ガイド ｜ C++17 実装 ｜ Linux x86_64 で検証

最初に [START.md](START.md) を開いてください。端末別の起動方法、新文法、外部ライブラリの導入手順を記載しています。

## 最初のプログラム

    let 変数名 = 255
    let 変数名 = 変数名.hex
    print(変数名)

出力は 0xff です。表示の標準は print に変更しました。say も引き続き利用できます。
変換や文字列操作の早見表は [V8.md](V8.md) にあります。展開したディレクトリで次の例を実行できます。

    chmod +x nexa
    ./nexa examples/easy.nx
    ./nexa examples/japanese.nx
    ./nexa examples/converter.nx

## ループと確率分岐

    chmod +x nexa
    ./nexa examples/syntax.nx
    ./nexa examples/battle.nx

[V7.md](V7.md) に新しい文法と注意点をまとめました。ネームバトルは Python 3.10 以上を使用します。
文字列や配列の組み込み機能だけなら Python は不要です。

    const rate = 20
    let hits = []
    for i in 1..=10 {
        chance rate% { hits.push(i) }
    }
    print("会心の一撃は{hits.len()}回", hits)

## 0.6.0 の新機能

非同期タスク、マルチスレッド、例外、クラスと単一継承、Python関数、Discordのスラッシュコマンドを追加しました。
使い方と制限は V6.md にまとめています。従来の変数名などに async、await、try、catch、throw、class を使っていた場合は変更してください。

    chmod +x nexa
    ./nexa examples/async.nx
    ./nexa examples/errors.nx
    ./nexa examples/class.nx
    NEXA_PYTHON_CALLS=statistics.mean ./nexa demos/python.nx

## 1.0.0-rc.1 を試す

ZIP全体を一つのディレクトリに展開してください。Linux x86_64、GCC 14、Python 3.12 で検証しました。
パッケージ機能には Python 3.10 以上（SQLite 等を含む標準ライブラリ）が必要です。
追加のPython依存は nexa extras で導入します。GitHub 取得には git が必要です。

    chmod +x nexa
    ./nexa demos/offline.nx
    ./nexa check demos/bot.nx
    ./nexa --help

最初のサンプルは通信せず Discord 用のデータを作成し、SQLite で集計結果を読み出します。
初回は demos に nexa.json、nexa.lock、.nexa/ が作られます。最後の2行は NEXA と 42 です。

    import "pkg:json" as json
    import "pkg:discord" as bot
    print(json.stringify(bot.payload("Hello")))

ライブラリごとの関数と制約は LIBRARIES.md、全関数一覧は API.md、実測結果は BENCHMARK.md にあります。

## パッケージ管理

プロジェクトのルートで実行してください。サンプルは ZIP のルートから次のように確認できます。

    cd demos
    ../nexa list
    ../nexa tree
    ../nexa verify
    ../nexa restore --frozen
    ../nexa offline.nx --no-install
    cd ..

| コマンド | 動作 |
|---|---|
| ./nexa init | 現在のディレクトリに nexa.json を作成 |
| ./nexa search | 同梱の67パッケージを検索。search sql のように絞り込み可 |
| ./nexa install discord sqlite | 直接・間接依存を解決して導入 |
| ./nexa install 'json@^1.0.0' | バージョン範囲を指定 |
| ./nexa install | 宣言された依存を復元。既存のロックを優先 |
| ./nexa tree / ./nexa list | 依存ツリーまたは全導入版の表示 |
| ./nexa update / ./nexa update json | 全件または指定した依存を更新 |
| ./nexa remove discord | 直接依存を削除し、未使用の間接依存を導入先から除外 |
| ./nexa verify | ロックの直接依存と導入ツリーのSHA-256を確認 |
| ./nexa restore --frozen | ロック内容を変えず、同梱版または保存済みソースから再導入 |
| ./nexa restore --frozen --fetch | 保存済みソースがないとき、記録済みパスやGitコミットから取得 |

run、check、build は import "pkg:名前" の未導入パッケージを自動解決します。
対象は同梱レジストリとプロジェクトの保存済みソースです。名前だけからネット上の配布元を推測しません。
--frozen ではロック変更を拒否し、--no-install では導入済みパッケージを検証して使用します。
通常実行時に導入内容の改変が見つかったら停止します。確認後に restore --frozen で復元できます。
check は NEXA プログラムを実行しませんが、通常は不足パッケージを導入します。

- プロジェクトは入力 .nx の親から探して最も近い nexa.json のあるディレクトリです。なければ入力ファイルと同じ場所です。管理コマンドは現在位置から探します。
- nexa.json と nexa.lock を一緒に管理してください。.nexa/packages は自動生成物です。.nexa/sources は外部ソースのキャッシュです。
- バージョンは X.Y.Z 形式です。完全一致、*、^、~、比較演算子、空白またはカンマ区切りのAND条件に対応します。プレリリース、OR、同名複数版の同時使用には未対応です。
- 一つの名前につき一つの版を選び、競合時には別の候補を試します。解決不能や循環依存はエラーで終了します。解決失敗時は既存のロックと導入先を維持します。取得キャッシュが残る場合があります。
- -I と入力ファイル横の libs は手動指定です。管理対象より先に探索し、ロック検証を行いません。固定環境では同名の手動ライブラリを置かないでください。

### 自作パッケージの配布

ライブラリの直下に main.nx と次のような nexa.json を配置します。

    {
      "name": "my_lib",
      "version": "1.0.0",
      "dependencies": {"json": "^1.0.0"}
    }

main.nx では必要なパッケージを import し、公開関数を定義します。名前は英数字と下線を使い、数字で始めないでください。

    ./nexa install --path ../my_lib
    ./nexa install --github OWNER/REPOSITORY --ref v1.0.0

上記は取得方法の選択肢です。GitHub は公開リポジトリのブランチまたはタグが対象で、--ref 省略時は既定ブランチを使います。
同一バージョンで内容の差し替えはできません。変更時は配布側で版を上げます。
外部の間接依存が同梱レジストリにもキャッシュにもない場合は、その取得元を先に --path または --github で登録してください。
汎用の npm・PyPI パッケージは直接実行できません。配布元を確認してから導入してください。ハッシュは配布者本人を証明しません。

## Discord Bot

1. Discord Developer Portal で自分の Bot を作成し、Bot の Message Content Intent を有効にしてください。
2. 自分のサーバーへ Bot を招待し、対象チャンネルに表示と送信の権限を付与します。
3. Bash で以下を実行してトークンを非表示入力します。コード、Git、会話にはトークンを貼らないでください。

    read -rs -p 'Discord Bot token: ' DISCORD_BOT_TOKEN
    export DISCORD_BOT_TOKEN
    ./nexa demos/bot.nx
    unset DISCORD_BOT_TOKEN

起動後にサーバーで !ping と投稿すると Pong! を返します。終了は Ctrl+C です。
discord パッケージは171関数あります（Botフレームワーク層と音声含む）。メッセージの編集・削除・リアクション・ピン留め、embed・ボタン・セレクト・モーダル、添付ファイル、チャンネル・スレッド・ロール・メンバー管理（kick/ban含む）、Webhook、オプション付きスラッシュコマンドと遅延応答・フォローアップ、全 Gateway イベントの受信に対応し、足りない操作は api(method, path, data) で任意のエンドポイントを呼べます。demos/discord_full.nx と demos/voice.nx が使用例です。音声のDAVE E2EEには ./nexa extras discord（davey）と ffmpeg が必要です。既存プロジェクトは nexa update で新しい版へ上げてください（版を完全固定している場合は nexa install discord@^1.3.0 のように制約も上げてください）。
Discord の本番サービスへの接続は未検証です。Gateway の受信、Bot投稿の除外、Heartbeat、REST の429再試行は模擬環境で検証しました。
切断時には最大3回再接続します。セッション再開・過去イベントの復元・シャーディングは未対応です。
Discord の公式資料は https://docs.discord.com/developers/events/gateway と https://docs.discord.com/developers/topics/rate-limits です。

## 実行環境の依存

NEXA 本体と一緒に tools と registry を保管してください。管理機能と同梱の拡張関数は Python 3 を使用します。
追加ライブラリの処理は初回呼び出し時に専用プロセスを1つ起動し、以後再利用します。単純な整数演算では起動しません。
同梱拡張を使って build したバイナリにも Python とビルド時の絶対位置にある tools が必要です。移動した場合は再ビルドしてください。
他の利用者のコードは隔離されません。信頼できるコードだけを実行してください。
WebSocket は websockets 16.0 の Python 実装を同梱しています。ライセンスは tools/vendor/websockets/LICENSE にあります。

## 検証コマンド

    python3 task_test.py
    python3 features_test.py
    python3 manager_test.py
    python3 git_test.py
    python3 library_test.py
    python3 test.py
    python3 modules_test.py
    python3 packages_test.py
    python3 differential.py
    python3 hot.py

git_test.py は一時的なローカルGitリポジトリで取得、固定コミットの復元と更新を検証します。外部のGitHubサービスとの疎通は未検証です。
library_test.py は従来の22パッケージを通常実行とビルド版で呼び出します。通信はループバックと模擬応答を使います。

## 基本コマンド

ZIP を展開したフォルダで実行してください。同梱バイナリは Linux x86_64 用です。

    chmod +x nexa
    ./nexa --version
    ./nexa examples/data.nx

出力は Hello, NEXA!、9.5、3 の3行です。通常実行はコンパイラ不要です。
ソースから作り直す場合は make -B を使います。GCC 14 で検証しました。

    ./nexa build examples/data.nx --release -o demo
    ./demo

build は整数用に cc、拡張型用に c++ を呼び、通常は -O3、--size では -Os で最適化します。
上記の基本サンプルは NEXA や .nx がなくても動きます。OS の共有ライブラリには依存します。
ビルド先の既存ファイルは上書きしません。ハードリンク対応のディレクトリを使ってください。

## v0.6.0 外部ライブラリ

v0.4.0 の機能を含みます。まず同梱の NEXA パッケージを使います。

    ./nexa examples/package.nx

    import "pkg:calc" as calc
    print(calc.twice(21))

出力は42です。pkg:名前 を指定すると -I で指定したディレクトリを左から順に探し、
次に実行元 .nx ファイルと同じ階層の libs を探します。各ディレクトリで
名前/main.nx、名前.nx の順に選択します。名前は英数字と下線で、先頭数字不可です。
この手動配置方式はパッケージ管理の対象外です。

    ./nexa examples/package.nx -I examples/libs
    ./nexa build examples/package.nx -I examples/libs -o package-demo

### C 共有ライブラリ

同梱の C ソースを利用環境でビルドします。Linux x86_64 で検証しました。

    cc -O2 -shared -fPIC examples/libs/bridge/sample.c -o examples/libs/bridge/libsample.so
    ./nexa examples/native.nx
    ./nexa build examples/native.nx -o native-demo
    ./native-demo

どちらも 42 と 2.5 を出力します。宣言例は examples/libs/bridge/main.nx にあります。

    extern "libsample.so" fn scale(i64, i64) -> i64
    extern "libsample.so" fn mean(f64, f64) -> f64

- C ABI で公開された固定引数関数に対応します。引数は0〜4個で、戻り値と全引数を
  i64（int64_t）または f64（double）に統一してください。文字列、ポインタ、混合型、可変長引数は非対応です。
- 共有ライブラリは宣言を含む .nx からの相対位置で解決します。ビルド版には絶対パスを記録します。
  .so は実行ファイルに含まれません。ディレクトリを移動した場合は再ビルドしてください。
- 最初の呼び出し時にロードするため check では .so の有無やシンボルを検査しません。
  NEXA は実際の C 関数の型を検証できません。宣言が食い違うと異常終了やデータ破損が起こり得ます。
  ライブラリは実行したユーザーの権限で動作します。信頼できるソースとライブラリのみ使用してください。

追加テストは python3 packages_test.py です。

## v0.4.0 の使い方

    ./nexa check examples/records.nx
    ./nexa examples/records.nx

check は import、構文、変数・関数名、引数の個数などを実行前に検査します。
プログラムの命令は実行しません。動的な型の不一致やゼロ除算は実行時に検出します。

    import "std:math" as math
    import "std:array" as stats
    struct Player { name: string, score: i64 }
    let p = Player("AUTOCAT", 0)
    p.score = math.clamp(stats.sum([20,30,80]), 0, 100)
    print(p.score)

- std:math は min、max、clamp、square、std:array は sum、contains を提供します。
- struct は辞書を返すコンストラクタを生成します。型注釈は生成時のみ検査します。
  フィールドの更新は辞書と同様で、追加も可能です。メソッドや継承は未対応です。
- import "file.nx" as util のように別名を付けると util.func() で関数を呼べます。
  別名は使用前に宣言してください。別名で分離するのは関数とコンストラクタです。
  トップレベル変数は共有されるため、ライブラリは関数と構造体の定義だけにすることを推奨します。
  同じファイルを別名で2回読み込むとトップレベルのコードも2回実行されます。
  循環参照はエラーです。import はトップレベルで使用してください。

追加テストは python3 modules_test.py です。

## Android / Termux（実機未検証）

ダウンロード済みの ZIP を Termux のホーム内に展開し、端末用にビルドします。
初回の termux-setup-storage ではストレージへのアクセスを許可してください。

    termux-setup-storage
    pkg install clang make unzip python
    mkdir -p ~/nexa10
    cd ~/nexa10
    unzip ~/storage/downloads/NEXA-1.0.0-rc.1.zip
    make -B CXX=clang++
    ./nexa examples/data.nx
    ./nexa examples/speed.nx

Windows x64 は nexa.exe を試してください。WSLにも対応します。

## サンプル

    import "examples/math.nx"
    let name: string = "NEXA"
    let items = [1, 2.5, 3]
    items[0] = double(2)
    let info = {"ready": true}
    info["sum"] = items[0] + items[1] + items[2]
    if info["ready"] {
        print("Hello, {name}!")
        print(info["sum"])
    }

この例はプロジェクト直下に保存します。import は読み込み元のファイルを基準に
ソースをその位置に展開します。同じパスと別名の組み合わせは一度だけ展開します。

## 言語仕様

- let で宣言、= で再代入。型省略時は値から実行時に型が決まり、再代入で変更できます。
  静的な型推論は未実装です。型注釈は i64、f64、string、bool、array、dict。
  注釈付きの変数・引数・戻り値は型の一致が必要です。例は fn twice(x:i64)->i64 { return x*2 } です。
- + - * / % と == != < <= > >= 。数値の比較は従来どおり整数 0 / 1 を返します。
  bool は true / false。条件式は数値、bool、null を受け付けます。0 と null は偽です。
- 整数は符号付き64ビット。加減乗は折り返し、整数除算はゼロ方向へ丸めます。
  ゼロ除算と最小値 / -1（剰余も）はエラー。小数との混合演算は倍精度へ変換します。
- 文字列は二重引用符で囲み、+ で結合。{変数名} や {a + b} で補間できます。
  str(x) で文字列化。len は文字列では UTF-8 バイト数、配列・辞書では要素数です。
- 配列は0始まりの可変長、辞書のキーは文字列。代入と引数渡しは値コピーです。
  a[0] = 3 や d["key"] = 5 で更新します。多段の読み取りに対応し、更新は1段まで。
  array(個数, 初期値) は指定長の配列を作ります。個数は0から16777216。メモリに収まる範囲で指定してください。
  文字列・配列・辞書は参照カウントで共有し、変更時にコピーします（Copy-on-Write）。
  共有した大きな配列の初回更新時には配列本体の複製が必要です。examples/memory.nx を参照してください。
- if 条件 { ... } else { ... }、while 条件 { ... }、repeat 回数 { ... }。
  repeat は冒頭で回数を一度評価し、正の間だけ1ずつ減らします。整数を推奨します。
- 関数はトップレベル定義で、前方参照と再帰に対応。return 省略時は整数0です。
  関数外の値は引数で渡してください。ユーザー関数は式の中で呼び出します。
- input() は標準入力から1行取得し、EOF では空文字列。read(path) はファイル全体を読みます。
  write(path, text) は作成または上書きし、成功時 true。相対パスの基準は実行時の作業ディレクトリです。
  examples/io.nx は nexa-output.txt を上書きするので、作業場所に注意してください。
- 英数字・下線・ひらがな・カタカナ・一般的な漢字を使った識別子、先頭数字不可。// コメント。セミコロンは任意。
- 実行はサンドボックス化されません。信頼できるソースだけを実行してください。
  呼び出し上限1024、変数などのスロットは各関数256、値スタックは最大65536です。

## 速度とメモリの設定

通常は追加設定不要です。Linux x86_64 で単純な整数ループが128回以上繰り返されると、
条件を満たすループを機械語へ変換します。実行後は機械語用メモリを解放します。

    ./nexa examples/speed.nx --trace-jit
    ./nexa examples/speed.nx --no-jit

トレースは標準エラーに出力します。対象外のループや実行用メモリを確保できない場合はVMを使います。
Android ARM64 など x86_64 Linux 以外では VM による実行です。JIT は build には使いません。

## 実装と検証

- nexa.cpp が構文解析、整数VM、拡張型VM、C/C++出力を担当。runtime.hpp は拡張型処理を実装し、make で embedded.hpp に変換します。
- simplify.hpp は全関数が2引数の単一二項演算を返す整数プログラムで関数をインライン化します。
  関数のない整数コードはレジスタVMで実行し、定数だけの演算を畳み込みます。
  一般の関数にはスタックVMを使い、ローカル変数の領域を使用スロット幅と到達した呼び出し深度に応じて確保します。
- jit.hpp は分岐先がループ直後の単一条件、最大128命令の直線的な整数ループを対象にします。
  除算と剰余の右辺は定数に限定します。ループ内の入出力、再帰、複雑な分岐は対象外です。
- 文字列変数や補間、配列などのあるプログラムは拡張型VMで実行します。
  単純な文字列変数へのリテラル連結では、共有されていないバッファを再利用します。
- build は C または C++ を経由する従来の方式です。タスクと新しい拡張命令のビルド方式は V6.md と V8.md を参照してください。

    python3 test.py
    python3 differential.py
    python3 hot.py
    python3 profile.py ./nexa

test.py は通常実行とビルド結果、differential.py は整数・関数あり・拡張型の実行結果、
hot.py は JIT 有効時と無効時を比較します。profile.py は Linux で cc と Python 3 を使い、
速度とピークRSSを測ります。比較方法と数値は BENCHMARK.md を参照してください。
