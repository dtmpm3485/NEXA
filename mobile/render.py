from pathlib import Path
import json
root=Path(__file__).resolve().parent
demos={'はじめの一歩':'''数値 = 255
print("Hello, NEXA!")
print(数値.hex, 数値.bin)

得点 = [65, 80, 95]
平均 = 得点.sum / 得点.len
print("平均", 平均)''','じゃんけん':'''手 = ["グー", "チョキ", "パー"]
自分 = random(0, 2)
相手 = random(0, 2)
print("自分", 手[自分])
print("相手", 手[相手])
if 自分 == 相手 {
    print("あいこ")
} else {
    print("勝ち" if (自分+1)%3 == 相手 else "負け")
}''','名前を入力':'name = input()\nprint("こんにちは、{name}！")','確率分岐':'repeat 5 {\n    chance 20% { print("当たり") }\n    else { print("はずれ") }\n}', '新しい文法':(root.parent/'examples/modern.nx').read_text(),'空のファイル':''}
text=(root/'page.in').read_text().replace('__ENGINE__',(root/'engine.js').read_text()).replace('__DEMOS__',json.dumps(demos,ensure_ascii=False))
credits='\n'.join((root.parent/'notices'/k).read_text() for k in ['emscripten.txt','wasm-libcxx.txt','wasm-libcxxabi.txt'])
text=text.replace('</html>', '<!--\n'+credits.replace('--','- -')+'\n--></html>')
(root/'NEXA-Mobile.html').write_text(text)
