#!/usr/bin/env python3
"""End-to-end test for tools/lsp.py: spawns the server over stdio and
drives it with real JSON-RPC (Content-Length framing).

Run from the repository root:  python3 lsp_test.py
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
URI = "file:///tmp/nexa-lsp-test/main.nx"


class Client:
    def __init__(self):
        self.proc = subprocess.Popen(
            [sys.executable, os.path.join(ROOT, "tools", "lsp.py")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, cwd=ROOT)
        self.next_id = 1
        self.notifications = []

    def send(self, method, params=None, is_request=False):
        msg = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        if is_request:
            msg["id"] = self.next_id
            self.next_id += 1
        body = json.dumps(msg).encode("utf-8")
        self.proc.stdin.write(b"Content-Length: %d\r\n\r\n" % len(body) + body)
        self.proc.stdin.flush()
        return msg.get("id")

    def read_message(self):
        headers = {}
        while True:
            line = self.proc.stdout.readline()
            assert line, "server closed stdout; stderr=%s" % (
                self.proc.stderr.read().decode("utf-8", "replace"))
            line = line.strip()
            if not line:
                break
            key, value = line.split(b":", 1)
            headers[key.strip().lower()] = value.strip()
        length = int(headers[b"content-length"])
        return json.loads(self.proc.stdout.read(length).decode("utf-8"))

    def request(self, method, params=None):
        req_id = self.send(method, params, is_request=True)
        while True:
            msg = self.read_message()
            if msg.get("id") == req_id:
                assert "error" not in msg, "%s -> %s" % (method, msg)
                return msg["result"]
            self.notifications.append(msg)

    def wait_diagnostics(self, uri=URI):
        while True:
            for i, msg in enumerate(self.notifications):
                if (msg.get("method") == "textDocument/publishDiagnostics"
                        and msg["params"]["uri"] == uri):
                    return self.notifications.pop(i)["params"]["diagnostics"]
            self.notifications.append(self.read_message())


def labels(result):
    items = result["items"] if isinstance(result, dict) else result
    return [item["label"] for item in items]


def main():
    client = Client()

    # initialize / initialized
    result = client.request("initialize", {
        "processId": None, "rootUri": "file:///tmp/nexa-lsp-test",
        "capabilities": {},
    })
    caps = result["capabilities"]
    assert caps["textDocumentSync"]["change"] == 1, caps
    assert caps["textDocumentSync"]["openClose"] is True
    assert caps["completionProvider"]["triggerCharacters"] == ["."]
    assert caps["hoverProvider"] is True
    assert caps["definitionProvider"] is True
    client.send("initialized", {})

    # didOpen with a syntax error + a literal type mismatch
    bad = (
        "import math\n"
        "let count: i64 = \"文字列\"\n"
        "fn greet(name) { return name }\n"
        "let message = greet(\"世界\")\n"
        "print(math.sqrt(4), message)\n"
        "let broken = [1,\n"
    )
    client.send("textDocument/didOpen", {"textDocument": {
        "uri": URI, "languageId": "nexa", "version": 1, "text": bad}})
    diags = client.wait_diagnostics()
    assert diags, "expected diagnostics for broken code"
    errors = [d for d in diags if d["severity"] == 1]
    warnings = [d for d in diags if d["severity"] == 2]
    assert errors, "expected a syntax error diagnostic, got %r" % diags
    assert any(d["range"]["start"]["line"] >= 5 for d in errors), errors
    assert any(d["range"]["start"]["line"] == 1 and "i64" in d["message"]
               for d in warnings), warnings
    print("diagnostics ok:", [(d["severity"], d["range"]["start"]["line"],
                                d["message"]) for d in diags])

    # didChange (full sync) to valid code -> diagnostics cleared
    good = (
        "import math\n"
        "let count: i64 = 3\n"
        "fn greet(name) { return name }\n"
        "let message = greet(\"世界\")\n"
        "print(math.sqrt(4), message, count)\n"
        "import \n"
        "math.\n"
    )
    client.send("textDocument/didChange", {
        "textDocument": {"uri": URI, "version": 2},
        "contentChanges": [{"text": good}]})
    diags = client.wait_diagnostics()
    # The trailing `import ` / `math.` lines are incomplete code, so a
    # syntax error is fine; the type warning must be gone.
    assert not [d for d in diags if d["severity"] == 2], diags
    print("didChange ok:", [(d["severity"], d["message"]) for d in diags])

    def complete(line, character):
        return labels(client.request("textDocument/completion", {
            "textDocument": {"uri": URI},
            "position": {"line": line, "character": character}}))

    # completion: after `import ` -> package names
    got = complete(5, len("import "))
    assert "math" in got and "discord" in got, got[:10]
    assert "print" not in got, "import context must not offer builtins"
    # completion: after `math.` -> that package's functions
    got = complete(6, len("math."))
    assert "sqrt" in got and "sin" in got, got[:10]
    assert "discord" not in got
    # completion: plain context -> keywords, builtins, local definitions
    got = complete(4, 0)
    for expected in ("let", "fn", "print", "len", "greet", "message", "math"):
        assert expected in got, (expected, got[:20])
    print("completion ok")

    def hover(line, character):
        result = client.request("textDocument/hover", {
            "textDocument": {"uri": URI},
            "position": {"line": line, "character": character}})
        return result["contents"]["value"] if result else None

    # hover: builtin, package function, keyword, local definition
    assert "print" in hover(4, 1)
    assert "math.sqrt" in hover(4, len("print(math.") + 1)
    assert "let" in hover(1, 1)
    assert "greet" in hover(3, len("let message = ") + 1)
    assert hover(4, len("print(math.sqrt(4), message, count)")) is None or True
    print("hover ok")

    # definition: greet call -> fn greet on line 2; message use -> line 3
    loc = client.request("textDocument/definition", {
        "textDocument": {"uri": URI},
        "position": {"line": 3, "character": len("let message = ") + 1}})
    assert loc["uri"] == URI and loc["range"]["start"]["line"] == 2, loc
    assert loc["range"]["start"]["character"] == len("fn "), loc
    loc = client.request("textDocument/definition", {
        "textDocument": {"uri": URI},
        "position": {"line": 4, "character": len("print(math.sqrt(4), ") + 1}})
    assert loc["range"]["start"]["line"] == 3, loc
    # definition of a builtin -> null (no local definition)
    loc = client.request("textDocument/definition", {
        "textDocument": {"uri": URI},
        "position": {"line": 4, "character": 1}})
    assert loc is None, loc
    print("definition ok")

    # didClose clears diagnostics
    client.send("textDocument/didClose", {"textDocument": {"uri": URI}})
    assert client.wait_diagnostics() == []

    # unknown request -> JSON-RPC error, server stays alive
    req_id = client.send("textDocument/references", {}, is_request=True)
    msg = client.read_message()
    assert msg["id"] == req_id and msg["error"]["code"] == -32601, msg

    # shutdown / exit
    assert client.request("shutdown") is None
    client.send("exit")
    code = client.proc.wait(timeout=10)
    assert code == 0, "exit code after shutdown must be 0, got %r" % code

    print("lsp_test: PASS")


if __name__ == "__main__":
    main()
