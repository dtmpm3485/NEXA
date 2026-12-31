const vscode = require('vscode')
const libs = require('./packages.json')
const keywords = 'if else for in while let const fn chance match repeat print input sleep now random async await try catch throw return import class struct'.split(' ')
const props = 'len length hex oct bin int float str reverse sort unique base64 bytes duration trim upper lower first last sum filter map split join'.split(' ')
exports.activate = context => {
    const provider = {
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
    context.subscriptions.push(vscode.languages.registerCompletionItemProvider('nexa',provider,'.'))
}
