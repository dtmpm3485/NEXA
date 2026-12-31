#!/usr/bin/env python3
"""NEXA language server (LSP over stdio).

Usage:
    python3 tools/lsp.py [--stdio]

Speaks JSON-RPC 2.0 with Content-Length headers on stdin/stdout.
Diagnostics come from running the bundled `nexa check` on a temporary
copy of the document (next to the original file when possible, so
relative imports resolve), plus a small literal type-annotation check.
Completion/hover data for packages is read from editor/packages.json
({package_name: [function_name, ...]}).

Environment:
    NEXA_BIN              path to the nexa binary used for `check`
                          (default: ../nexa next to this file, then PATH)
    NEXA_PACKAGES_JSON    path to packages.json
                          (default: ../editor/packages.json)
    NEXA_LSP_NO_CHECK=1   skip running `nexa check` (fallback checks only)
    NEXA_LSP_DEBUG=1      log protocol traffic to stderr
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request

SERVER_NAME = "nexa-lsp"
SERVER_VERSION = "1.0.0"

DEBUG = os.environ.get("NEXA_LSP_DEBUG") == "1"


def log(*args):
    if DEBUG:
        print("[nexa-lsp]", *args, file=sys.stderr, flush=True)


# ---------------------------------------------------------------- data

KEYWORDS = {
    "let": "変更できる変数を宣言します。`let x = 1`",
    "const": "定数を宣言します。`const rate = 20`",
    "fn": "関数を定義します。`fn greet(name) { return name }`",
    "def": "関数を定義します（Python表記）。`def greet(name):`",
    "async": "非同期関数を定義します。`async fn work(n) { ... }`",
    "await": "非同期関数の結果を待ちます。`let r = await work(1)`",
    "if": "条件分岐。`if cond { ... } else { ... }`",
    "else": "if の条件が偽のときの分岐。",
    "elif": "else if のPython表記。",
    "for": "繰り返し。`for i in 1..=10 { ... }` / `for item in items { ... }`",
    "in": "for の対象や所属判定に使います。",
    "while": "条件が真の間繰り返します。`while count < 3 { ... }`",
    "repeat": "回数指定の繰り返し。`repeat 100 { ... }`",
    "chance": "確率分岐。`chance 20% { ... }`",
    "match": "値による多分岐。",
    "return": "関数から値を返します。",
    "break": "ループを抜けます。",
    "continue": "ループの次の周回へ進みます。",
    "try": "例外処理。`try { ... } catch e { ... }` / `try:` + `except:`",
    "catch": "try で起きた例外を受けます（旧表記）。",
    "except": "try で起きた例外を受けます（Python表記）。",
    "finally": "例外の有無にかかわらず最後に実行します。",
    "throw": "例外を投げます。`throw \"エラー\"`",
    "raise": "例外を投げます（Python表記）。`raise ValueError(\"bad\")`",
    "class": "クラスを定義します。`class Point { let x: i64 }`",
    "struct": "構造体を定義します。",
    "import": "パッケージやファイルを読み込みます。`import math` / `import \"pkg:math\" as math`",
    "as": "import に別名を付けます。`import \"pkg:math\" as m`",
    "lambda": "無名関数（Python表記）。`lambda x: x * 2`",
    "yield": "ジェネレータの値を返します。",
    "with": "ブロック終了時に close/dispose を呼びます。",
    "pass": "何もしない文。",
    "assert": "条件が偽なら例外にします。`assert cond, \"メッセージ\"`",
    "and": "論理積（Python表記）。",
    "or": "論理和（Python表記）。",
    "not": "論理否定（Python表記）。",
    "true": "真の真偽値。",
    "false": "偽の真偽値。",
    "True": "真の真偽値（Python表記）。",
    "False": "偽の真偽値（Python表記）。",
    "null": "値がないことを表します。",
    "None": "値がないことを表します（Python表記）。",
    "auto": "型を自動で決めます。",
}

BUILTINS = {
    "print": ("print(...)", "値を標準出力に表示します。文字列中の `{name}` は変数に置き換わります。"),
    "printf": ("printf(fmt, ...)", "書式付きで表示します。`printf(\"HP %03d\\n\", 75)`"),
    "input": ("input(prompt?)", "標準入力から1行読み取ります。"),
    "len": ("len(x)", "文字列・配列・辞書の長さを返します。"),
    "str": ("str(x)", "値を文字列に変換します。"),
    "int": ("int(x)", "値を整数に変換します。`int(\"ff\", 16)` のように基数も指定できます。"),
    "float": ("float(x)", "値を小数に変換します。"),
    "bool": ("bool(x)", "値を真偽値に変換します。"),
    "hex": ("hex(x)", "値を16進数文字列に変換します。"),
    "type": ("type(x)", "値の型名を文字列で返します。"),
    "list": ("list(x)", "値を配列に変換します（ジェネレータの実体化など）。"),
    "bytes": ("bytes(x)", "バイト列を作ります。`bytes([65, 66])` / `bytes(\"hi\")`"),
    "next": ("next(g, default?)", "ジェネレータの次の値を返します。"),
    "sleep": ("sleep(sec)", "指定秒数だけ待ちます。"),
    "sleep_ms": ("sleep_ms(ms)", "指定ミリ秒だけ待ちます。"),
    "now": ("now()", "現在時刻を返します。"),
    "random": ("random(...)", "乱数を返します。"),
    "await_all": ("await_all(jobs)", "非同期ジョブの配列をすべて待ち、結果の配列を返します。"),
    "worker_id": ("worker_id()", "実行中のワーカースレッド番号を返します。"),
}

# Value properties/methods offered after `x.` when x is not a package.
PROPERTIES = (
    "len length hex oct bin int float str reverse sort unique base64 bytes "
    "duration trim upper lower first last sum filter map split join push pop "
    "keys values contains empty type replace starts_with ends_with"
).split()

TYPE_NAMES = {
    "i64": "64ビット整数型。`let x: i64 = 1`",
    "int": "整数型（NEXAでは i64 が正式名）。",
    "f64": "64ビット小数型。`let x: f64 = 1.5`",
    "float": "小数型（NEXAでは f64 が正式名）。",
    "string": "文字列型。`let x: string = \"hi\"`",
    "str": "文字列型（NEXAでは string が正式名）。",
    "bool": "真偽値型。`let x: bool = true`",
    "array": "配列型。`let x: array = [1, 2]`",
    "list": "配列型（NEXAでは array が正式名）。",
    "dict": "辞書型。`let x: dict = {a: 1}`",
    "bytes": "バイト列型。",
}

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)


def load_packages():
    candidates = [
        os.environ.get("NEXA_PACKAGES_JSON"),
        os.path.join(_ROOT, "editor", "packages.json"),
        os.path.join(os.getcwd(), "editor", "packages.json"),
    ]
    for path in candidates:
        if path and os.path.isfile(path):
            try:
                with open(path, encoding="utf-8") as fh:
                    data = json.load(fh)
                if isinstance(data, dict):
                    return {str(k): [str(v) for v in vals]
                            for k, vals in data.items()
                            if isinstance(vals, list)}
            except (OSError, ValueError) as exc:
                log("packages.json load failed:", path, exc)
    return {}


PACKAGES = load_packages()


def find_nexa_binary():
    env = os.environ.get("NEXA_BIN")
    if env:
        return env if os.path.isfile(env) else None
    for name in ("nexa", "nexa.exe"):
        path = os.path.join(_ROOT, name)
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return shutil.which("nexa")


# ------------------------------------------------------------ text utils
# LSP positions count UTF-16 code units; Python strings count code points.

def utf16_len(text):
    return len(text.encode("utf-16-le")) // 2


def col_to_index(line, col):
    """UTF-16 column -> Python string index within one line."""
    units = 0
    for i, ch in enumerate(line):
        if units >= col:
            return i
        units += 2 if ord(ch) > 0xFFFF else 1
    return len(line)


def index_to_col(line, index):
    return utf16_len(line[:index])


IDENT_RE = re.compile(r"[^\W\d]\w*", re.UNICODE)


def word_at(lines, line_no, col):
    """Return (word, start_index, end_index) at an LSP position, or None."""
    if line_no < 0 or line_no >= len(lines):
        return None
    line = lines[line_no]
    idx = col_to_index(line, col)
    for m in IDENT_RE.finditer(line):
        if m.start() <= idx <= m.end() and m.start() < m.end():
            # Cursor just past the word end still counts (common in editors),
            # but not when it sits on whitespace after a gap.
            if idx == m.end() and idx > 0 and not (line[idx - 1].isalnum() or line[idx - 1] == "_"):
                continue
            return m.group(0), m.start(), m.end()
    return None


def make_range(lines, line_no, start_idx, end_idx):
    line = lines[line_no] if 0 <= line_no < len(lines) else ""
    return {
        "start": {"line": line_no, "character": index_to_col(line, start_idx)},
        "end": {"line": line_no, "character": index_to_col(line, end_idx)},
    }


# ------------------------------------------------------------- documents

class Document:
    def __init__(self, uri, text, version=None):
        self.uri = uri
        self.text = text
        self.version = version

    @property
    def lines(self):
        return self.text.split("\n")


IMPORT_RE = re.compile(
    r"""^\s*import\s+(?:
          "(?:pkg:)?(?P<quoted>[\w./-]+)"      # import "pkg:math" / "lib/util.nx"
        | '(?:pkg:)?(?P<squoted>[\w./-]+)'
        | (?P<bare>[\w.]+)                     # import math
        )(?:\s+as\s+(?P<alias>\w+))?""",
    re.VERBOSE,
)

# Python-style module names the runtime maps onto NEXA packages.
IMPORT_ALIASES = {
    "re": "regex", "os": "env", "sys": "system", "sqlite3": "sqlite",
    "subprocess": "process", "pathlib": "path", "datetime": "date",
    "urllib": "url",
}


def imported_packages(text):
    """alias -> package name for every import in the document."""
    result = {}
    for line in text.split("\n"):
        m = IMPORT_RE.match(line)
        if not m:
            continue
        raw = m.group("quoted") or m.group("squoted") or m.group("bare") or ""
        base = raw.rsplit("/", 1)[-1]
        if base.endswith(".nx"):
            base = base[:-3]
        pkg = IMPORT_ALIASES.get(base, base)
        alias = m.group("alias") or base
        if pkg in PACKAGES:
            result[alias] = pkg
    return result


DEF_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?:async\s+)?(?P<kind>fn|def|let|const|class|struct)\s+"
    r"(?P<name>[^\W\d]\w*)",
    re.UNICODE,
)
ASSIGN_RE = re.compile(
    r"^(?P<indent>[ \t]*)(?P<name>[^\W\d]\w*)\s*(?::\s*[\w\[\]]+\s*)?=(?!=)",
    re.UNICODE,
)
FOR_RE = re.compile(r"^\s*for\s+(?P<name>[^\W\d]\w*)\s+in\b", re.UNICODE)


def find_definitions(text):
    """All (name, kind, line_no, start_idx, end_idx, line_text) definitions."""
    defs = []
    for line_no, line in enumerate(text.split("\n")):
        m = DEF_RE.match(line)
        kind = None
        if m:
            kind = m.group("kind")
        else:
            m = FOR_RE.match(line) or ASSIGN_RE.match(line)
            if m:
                kind = "for" if line.lstrip().startswith("for ") else "let"
        if m:
            defs.append((m.group("name"), kind, line_no,
                         m.start("name"), m.end("name"), line.strip()))
    return defs


# ------------------------------------------------------------ diagnostics

# annotation name -> (acceptable literal kinds, display name)
ANNOTATIONS = {
    "i64": ({"int"}, "i64"), "int": ({"int"}, "int"),
    "integer": ({"int"}, "integer"),
    "f64": ({"float", "int"}, "f64"), "float": ({"float", "int"}, "float"),
    "double": ({"float", "int"}, "double"),
    "string": ({"string"}, "string"), "str": ({"string"}, "str"),
    "bool": ({"bool"}, "bool"), "boolean": ({"bool"}, "boolean"),
    "array": ({"array"}, "array"), "list": ({"array"}, "list"),
    "dict": ({"dict"}, "dict"), "object": ({"dict"}, "object"),
    "map": ({"dict"}, "map"),
    "bytes": ({"bytes"}, "bytes"),
}
LITERAL_KIND_NAMES = {
    "int": "整数", "float": "小数", "string": "文字列", "bool": "真偽値",
    "array": "配列", "dict": "辞書", "bytes": "バイト列", "null": "null",
}

ANNOTATED_ASSIGN_RE = re.compile(
    r"^\s*(?:let|const)?\s*(?P<name>[^\W\d]\w*)\s*:\s*(?P<type>[A-Za-z_]\w*)\s*=(?!=)\s*(?P<rhs>.+?)\s*$",
    re.UNICODE,
)


def literal_kind(rhs):
    """Kind of a literal RHS, or None if it is not a plain literal."""
    rhs = rhs.rstrip(";").strip()
    # Drop a trailing line comment that is outside any string (approximation:
    # only when the RHS itself is not a string literal).
    if not rhs.startswith(('"', "'", 'b"', "b'")):
        rhs = re.split(r"\s+(?://|#)", rhs)[0].strip().rstrip(";").strip()
    if re.fullmatch(r"[+-]?(0[xX][0-9a-fA-F_]+|0[bB][01_]+|[0-9][0-9_]*)", rhs):
        return "int"
    if re.fullmatch(r"[+-]?([0-9][0-9_]*)?\.[0-9_]+([eE][+-]?[0-9]+)?"
                    r"|[+-]?[0-9][0-9_]*[eE][+-]?[0-9]+", rhs):
        return "float"
    if rhs in ("true", "false", "True", "False"):
        return "bool"
    if rhs in ("null", "None"):
        return "null"
    if re.fullmatch(r"b(\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*')", rhs):
        return "bytes"
    if re.fullmatch(r"(\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*')", rhs):
        return "string"
    if rhs.startswith("["):
        return "array"
    if rhs.startswith("{"):
        return "dict"
    return None


def type_diagnostics(doc):
    diags = []
    lines = doc.lines
    for line_no, line in enumerate(lines):
        stripped = line.lstrip()
        if stripped.startswith(("//", "#")):
            continue
        m = ANNOTATED_ASSIGN_RE.match(line)
        if not m:
            continue
        ann = ANNOTATIONS.get(m.group("type"))
        if not ann:
            continue
        kind = literal_kind(m.group("rhs"))
        if kind is None or kind in ann[0]:
            continue
        diags.append({
            "range": make_range(lines, line_no, m.start("rhs"), len(line.rstrip())),
            "severity": 2,  # Warning: annotations are not enforced at runtime
            "source": SERVER_NAME,
            "message": "型注釈 %s に対して%sリテラルが代入されています"
                       % (ann[1], LITERAL_KIND_NAMES.get(kind, kind)),
        })
    return diags


CHECK_ERROR_RE = re.compile(r"^(\d+)行目:\s*(.+)$")


def uri_to_path(uri):
    if not uri.startswith("file://"):
        return None
    path = urllib.request.url2pathname(urllib.parse.urlparse(uri).path)
    return path or None


def check_diagnostics(doc):
    """Run `nexa check` on a temp copy; return diagnostics or None if the
    check could not run at all (caller then uses the fallback)."""
    if os.environ.get("NEXA_LSP_NO_CHECK") == "1":
        return None
    binary = find_nexa_binary()
    if not binary:
        return None
    doc_path = uri_to_path(doc.uri)
    tmp_dir = None
    if doc_path:
        candidate = os.path.dirname(os.path.abspath(doc_path))
        if os.path.isdir(candidate) and os.access(candidate, os.W_OK):
            tmp_dir = candidate  # keeps relative imports resolvable
    tmp_path = None
    try:
        fd, tmp_path = tempfile.mkstemp(
            prefix=".nexa-lsp-", suffix=".nx", dir=tmp_dir)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(doc.text)
        proc = subprocess.run(
            [binary, "check", tmp_path],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=5, cwd=tmp_dir or None)
    except (OSError, subprocess.TimeoutExpired) as exc:
        log("nexa check failed to run:", exc)
        return None
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
    if proc.returncode == 0:
        return []
    output = (proc.stdout + proc.stderr).decode("utf-8", "replace")
    lines = doc.lines
    diags = []
    seen = set()
    for raw in output.splitlines():
        m = CHECK_ERROR_RE.match(raw.strip())
        if not m:
            continue
        line_no = min(max(int(m.group(1)) - 1, 0), max(len(lines) - 1, 0))
        message = m.group(2).strip()
        if (line_no, message) in seen:
            continue
        seen.add((line_no, message))
        line_text = lines[line_no] if lines else ""
        start = len(line_text) - len(line_text.lstrip())
        diags.append({
            "range": make_range(lines, line_no, start, max(len(line_text.rstrip()), start + 1)),
            "severity": 1,  # Error
            "source": "nexa check",
            "message": message,
        })
    if not diags:
        # Non-zero exit without a parseable line: surface the first line.
        first = next((l.strip() for l in output.splitlines() if l.strip()), "")
        if first:
            diags.append({
                "range": make_range(lines, 0, 0, 1),
                "severity": 1,
                "source": "nexa check",
                "message": first,
            })
    return diags


def fallback_diagnostics(doc):
    """Bracket / unterminated-string scan, used only without `nexa check`."""
    diags = []
    lines = doc.lines
    stack = []
    pairs = {")": "(", "]": "[", "}": "{"}
    for line_no, line in enumerate(lines):
        i = 0
        while i < len(line):
            ch = line[i]
            if line.startswith("//", i) or ch == "#":
                break
            if ch in "\"'":
                j = i + 1
                while j < len(line) and line[j] != ch:
                    j += 2 if line[j] == "\\" else 1
                if j >= len(line):
                    diags.append({
                        "range": make_range(lines, line_no, i, len(line)),
                        "severity": 1, "source": SERVER_NAME,
                        "message": "文字列が閉じていません",
                    })
                    i = len(line)
                    break
                i = j + 1
                continue
            if ch in "([{":
                stack.append((ch, line_no, i))
            elif ch in pairs:
                if stack and stack[-1][0] == pairs[ch]:
                    stack.pop()
                else:
                    diags.append({
                        "range": make_range(lines, line_no, i, i + 1),
                        "severity": 1, "source": SERVER_NAME,
                        "message": "対応する開き括弧のない %s です" % ch,
                    })
            i += 1
    for ch, line_no, idx in stack:
        diags.append({
            "range": make_range(lines, line_no, idx, idx + 1),
            "severity": 1, "source": SERVER_NAME,
            "message": "%s が閉じていません" % ch,
        })
    return diags


def compute_diagnostics(doc):
    diags = check_diagnostics(doc)
    if diags is None:
        diags = fallback_diagnostics(doc)
    diags.extend(type_diagnostics(doc))
    diags.sort(key=lambda d: (d["range"]["start"]["line"],
                              d["range"]["start"]["character"],
                              d["severity"]))
    return diags


# ------------------------------------------------------------- completion

# LSP CompletionItemKind values
KIND_FUNCTION, KIND_VARIABLE, KIND_CLASS = 3, 6, 7
KIND_MODULE, KIND_KEYWORD, KIND_PROPERTY = 9, 14, 10


def completion_items(doc, line_no, col):
    lines = doc.lines
    line = lines[line_no] if 0 <= line_no < len(lines) else ""
    prefix = line[:col_to_index(line, col)]

    # import <partial>  ->  package names only
    if re.match(r'\s*import\s+["\']?(?:pkg:)?[\w-]*$', prefix):
        return [{
            "label": name,
            "kind": KIND_MODULE,
            "detail": "NEXAパッケージ（%d関数）" % len(funcs),
        } for name, funcs in sorted(PACKAGES.items())]

    # receiver.<partial>  ->  package functions, or value properties
    m = re.search(r"([^\W\d]\w*)\.([\w]*)$", prefix, re.UNICODE)
    if m:
        receiver = m.group(1)
        pkg = imported_packages(doc.text).get(receiver)
        if pkg is None and receiver in PACKAGES:
            pkg = receiver
        if pkg:
            return [{
                "label": fn,
                "kind": KIND_FUNCTION,
                "detail": "%s.%s" % (pkg, fn),
            } for fn in PACKAGES[pkg]]
        return [{
            "label": prop,
            "kind": KIND_PROPERTY,
            "detail": "プロパティ/メソッド",
        } for prop in PROPERTIES]

    items = []
    seen = set()

    def add(label, kind, detail):
        if label not in seen:
            seen.add(label)
            items.append({"label": label, "kind": kind, "detail": detail})

    for kw in KEYWORDS:
        add(kw, KIND_KEYWORD, "キーワード")
    for name, (sig, _desc) in BUILTINS.items():
        add(name, KIND_FUNCTION, sig)
    for alias, pkg in sorted(imported_packages(doc.text).items()):
        add(alias, KIND_MODULE, "import %s" % pkg)
    kind_map = {"fn": KIND_FUNCTION, "def": KIND_FUNCTION,
                "class": KIND_CLASS, "struct": KIND_CLASS}
    for name, kind, _ln, _s, _e, _txt in find_definitions(doc.text):
        add(name, kind_map.get(kind, KIND_VARIABLE), "このファイルで定義")
    return items


# ------------------------------------------------------------------ hover

def hover_text(doc, line_no, col):
    lines = doc.lines
    found = word_at(lines, line_no, col)
    if not found:
        return None
    word, start, end = found
    line = lines[line_no]

    # pkg.func / alias.func
    before = line[:start]
    m = re.search(r"([^\W\d]\w*)\.$", before, re.UNICODE)
    if m:
        receiver = m.group(1)
        pkg = imported_packages(doc.text).get(receiver)
        if pkg is None and receiver in PACKAGES:
            pkg = receiver
        if pkg and word in PACKAGES[pkg]:
            return ("```nexa\n%s.%s(...)\n```\n\nNEXAパッケージ `%s` の関数。"
                    % (pkg, word, pkg)), start, end

    if word in KEYWORDS:
        return ("```nexa\n%s\n```\n\n%s" % (word, KEYWORDS[word])), start, end
    if word in BUILTINS:
        sig, desc = BUILTINS[word]
        return ("```nexa\n%s\n```\n\n%s" % (sig, desc)), start, end
    if word in TYPE_NAMES:
        return ("```nexa\n%s\n```\n\n%s" % (word, TYPE_NAMES[word])), start, end
    pkg = imported_packages(doc.text).get(word)
    if pkg or word in PACKAGES:
        pkg = pkg or word
        funcs = PACKAGES[pkg]
        sample = ", ".join(funcs[:8]) + (" …" if len(funcs) > 8 else "")
        return ("```nexa\nimport %s\n```\n\nNEXAパッケージ（%d関数）: %s"
                % (pkg, len(funcs), sample)), start, end
    for name, kind, def_line, _s, _e, text in find_definitions(doc.text):
        if name == word:
            return ("```nexa\n%s\n```\n\n%d行目で定義（%s）。"
                    % (text, def_line + 1, kind)), start, end
    return None


# -------------------------------------------------------------- definition

def definition_location(doc, line_no, col):
    found = word_at(doc.lines, line_no, col)
    if not found:
        return None
    word = found[0]
    candidates = [d for d in find_definitions(doc.text) if d[0] == word]
    if not candidates:
        return None
    # Prefer the last definition at or before the cursor (shadowing).
    before = [d for d in candidates if d[2] <= line_no]
    chosen = before[-1] if before else candidates[0]
    _name, _kind, def_line, start, end, _text = chosen
    return {"uri": doc.uri,
            "range": make_range(doc.lines, def_line, start, end)}


# ------------------------------------------------------------------ server

class Server:
    def __init__(self, reader, writer):
        self.reader = reader
        self.writer = writer
        self.documents = {}
        self.shutdown_requested = False

    # -- transport ------------------------------------------------------
    def read_message(self):
        headers = {}
        while True:
            line = self.reader.readline()
            if not line:
                return None  # EOF
            line = line.strip()
            if not line:
                break
            if b":" in line:
                key, value = line.split(b":", 1)
                headers[key.strip().lower()] = value.strip()
        length = int(headers.get(b"content-length", b"0"))
        if length <= 0:
            return None
        body = b""
        while len(body) < length:
            chunk = self.reader.read(length - len(body))
            if not chunk:
                return None
            body += chunk
        try:
            return json.loads(body.decode("utf-8"))
        except ValueError as exc:
            log("bad JSON:", exc)
            return {}

    def send(self, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.writer.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        self.writer.flush()

    def reply(self, msg_id, result):
        self.send({"jsonrpc": "2.0", "id": msg_id, "result": result})

    def reply_error(self, msg_id, code, message):
        self.send({"jsonrpc": "2.0", "id": msg_id,
                   "error": {"code": code, "message": message}})

    def notify(self, method, params):
        self.send({"jsonrpc": "2.0", "method": method, "params": params})

    def publish_diagnostics(self, doc):
        self.notify("textDocument/publishDiagnostics", {
            "uri": doc.uri,
            "version": doc.version,
            "diagnostics": compute_diagnostics(doc),
        })

    # -- main loop ------------------------------------------------------
    def serve(self):
        while True:
            msg = self.read_message()
            if msg is None:
                return 0
            method = msg.get("method", "")
            params = msg.get("params") or {}
            msg_id = msg.get("id")
            log("recv", method, "id=", msg_id)
            try:
                exit_code = self.handle(method, params, msg_id)
            except Exception as exc:  # never die on one bad message
                log("handler error", method, repr(exc))
                if msg_id is not None:
                    self.reply_error(msg_id, -32603, "internal error: %s" % exc)
                continue
            if exit_code is not None:
                return exit_code

    def handle(self, method, params, msg_id):
        if method == "initialize":
            self.reply(msg_id, {
                "capabilities": {
                    "positionEncoding": "utf-16",
                    "textDocumentSync": {
                        "openClose": True,
                        "change": 1,  # Full
                        "save": {"includeText": False},
                    },
                    "completionProvider": {
                        "triggerCharacters": ["."],
                        "resolveProvider": False,
                    },
                    "hoverProvider": True,
                    "definitionProvider": True,
                },
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            })
        elif method == "initialized":
            pass
        elif method == "shutdown":
            self.shutdown_requested = True
            self.reply(msg_id, None)
        elif method == "exit":
            return 0 if self.shutdown_requested else 1
        elif method == "textDocument/didOpen":
            td = params.get("textDocument", {})
            doc = Document(td.get("uri", ""), td.get("text", ""),
                           td.get("version"))
            self.documents[doc.uri] = doc
            self.publish_diagnostics(doc)
        elif method == "textDocument/didChange":
            td = params.get("textDocument", {})
            doc = self.documents.get(td.get("uri", ""))
            if doc is None:
                doc = Document(td.get("uri", ""), "", td.get("version"))
                self.documents[doc.uri] = doc
            for change in params.get("contentChanges", []):
                if "range" in change:  # tolerate incremental clients
                    doc.text = apply_range_edit(doc.text, change)
                else:
                    doc.text = change.get("text", doc.text)
            doc.version = td.get("version", doc.version)
            self.publish_diagnostics(doc)
        elif method == "textDocument/didSave":
            doc = self.documents.get(params.get("textDocument", {}).get("uri", ""))
            if doc is not None:
                if "text" in params:
                    doc.text = params["text"]
                self.publish_diagnostics(doc)
        elif method == "textDocument/didClose":
            uri = params.get("textDocument", {}).get("uri", "")
            self.documents.pop(uri, None)
            self.notify("textDocument/publishDiagnostics",
                        {"uri": uri, "diagnostics": []})
        elif method in ("textDocument/completion", "textDocument/hover",
                        "textDocument/definition"):
            doc, line_no, col = self.position_params(params)
            if doc is None:
                self.reply(msg_id, [] if method.endswith("completion") else None)
            elif method == "textDocument/completion":
                self.reply(msg_id, {
                    "isIncomplete": False,
                    "items": completion_items(doc, line_no, col),
                })
            elif method == "textDocument/hover":
                found = hover_text(doc, line_no, col)
                if not found:
                    self.reply(msg_id, None)
                else:
                    text, start, end = found
                    self.reply(msg_id, {
                        "contents": {"kind": "markdown", "value": text},
                        "range": make_range(doc.lines, line_no, start, end),
                    })
            else:
                self.reply(msg_id, definition_location(doc, line_no, col))
        elif msg_id is not None:
            self.reply_error(msg_id, -32601, "method not found: %s" % method)
        # unknown notifications are ignored
        return None

    def position_params(self, params):
        uri = params.get("textDocument", {}).get("uri", "")
        pos = params.get("position", {})
        return (self.documents.get(uri),
                int(pos.get("line", 0)), int(pos.get("character", 0)))


def apply_range_edit(text, change):
    lines = text.split("\n")
    rng = change["range"]
    start, end = rng["start"], rng["end"]

    def offset(line_no, col):
        line_no = min(max(line_no, 0), len(lines) - 1)
        return (sum(len(l) + 1 for l in lines[:line_no])
                + col_to_index(lines[line_no], col))

    return (text[:offset(start["line"], start["character"])]
            + change.get("text", "")
            + text[offset(end["line"], end["character"]):])


def main(argv):
    if "--version" in argv:
        print("%s %s" % (SERVER_NAME, SERVER_VERSION))
        return 0
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    server = Server(sys.stdin.buffer, sys.stdout.buffer)
    return server.serve()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
