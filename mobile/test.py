from playwright.sync_api import sync_playwright
from pathlib import Path
import sys,os
base=Path(__file__).resolve().parent
with sync_playwright() as p:
    wk='webkit' in sys.argv
    b=p.webkit.launch() if wk else p.chromium.launch(executable_path=os.getenv('NEXA_CHROME'),args=['--no-sandbox'])
    page=b.new_page(viewport={'width':375,'height':667},is_mobile=True,has_touch=True)
    page.on('pageerror',lambda e:print('error',e))
    page.goto((base/'NEXA-Mobile.html').as_uri())
    def run(code=None,expect='完了'):
        if code is not None:page.fill('#src',code)
        page.click('#run')
        page.wait_for_function('document.querySelector("#status").textContent !== "実行中"',timeout=14000)
        state=page.inner_text('#status');out=page.text_content('#output')
        print(state,out[:95],flush=True)
        assert state==expect
        return out
    assert '0xff' in run()
    for width,height in [(320,568),(375,667),(390,844),(1280,800)]:
        page.set_viewport_size({'width':width,'height':height})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    for label in ['じゃんけん','確率分岐','新しい文法','名前を入力']:
        page.select_option('#samples',label=label)
        if label=='名前を入力':page.fill('#stdin','NEXA')
        out=run()
        if label=='新しい文法':assert '語本日' in out
        if label=='名前を入力':assert 'NEXA' in out
    assert run('print("A") sleep(0.03) print("B")').strip()=='A\nB'
    assert run('let a:auto=1 try {a="oops"} catch e {print(a)}').strip()=='1'
    assert '未定義'  in run('print(missing)','エラー')
    assert '外部' in run('import requests','エラー')
    page.fill('#src','while true {}')
    page.click('#run');page.click('#run');assert page.inner_text('#status')=='停止'
    assert run('print(7*6)').strip()=='42'
    with page.expect_download(timeout=5000) as file:
        page.click('#save')
    assert file.value.path().read_text()=='print(7*6)'
    page.set_input_files('#file',base.parent/'examples/modern.nx')
    page.wait_for_function('document.querySelector("#src").value.startsWith("fn greet")')
    page.reload()
    assert page.input_value('#src').startswith('fn greet')
    b.close()
