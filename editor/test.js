const assert = require("node:assert")
const Module = require("module")
const original = Module._load
let provider
Module._load = function(id, ...args) {
    if (id !== "vscode") return original.call(this,id,...args)
    return {CompletionItemKind:{Method:1,Variable:2,Module:3},
        CompletionItem:class {constructor(label){this.label=label}},
        languages:{registerCompletionItemProvider(lang,p){assert.equal(lang,"nexa");provider=p}}}
}
require("./extension").activate({subscriptions:[]})
const hints = source => {
    const text=source.split("\n").pop()
    return provider.provideCompletionItems({lineAt:()=>({text}),getText:()=>source},{character:text.length}).map(v=>v.label)
}
assert.equal(hints("import ").length,59)
assert(hints("import requests as web\nweb.").includes("get"))
assert(hints("let 商品 = 2\n").includes("商品"))
assert(hints("sample.").includes("unique"))
console.log("VS Code completion fixtures passed")
