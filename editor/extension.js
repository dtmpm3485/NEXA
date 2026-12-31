const vscode = require('vscode')
const { spawn } = require('child_process')
const libs = require('./packages.json')
const keywords = 'if else for in while let const fn chance match repeat print input sleep now random async await try catch throw return import class struct'.split(' ')
const props = 'len length hex oct bin int float str reverse sort unique base64 bytes duration trim upper lower first last sum filter map split join'.split(' ')

// ---------------------------------------------------------------------------
// Local completion (fallback; also used until the language server is ready)
// ---------------------------------------------------------------------------
const localProvider = {
    provideCompletionItems(doc, pos) {
        const line = doc.lineAt(pos).text.slice(0,pos.character)
        const receiver = line.match(/([a-z_]\w*)\.[a-z_]*$/i)
        const words = new Set(keywords)
        let kind = vscode.CompletionItemKind.Variable
        if (/^\s*import\s+\w*$/.test(line)) {
            kind = vscode.CompletionItemKind.Module
            return Object.keys(libs).map(x=>new vscode.CompletionItem(x,kind))
        }
        if(receiver) {
            const name = receiver[1]
            let key = name
            for (const m of doc.getText().matchAll(/^\s*import\s+(\w+)\s+as\s+(\w+)/gm)) if(m[2]===name) key=m[1]
            return (libs[key] || props).map(x=>new vscode.CompletionItem(x,vscode.CompletionItemKind.Method))
        }
        for (const m of doc.getText().matchAll(/(?:\b(?:fn|let|const|class)\s+|^\s*)([\p{L}_][\p{L}\d_]*)\s*(?:=|\(|:)/gmu)) words.add(m[1])
        return [...words].map(x=>new vscode.CompletionItem(x,kind))
    }
}

// ---------------------------------------------------------------------------
// Minimal LSP client (no vscode-languageclient dependency).
// Starts `nexa lsp` (configurable via nexa.lsp.command / nexa.lsp.args),
// forwards completion / hover / definition and shows publishDiagnostics.
// If the server cannot start or dies, the local provider above takes over.
// ---------------------------------------------------------------------------
const LSP_KIND = { // LSP CompletionItemKind -> vscode.CompletionItemKind
    2:'Method',3:'Function',4:'Constructor',5:'Field',6:'Variable',7:'Class',
    8:'Interface',9:'Module',10:'Property',14:'Keyword',15:'Snippet',
    21:'Constant',22:'Struct'
}

class LspClient {
    constructor(context, onReady, onDown) {
        this.context = context
        this.onReady = onReady
        this.onDown = onDown
        this.nextId = 1
        this.pending = new Map()
        this.buffer = Buffer.alloc(0)
        this.ready = false
        this.openDocs = new Set()
        this.output = vscode.window && vscode.window.createOutputChannel
            ? vscode.window.createOutputChannel('NEXA LSP') : null
        this.diagnostics = vscode.languages.createDiagnosticCollection
            ? vscode.languages.createDiagnosticCollection('nexa') : null
        if (this.diagnostics) context.subscriptions.push(this.diagnostics)
    }
    log(text) { if (this.output) this.output.appendLine(text) }
    start() {
        const cfg = vscode.workspace && vscode.workspace.getConfiguration
            ? vscode.workspace.getConfiguration('nexa') : null
        const get = (key, fallback) => {
            const value = cfg && cfg.get ? cfg.get(key) : undefined
            return value === undefined || value === null ? fallback : value
        }
        if (get('lsp.enabled', true) === false) return
        const command = get('lsp.command', 'nexa')
        const args = get('lsp.args', ['lsp'])
        const folders = vscode.workspace && vscode.workspace.workspaceFolders
        const cwd = folders && folders[0] ? folders[0].uri.fsPath : undefined
        try {
            this.proc = spawn(command, args, { cwd })
        } catch (e) {
            this.log(`failed to start ${command}: ${e.message}`)
            return
        }
        this.proc.stdout.on('data', chunk => this.onData(chunk))
        if (this.proc.stderr) this.proc.stderr.on('data', chunk => this.log(String(chunk).trimEnd()))
        this.proc.on('error', e => {
            this.log(`language server error: ${e.message} (local completion only)`)
            this.down()
        })
        this.proc.on('exit', (code) => {
            if (this.ready) this.log(`language server exited (${code}); local completion only`)
            this.down()
        })
        this.request('initialize', {
            processId: process.pid,
            rootUri: folders && folders[0] ? folders[0].uri.toString() : null,
            capabilities: {}
        }).then(() => {
            this.notify('initialized', {})
            this.ready = true
            for (const doc of (vscode.workspace && vscode.workspace.textDocuments) || []) this.didOpen(doc)
            this.onReady()
        }).catch(e => this.log(`initialize failed: ${e.message}`))
    }
    down() {
        const wasReady = this.ready
        this.ready = false
        for (const { reject } of this.pending.values()) reject(new Error('server down'))
        this.pending.clear()
        if (wasReady) this.onDown()
    }
    send(payload) {
        if (!this.proc || !this.proc.stdin.writable) return
        const body = Buffer.from(JSON.stringify(payload), 'utf8')
        this.proc.stdin.write(`Content-Length: ${body.length}\r\n\r\n`)
        this.proc.stdin.write(body)
    }
    request(method, params) {
        const id = this.nextId++
        return new Promise((resolve, reject) => {
            this.pending.set(id, { resolve, reject })
            this.send({ jsonrpc: '2.0', id, method, params })
        })
    }
    notify(method, params) { this.send({ jsonrpc: '2.0', method, params }) }
    onData(chunk) {
        this.buffer = Buffer.concat([this.buffer, chunk])
        for (;;) {
            const headerEnd = this.buffer.indexOf('\r\n\r\n')
            if (headerEnd < 0) return
            const header = this.buffer.slice(0, headerEnd).toString('ascii')
            const match = /Content-Length:\s*(\d+)/i.exec(header)
            if (!match) { this.buffer = this.buffer.slice(headerEnd + 4); continue }
            const length = Number(match[1])
            if (this.buffer.length < headerEnd + 4 + length) return
            const body = this.buffer.slice(headerEnd + 4, headerEnd + 4 + length)
            this.buffer = this.buffer.slice(headerEnd + 4 + length)
            let msg
            try { msg = JSON.parse(body.toString('utf8')) } catch { continue }
            if (msg.id !== undefined && this.pending.has(msg.id)) {
                const { resolve, reject } = this.pending.get(msg.id)
                this.pending.delete(msg.id)
                if (msg.error) reject(new Error(msg.error.message || 'LSP error'))
                else resolve(msg.result)
            } else if (msg.method === 'textDocument/publishDiagnostics') {
                this.applyDiagnostics(msg.params)
            }
        }
    }
    applyDiagnostics(params) {
        if (!this.diagnostics || !params) return
        const uri = vscode.Uri.parse(params.uri)
        const items = (params.diagnostics || []).map(d => {
            const range = new vscode.Range(
                d.range.start.line, d.range.start.character,
                d.range.end.line, d.range.end.character)
            const severity = [vscode.DiagnosticSeverity.Error,
                vscode.DiagnosticSeverity.Warning,
                vscode.DiagnosticSeverity.Information,
                vscode.DiagnosticSeverity.Hint][(d.severity || 1) - 1]
            const diag = new vscode.Diagnostic(range, d.message, severity)
            diag.source = d.source || 'nexa'
            return diag
        })
        this.diagnostics.set(uri, items)
    }
    isNexa(doc) { return doc && doc.languageId === 'nexa' }
    didOpen(doc) {
        if (!this.ready || !this.isNexa(doc)) return
        const uri = doc.uri.toString()
        if (this.openDocs.has(uri)) return
        this.openDocs.add(uri)
        this.notify('textDocument/didOpen', { textDocument: {
            uri, languageId: 'nexa', version: doc.version, text: doc.getText() } })
    }
    didChange(doc) {
        if (!this.ready || !this.isNexa(doc)) return
        if (!this.openDocs.has(doc.uri.toString())) return this.didOpen(doc)
        this.notify('textDocument/didChange', {
            textDocument: { uri: doc.uri.toString(), version: doc.version },
            contentChanges: [{ text: doc.getText() }] }) // full sync
    }
    didClose(doc) {
        if (!this.isNexa(doc)) return
        const uri = doc.uri.toString()
        if (this.diagnostics) this.diagnostics.delete(doc.uri)
        if (!this.ready || !this.openDocs.delete(uri)) return
        this.notify('textDocument/didClose', { textDocument: { uri } })
    }
    async stop() {
        if (!this.proc) return
        try {
            if (this.ready) {
                await Promise.race([
                    this.request('shutdown', null),
                    new Promise(r => setTimeout(r, 1000))])
                this.notify('exit', null)
            }
        } catch { /* already down */ }
        this.proc.kill()
    }
}

let client = null

exports.activate = context => {
    let localDisposable = null
    let lspDisposables = []
    const enableLocal = () => {
        if (!localDisposable)
            localDisposable = vscode.languages.registerCompletionItemProvider('nexa', localProvider, '.')
    }
    const disableLocal = () => {
        if (localDisposable && localDisposable.dispose) localDisposable.dispose()
        localDisposable = null
    }
    const position = (doc, pos) => ({
        textDocument: { uri: doc.uri.toString() },
        position: { line: pos.line, character: pos.character } })
    const enableLspProviders = () => {
        disableLocal()
        lspDisposables = [
            vscode.languages.registerCompletionItemProvider('nexa', {
                async provideCompletionItems(doc, pos) {
                    const result = await client.request('textDocument/completion', position(doc, pos))
                    const items = Array.isArray(result) ? result : (result && result.items) || []
                    return items.map(item => {
                        const kindName = LSP_KIND[item.kind]
                        const completion = new vscode.CompletionItem(
                            item.label,
                            kindName ? vscode.CompletionItemKind[kindName] : undefined)
                        if (item.detail) completion.detail = item.detail
                        return completion
                    })
                }
            }, '.'),
            vscode.languages.registerHoverProvider('nexa', {
                async provideHover(doc, pos) {
                    const result = await client.request('textDocument/hover', position(doc, pos))
                    if (!result || !result.contents) return null
                    const md = new vscode.MarkdownString(result.contents.value || '')
                    const range = result.range ? new vscode.Range(
                        result.range.start.line, result.range.start.character,
                        result.range.end.line, result.range.end.character) : undefined
                    return new vscode.Hover(md, range)
                }
            }),
            vscode.languages.registerDefinitionProvider('nexa', {
                async provideDefinition(doc, pos) {
                    const result = await client.request('textDocument/definition', position(doc, pos))
                    if (!result) return null
                    const loc = Array.isArray(result) ? result[0] : result
                    if (!loc) return null
                    return new vscode.Location(vscode.Uri.parse(loc.uri), new vscode.Range(
                        loc.range.start.line, loc.range.start.character,
                        loc.range.end.line, loc.range.end.character))
                }
            })
        ]
        context.subscriptions.push(...lspDisposables)
    }
    const disableLspProviders = () => {
        for (const d of lspDisposables) if (d && d.dispose) d.dispose()
        lspDisposables = []
        enableLocal()
    }

    enableLocal()
    try {
        client = new LspClient(context, enableLspProviders, disableLspProviders)
        const ws = vscode.workspace || {}
        if (ws.onDidOpenTextDocument)
            context.subscriptions.push(ws.onDidOpenTextDocument(doc => client.didOpen(doc)))
        if (ws.onDidChangeTextDocument)
            context.subscriptions.push(ws.onDidChangeTextDocument(e => client.didChange(e.document)))
        if (ws.onDidCloseTextDocument)
            context.subscriptions.push(ws.onDidCloseTextDocument(doc => client.didClose(doc)))
        if (ws.onDidSaveTextDocument)
            context.subscriptions.push(ws.onDidSaveTextDocument(doc => {
                if (client.ready && client.isNexa(doc))
                    client.notify('textDocument/didSave', { textDocument: { uri: doc.uri.toString() } })
            }))
        client.start()
    } catch (e) {
        client = null // local completion keeps working
    }
    context.subscriptions.push({ dispose: () => { disableLocal() } })
}

exports.deactivate = async () => {
    if (client) await client.stop()
    client = null
}
