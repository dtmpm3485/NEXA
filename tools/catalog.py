from pathlib import Path
import inspect, json
from worker import API
deps={'discord':['http','json','websocket'],'http':['json','url'],'websocket':['url']}
root=Path(__file__).resolve().parents[1]
docs=['# ライブラリ関数一覧','', '各行は import "pkg:名前" as 別名 で読み込めます。a, b, c, d は引数の順序を示します。',
      'discord は REST の主要操作に加え、api(method,path,data) で任意の Discord API エンドポイントを呼べます。','']
for pkg,functions in API.items():
    version='1.4.0' if pkg=='discord' else '1.0.0' if pkg in {
        'process','logging','args','tasks','bytes','secrets','shlex','fnmatch','ipaddress','compress','itertools','xml'} else '1.1.0' if pkg=='crypto' else '1.2.0' if pkg=='hash' else '1.3.0' if pkg in {
        'tcp','http'} else '1.2.0' if pkg in {
        'csv','json','regex','time','sqlite','websocket','math','fs'} else '1.1.0'
    path=root/'registry'/pkg/version;path.mkdir(parents=True,exist_ok=True)
    manifest=dict(name=pkg,version=version,dependencies={key:'^1.0.0' for key in deps.get(pkg,[])})
    (path/'nexa.json').write_text(json.dumps(manifest,indent=2)+'\n')
    lines=[];docs.extend(['## '+pkg,''])
    for name,fn in functions.items():
        if name.startswith('__'):continue
        count=sum(1 for p in inspect.signature(fn).parameters.values()
                  if p.default is inspect.Parameter.empty
                  and p.kind in (p.POSITIONAL_ONLY,p.POSITIONAL_OR_KEYWORD))
        args=', '.join('abcdefgh'[:count])
        lines.append(f'fn {name}({args}) {{ return __host("{pkg}.{name}", [{args}]) }}')
        docs.append(f'- `{pkg}.{name}({args})`')
    docs.append('')
    text='\n'.join(lines)+'\n'
    if pkg=='discord':
        text+=(root/'tools'/'framework.nx').read_text()
        docs.extend(['', 'Botフレームワーク層: new_bot / on / command / slash_command / component / view / check / cooldown / every / add_cog / help_text / ctx_send / ctx_reply / convert_value / wait_until / run_bot / run_bot_shards', ''])
    (path/'main.nx').write_text(text)
docs.extend(['## requests', '',
 '- `requests.get(url)`', '- `requests.post(url, body)`', '- `requests.post_json(url, data)`',
 '- `requests.request(method, url, body, headers)`', '- `requests.head(url)`',
 '- `requests.put(url, body)`', '- `requests.patch(url, body)`', '- `requests.delete(url)`',
 '- `requests.get_headers(url, headers)`', '- `requests.request_json(method, url, data, headers)`',
 '', '戻り値には status、status_code、body、text、headers が入ります。']+[''])
(root/'API.md').write_text('\n'.join(docs))
print(len(API)+1,sum(map(len,API.values()))+10)
