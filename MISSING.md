# 不足一覧（2026-12-31棚卸し）

現状: 75パッケージ・1276関数。Python標準ライブラリ相当で欠けているものと、言語側の不足。

## 優先度: 高
- インデントブロック（`:`＋字下げ）、デコレータ（`@bot.command()`）、`lambda x:` 表記 — Python風表記の残り。言語本体の変更が要る
- 例外の型分け — 今は文字列で返るため型で分岐できない
- `bytes` 型そのもの — 現状はbase64文字列で受け渡し。言語にバイト列型を入れると演算子・添字が自然になる
- Pythonホストのメモリ（PSS約20MB）— 遅延import分割で削減可能
- 実機検証: Windows/macOS/Androidバイナリ、実Discord音声、実Telegram本番

## 優先度: 中（標準ライブラリ相当で未実装）
- `argparse` 相当の本格CLI解析（今は args の簡易版のみ）
- `tarfile` / `zipfile` の完全版（zipは基本操作のみ、tarなし）
- `email` / `smtplib` / `imaplib`（メール送受信）
- `ssl`（証明書操作）、`socket` の低レベル操作（tcp/udpの簡易版のみ）
- `threading` / `queue` / `multiprocessing`（tasksの簡易並行のみ）
- `unittest` 相当のテストフレームワーク（nexa testはあるがassert集計等は薄い）
- `sqlite` の行ファクトリ・型変換、`dbm` / `shelve`
- `configparser` の書き込み（iniは読み中心）、`toml` の書き込み
- `datetime` の完全版（dateはブリッジ経由、tz付き演算は限定的）
- `decimal` / `fractions` の演算子対応（ブリッジ経由のみ）
- `pathlib` の完全版（pathは基本操作のみ）
- `logging` のハンドラ/フォーマッタ体系
- `asyncio` 相当（async fnはあるがイベントループAPIなし）

## 優先度: 低
- `tkinter` 本格GUI（guiはブリッジのみ）、`curses`
- `pickle`（安全性のため意図的に未実装。json推奨）
- `ctypes` / FFI
- `inspect` / `ast`（メタプログラミング）
- `locale` / `gettext`（国際化）
- `signal`、`mmap`、`array` 型
- 型注釈の静的検査、LSP補完（VS Code拡張はシンタックス＋補完一覧のみ）
- パッケージレジストリの公開配布（Release未成立、インストーラのダウンロード先なし）

## 外部依存が要るもの（extrasで対応済み/要検討）
- 対応済み: numpy/pandas/pillow/scipy/matplotlib/pygame/flask/fastapi/mysql/yaml/excel、discord音声(davey)、crypto(cryptography)、browser(playwright)、audio(sounddevice)
- 未対応: requests以外のHTTPクライアント本格版、Redis/PostgreSQL/MongoDB等のDBクライアント、Selenium、OpenCV、PyTorch/TensorFlow
