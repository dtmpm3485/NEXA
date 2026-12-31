# Python標準ライブラリ対応表（2026-12-31）

現状: 240パッケージ・2530関数。Python 3.12の公開標準モジュール212件のうち、
廃止済み・内部専用・プラットフォーム専用を除く全モジュールに対応済み。

## 対応済み

- 標準ライブラリ165モジュール（`tools/extensions.py` の `STDLIB`）:
  abc / argparse / array / ast / asyncio / atexit / bdb / binascii / builtins / bz2 /
  cProfile / cmath / cmd / code / codecs / codeop / colorsys / compileall / concurrent /
  concurrent_futures / configparser / contextlib / contextvars / copy / copyreg / ctypes /
  curses / dataclasses / datetime / dbm / difflib / dis / doctest / email / encodings /
  ensurepip / enum / errno / faulthandler / fcntl / filecmp / fileinput / ftplib / functools /
  gc / getopt / getpass / gettext / graphlib / grp / hashlib / heapq / hmac / http_client /
  http_cookiejar / http_cookies / http_server / imaplib / importlib / inspect / io / keyword /
  linecache / locale / logging_config / logging_handlers / lzma / mailbox / marshal /
  mimetypes / mmap / modulefinder / multiprocessing / netrc / numbers / opcode / operator /
  optparse / os / ossaudiodev / pathlib / pdb / pickle / pickletools / pkgutil / platform /
  plistlib / poplib / pprint / profile / pstats / pty / pwd / py_compile / pyclbr / pydoc /
  queue / quopri / readline / re / reprlib / resource / rlcompleter / runpy / sched / select /
  selectors / shelve / shutil / signal / smtplib / socket / socketserver / sqlite3 / ssl /
  stat / statistics / string / stringprep / struct / subprocess / symtable / sys / sysconfig /
  syslog / tabnanny / tarfile / tempfile / termios / threading / timeit / tkinter / token /
  tokenize / tomllib / trace / traceback / tracemalloc / tty / turtle / types / typing /
  unicodedata / unittest / urllib / urllib_error / urllib_parse / urllib_request /
  urllib_robotparser / venv / warnings / wave / weakref / webbrowser / wsgiref / xml_dom /
  xml_etree / xml_sax / xmlrpc / xmlrpc_server / zipapp / zipfile / zipimport / zlib / zoneinfo
- 形は汎用ブリッジ（call / attr / new / method / prop / dispose / functions＋ハンドル演算子）で
  本家モジュールの関数・クラスに届く。よく使うものには薄い便利ラッパー付き
  （argparse.parse、tarfile.names/extract/create、email.make/parse、threading.spawn、
  queue.new_queue、unittest.check/summary、ssl.cert_info、pathlib.read_text等）。
- 以前からある同名・別名パッケージもそのまま:
  base64 / bisect / calendar / collections / csv / decimal / fnmatch / fractions / glob / gzip /
  html / http / ipaddress / itertools / json / logging / math / random / secrets / shlex /
  textwrap / time / uuid / xml（同名）、regex（re）、env（os）、system（sys・platform）、
  sqlite（sqlite3）、process（subprocess）、path（pathlib）、date（datetime）、url（urllib）、
  heap（heapq）、stats（statistics）、diff（difflib）、colors（colorsys）、ini（configparser）、
  toml（tomllib）、unicode（unicodedata）、mime（mimetypes）、zip（zipfile）、hash（hashlib・hmac）、
  gui（tkinter）、counter（collections）、compress（zlib・gzip・bz2・lzma）、bytes（struct相当）。
- import表記はPython名そのまま（`import argparse`）。サブモジュールは `_` 区切り
  （`http_client`、`urllib_request`、`concurrent_futures`、`xml_etree` 等）。
  `re` / `os` / `sys` / `sqlite3` / `subprocess` / `pathlib` / `datetime` / `urllib` は
  従来パッケージへの変換が優先。本家そのものは `import "pkg:os" as pyos` 形式で読める。
- `pickle` / `marshal` は追加済みだが、信頼できないデータの読み込みは任意コード実行の
  危険がある。自分で作ったデータ専用。
- Unix専用モジュール（fcntl / grp / pwd / resource / syslog / termios / tty / pty /
  ossaudiodev / curses / readline）はブリッジとして入っているが、Windowsでは import 自体が
  失敗する。使う側でプラットフォームを確認すること。

## 対象外: Python側で廃止のため

Python 3.13で削除済み（3.12では非推奨）のため追加しない:
aifc / audioop / cgi / cgitb / chunk / crypt / imghdr / lib2to3 / mailcap / nis / nntplib /
pipes / sndhdr / spwd / sunau / telnetlib / uu / xdrlib。
3.12時点で既に無いもの: distutils / asyncore / asynchat / smtpd / imp / parser / symbol /
formatter。代替はそれぞれ email / http.server / importlib / ast 等を使う。

## 対象外: 内部・テスト・プラットフォーム専用

- 内部実装: genericpath / ntpath / posixpath / nturl2path / sre_compile / sre_constants /
  sre_parse / pyexpat / pydoc_data / site / this / antigravity
- OS内部: nt / posix / msilib / msvcrt / winreg / winsound
  （Windows専用。必要になったら ctypes 経由で届く）
- テスト・教育用: idlelib / turtledemo / test（標準モジュール一覧外）
- `_` で始まる内部モジュール全般

## 残っている不足（言語・配布側）

- インデントブロック（`:`＋字下げ）、デコレータ（`@bot.command()`）、`lambda x:` 表記
- 例外の型分け（今は文字列で返る）
- `bytes` 型そのもの（現状はbase64文字列で受け渡し）
- Pythonホストのメモリ（PSS約20MB）。遅延import分割で削減可能
- 実機検証: Windows/macOS/Androidバイナリ、実Discord音声、実Telegram本番
- 型注釈の静的検査、LSP補完
- パッケージレジストリの公開配布（Release未成立、インストーラのダウンロード先なし）
- 外部依存の未対応: Redis/PostgreSQL/MongoDB等のDBクライアント、Selenium、OpenCV、
  PyTorch/TensorFlow（numpy/pandas/pillow/scipy/matplotlib/pygame/flask/fastapi/mysql/yaml/
  excel/requests/discord音声/crypto/browser/audioはextrasで対応済み）
