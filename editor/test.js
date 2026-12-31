const assert = require("node:assert")
const Module = require("module")
const path = require("node:path")
const original = Module._load
const libs = require("./packages.json")

let provider
let hoverProvider
let definitionProvider
let diagnosticsSet = null
let openHandler = null
let lspConfig = { "lsp.enabled": false }

const disposable = () => ({ dispose() {} })
Module._load = function(id, ...args) {
    if (id !== "vscode") return original.call(this,id,...args)
    return {
        CompletionItemKind:{Method:1,Function:2,Variable:5,Class:6,Module:8,Property:9,Keyword:13},
        CompletionItem:class {constructor(label,kind){this.label=label;this.kind=kind}},
        Range:class {constructor(sl,sc,el,ec){this.start={line:sl,character:sc};this.end={line:el,character:ec}}},
        Diagnostic:class {constructor(range,message,severity){this.range=range;this.message=message;this.severity=severity}},
        DiagnosticSeverity:{Error:0,Warning:1,Information:2,Hint:3},
        MarkdownString:class {constructor(value){this.value=value}},
        Hover:class {constructor(contents,range){this.contents=contents;this.range=range}},
        Location:class {constructor(uri,range){this.uri=uri;this.range=range}},
        Uri:{parse:s=>({toString:()=>s,fsPath:s.replace("file://","")})},
        window:{createOutputChannel:()=>({appendLine(){}})},
        workspace:{
            getConfiguration:()=>({get:key=>lspConfig[key]}),
            textDocuments:[], workspaceFolders:undefined,
            onDidOpenTextDocument:fn=>{openHandler=fn;return disposable()},
            onDidChangeTextDocument:()=>disposable(),
            onDidCloseTextDocument:()=>disposable(),
            onDidSaveTextDocument:()=>disposable()
        },
        languages:{
            registerCompletionItemProvider(lang,p){assert.equal(lang,"nexa");provider=p;return disposable()},
            registerHoverProvider(lang,p){hoverProvider=p;return disposable()},
            registerDefinitionProvider(lang,p){definitionProvider=p;return disposable()},
            createDiagnosticCollection:()=>({set(uri,items){diagnosticsSet={uri:uri.toString(),items}},delete(){},dispose(){}})
        }
    }
}

// --- local completion (LSP disabled) ---
let extension = require("./extension")
extension.activate({subscriptions:[]})
const hints = source => {
    const text=source.split("\n").pop()
    return provider.provideCompletionItems({lineAt:()=>({text}),getText:()=>source},{character:text.length}).map(v=>v.label)
}
assert.equal(hints("import ").length,Object.keys(libs).length)
assert(hints("import ").includes("math"))
assert(hints("import requests as web\nweb.").includes("get"))
assert(hints("let 商品 = 2\n").includes("商品"))
assert(hints("sample.").includes("unique"))
console.log("VS Code completion fixtures passed")

// --- LSP client against the real tools/lsp.py ---
async function lspTest() {
    lspConfig = {
        "lsp.enabled": true,
        "lsp.command": process.env.PYTHON || "python3",
        "lsp.args": [path.join(__dirname, "..", "tools", "lsp.py")]
    }
    delete require.cache[require.resolve("./extension")]
    extension = require("./extension")
    hoverProvider = null
    extension.activate({subscriptions:[]})
    const deadline = Date.now() + 10000
    while (!hoverProvider) {
        assert(Date.now() < deadline, "LSP providers were not registered")
        await new Promise(r => setTimeout(r, 50))
    }
    const source = "import math\nfn greet(name) { return name }\nlet m = greet(\"x\")\nprint(math.sqrt(4), m)\nlet broken = [1,\n"
    const doc = {
        languageId: "nexa", version: 1,
        uri: { toString: () => "file:///tmp/nexa-editor-test.nx", fsPath: "/tmp/nexa-editor-test.nx" },
        getText: () => source,
        lineAt: pos => ({ text: source.split("\n")[pos.line] })
    }
    openHandler(doc)
    while (!diagnosticsSet) {
        assert(Date.now() < deadline, "no diagnostics from LSP server")
        await new Promise(r => setTimeout(r, 50))
    }
    assert(diagnosticsSet.items.length >= 1, "expected a syntax diagnostic")
    const items = await provider.provideCompletionItems(doc, {line:3, character:11})
    assert(items.map(v => v.label).includes("sqrt"), "math. completion via LSP")
    const hover = await hoverProvider.provideHover(doc, {line:3, character:1})
    assert(hover && hover.contents.value.includes("print"), "hover via LSP")
    const loc = await definitionProvider.provideDefinition(doc, {line:2, character:9})
    assert(loc && loc.range.start.line === 1, "definition via LSP")
    await extension.deactivate()
    console.log("VS Code LSP client fixtures passed")
}

lspTest().catch(e => { console.error(e); process.exit(1) })
