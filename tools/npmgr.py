"""NEXA package manager. No install hooks, no implicit remote lookups."""
import sys, os, json, re, hashlib, shutil, tempfile, subprocess
if os.name=="nt":import msvcrt
else:import fcntl
from pathlib import Path
from collections import defaultdict

ROOT=Path(sys.argv[1])
REG=Path(__file__).resolve().parents[1]/'registry'
STATE=ROOT/'.nexa'
DEST=STATE/'packages'
CACHE=STATE/'sources'
MAN=ROOT/'nexa.json'
LOCK=ROOT/'nexa.lock'
HELP="""NEXA 1.0.0-rc.1
nexa new NAME | run | build [--size | --release] | test | fmt | repl | extras NAME...
nexa init | search [word] | list | tree | verify
nexa install [name@^1.0.0 ...] [--frozen]
nexa install --path ./library
nexa install --github owner/repo [--ref tag]
nexa restore [--frozen] | update [name ...] | remove name ...
nexa [run|check] file.nx [--frozen] [-I dir]
nexa build file.nx -o executable [--frozen]
"""
def require(ok,msg):
    if not ok:raise ValueError(msg)
def valid(name):
    require(isinstance(name,str) and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*',name),f'パッケージ名が不正です {name}')
    return name
def read(path,default=None):
    return json.loads(path.read_text(encoding='utf8')) if path.is_file() else default
def write(path,data):
    tmp=path.with_name('.'+path.name+'.new')
    tmp.write_text(json.dumps(data,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8')
    os.replace(tmp,path)
def ver(s):
    require(re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',s),f'不正なバージョン {s}')
    return tuple(map(int,s.split('.')))
def matches(v,s):
    for rule in s.replace(',',' ').split():
        if rule in ('*','latest'):continue
        m=re.fullmatch(r'(\^|~|>=|<=|>|<|=)?(\d+\.\d+\.\d+)',rule)
        require(m,'不正な制約 '+rule)
        op=m[1] or '='
        x=ver(m[2]);a,b,c=x
        ceiling=(a+1,0,0) if a else ((0,b+1,0) if b else (0,0,c+1))
        if not {'=':v==x,'>':v>x,'<':v<x,'>=':v>=x,'<=':v<=x,
                '^':x<=v<ceiling,'~':x<=v<(a,b+1,0)}[op]:return False
    return bool(s.strip())
def files(root):
    for p in sorted(root.rglob('*')):
        rel=p.relative_to(root)
        if any(part in ('.git','.nexa','__pycache__') for part in rel.parts):continue
        require(not p.is_symlink(),'リンクを含むパッケージは利用できません')
        if p.is_file():yield p,rel
def digest(root):
    h=hashlib.sha256()
    for p,rel in files(root):
        h.update(str(rel).encode()+b'\0'+hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()
def copy(root,target):
    target.mkdir(parents=True)
    for p,rel in files(root):
        (target/rel).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,target/rel)
def meta(folder):
    m=read(folder/'nexa.json')
    require(m and (folder/'main.nx').is_file(),f'{folder} に nexa.json と main.nx が必要です')
    valid(m['name']);ver(m['version'])
    for n,r in m.get('dependencies',{}).items():valid(n);matches((1,0,0),r)
    return m
def cache(folder,origin):
    m=meta(folder);name=m['name'];version=m['version']
    require(not (REG/name).exists(),'同梱ライブラリ名は予約済みです')
    dest=CACHE/name/version
    if dest.exists():
        require(digest(dest)==digest(folder),'同一バージョンで内容が異なります。バージョンを上げてください')
    else:
        with tempfile.TemporaryDirectory(dir=STATE) as d:
            tmp=Path(d)/'pkg';copy(folder,tmp)
            dest.parent.mkdir(parents=True,exist_ok=True)
            tmp.rename(dest)
    return name,version
def git_package(repo,ref):
    require(re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',repo) and not repo.endswith('/..'),'owner/repo を指定してください')
    require(not ref or re.fullmatch(r'[a-zA-Z0-9_][a-zA-Z0-9_./-]*',ref),'ref が不正です')
    with tempfile.TemporaryDirectory(dir=STATE) as d:
        folder=Path(d)/'repo'
        cmd=['git','-c','core.hooksPath=/dev/null','clone','--depth','1','--single-branch']
        if ref:cmd+=['--branch',ref]
        subprocess.run(cmd+['--','https://github.com/'+repo,folder],check=True,timeout=90,
                       env=dict(os.environ,GIT_TERMINAL_PROMPT='0'))
        commit=subprocess.check_output(['git','-C',folder,'rev-parse','HEAD'],text=True).strip()
        return folder,cache(folder,repo),commit
def candidates(name):
    valid(name)
    root=(REG if (REG/name).exists() else CACHE)/name
    return {p.name:p for p in root.glob('*') if p.is_dir() and re.fullmatch(r'\d+\.\d+\.\d+',p.name)}
def solve(deps,locked,updates,frozen):
    reasons=[]
    def visit(req,chosen,trail):
        for n,v in chosen.items():
            if not all(matches(ver(v),r) for r in req[n]):
                reasons.append(n+' '+str(req[n]));return
        pending=[n for n in req if n not in chosen]
        if not pending:return chosen
        n=pending[0];versions=candidates(n)
        choices=sorted(versions,key=ver,reverse=True)
        old=locked.get(n,{}).get('version')
        if frozen:choices=[old] if old in versions else []
        elif n not in updates and old in choices:choices.remove(old);choices.insert(0,old)
        for v in choices:
            if not all(matches(ver(v),r) for r in req[n]):continue
            data=meta(versions[v])
            require((data['name'],data['version'])==(n,v),'パッケージ情報の不一致')
            new={k:list(vals) for k,vals in req.items()}
            for k,r in data.get('dependencies',{}).items():new.setdefault(k,[]).append(r)
            edges={**trail,n:list(data.get('dependencies',{}))}
            def cycle(k,path):
                if k in path:return True
                return any(cycle(c,path|{k}) for c in edges.get(k,[]))
            if cycle(n,set()):reasons.append('循環依存 '+n);continue
            result=visit(new,{**chosen,n:v},edges)
            if result is not None:return result
        reasons.append(n+' '+str(req[n]))
    res=visit({valid(n):[r] for n,r in deps.items()},{},{})
    require(res is not None,'依存関係を解決できません '+', '.join(reasons[:6]))
    return res
def verify(data):
    require({p.name for p in DEST.iterdir()}==set(data) if DEST.is_dir() else not data,'インストール状態が一致しません')
    for n,item in data.items():
        p=DEST/valid(n)
        require(p.is_dir() and not p.is_symlink() and digest(p)==item['sha256'],'整合性エラー '+n)
def commit(man,lock):
    with tempfile.TemporaryDirectory(dir=STATE) as d:
        tmp=Path(d);new=tmp/'new';new.mkdir()
        for n,row in lock['packages'].items():
            copy(candidates(n)[row['version']],new/n)
            require(digest(new/n)==row['sha256'],'コピー検証失敗')
        backup={p:p.read_bytes() if p.exists() else None for p in [MAN,LOCK]}
        if DEST.exists():DEST.rename(tmp/'old')
        try:
            new.rename(DEST);write(MAN,man);write(LOCK,lock)
        except BaseException:
            if DEST.exists():shutil.rmtree(DEST)
            if (tmp/'old').exists():(tmp/'old').rename(DEST)
            for p,b in backup.items():
                if b is None:p.unlink(missing_ok=True)
                else:p.write_bytes(b)
            raise
def main(cmd,*args):
    args=list(args)
    if cmd in ('new','test','fmt','repl','extras'):
        import runpy
        runpy.run_path(str(REG.parent/'tools'/'dev.py'))['main'](REG.parent/('nexa.exe' if os.name=='nt' else 'nexa'),cmd,args)
        return
    if cmd in ('--help','help'):print(HELP);return
    if cmd=='search':
        for n in sorted(p.name for p in REG.iterdir() if p.is_dir()):
            if not args or args[0] in n:print(n,max(candidates(n),key=ver))
        return
    auto=cmd in ('auto','indirect')
    if auto:
        mode,*names=args
        for n in names:
            if not candidates(valid(n)) and not MAN.exists():raise ValueError('パッケージが見つかりません '+n)
        if mode=='verify':require(LOCK.exists(),'--no-install: 未導入')
    if cmd=='verify':require(LOCK.exists(),'ロックがありません')
    STATE.mkdir(exist_ok=True)
    with (STATE/'manager.lock').open('a') as mutex:
        if os.name=="nt":
            mutex.seek(0)
            msvcrt.locking(mutex.fileno(),msvcrt.LK_LOCK,1)
        else:fcntl.flock(mutex,fcntl.LOCK_EX)
        man=read(MAN,{'name':ROOT.name,'version':'0.1.0','dependencies':{}})
        deps=man.setdefault('dependencies',{})
        lock=read(LOCK,{});old=lock.get('packages',{})
        frozen='--frozen' in args or (auto and mode in ('verify','frozen'))
        if '--frozen' in args:args.remove('--frozen')
        if cmd=='restore' and '--fetch' in args:
            require(LOCK.exists(),'nexa.lock が必要です')
            for n,row in old.items():
                source=row['source']
                if not isinstance(source,dict) or row['version'] in candidates(valid(n)):continue
                if 'path' in source:
                    path=(ROOT/source['path']).resolve()
                    require(path!=ROOT and path not in STATE.parents and STATE not in path.parents,'不正な参照')
                    require(digest(path)==row['sha256'],'保存時の内容と異なります '+n)
                    cache(path,'local')
                elif 'github' in source:
                    repo=source['github'];commit_id=source['commit']
                    require(re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+',repo) and re.fullmatch('[0-9a-f]{40}',commit_id),'Git 参照が不正です')
                    with tempfile.TemporaryDirectory(dir=STATE) as folder:
                        git=['git','-c','core.hooksPath=/dev/null','-C',folder]
                        for op in [['init','-q'],['fetch','--depth=1','https://github.com/'+repo,commit_id],['checkout','-q','--detach','FETCH_HEAD']]:
                            subprocess.run(git+op,check=True,timeout=90,env=dict(os.environ,GIT_TERMINAL_PROMPT='0'))
                        require(digest(Path(folder))==row['sha256'],'取得内容が一致しません')
                        cache(Path(folder),repo)
        if cmd=='init':
            require(not MAN.exists(),'nexa.json は既に存在します');write(MAN,man);return
        if cmd in ('list','tree'):
            def show(n,prefix,seen):
                row=old[valid(n)];print(prefix+n+'@'+row['version'])
                if cmd=='tree' and n not in seen:
                    for k in row['dependencies']:show(k,prefix+'  ',seen|{n})
            for n in sorted(deps if cmd=='tree' else old):show(n,'',set())
            return
        if cmd=='verify':
            require(LOCK.exists() and lock.get('dependencies')==deps,'ロックと宣言が一致しません')
            verify(old);print('OK');return
        updates=set()
        if auto:
            if cmd=='indirect':
                require(all(n in old for n in names),'未宣言の間接依存です')
            else:
                for n in names:deps.setdefault(n,'*')
            if all(n in old for n in names) and lock.get('dependencies')==deps and DEST.is_dir():
                verify(old);return
            require(mode!='verify','--no-install: 未導入またはロック不一致')
        elif cmd in ('install','add'):
            if args and args[0] in ('--path','--github'):
                require(len(args)>=2,'取得元を指定してください')
                require(not frozen,'--frozen では追加できません')
                if args[0]=='--path':
                    folder=(ROOT/args[1]).resolve()
                    require(folder!=ROOT and STATE not in folder.parents and folder not in STATE.parents,'外部パッケージのディレクトリを指定してください')
                    n,v=cache(folder,'local');src={'path':args[1]}
                else:
                    ref=args[3] if len(args)==4 and args[2]=='--ref' else ''
                    _,(n,v),commit_id=git_package(args[1],ref)
                    src={'github':args[1],'ref':ref,'commit':commit_id}
                man.setdefault('sources',{})[n]=src;deps[n]=v
            else:
                for arg in args:
                    n,sep,r=arg.partition('@');deps[valid(n)]=r if sep else '*'
        elif cmd=='remove':
            for n in args:
                require(n in deps,'直接依存ではありません '+n)
                del deps[n];man.get('sources',{}).pop(n,None)
        elif cmd=='update':
            updates=set(args or list(old))
            for n in updates:
                require(n in old,'未登録 '+n)
                src=man.get('sources',{}).get(n)
                if not src:continue
                if 'path' in src:k,v=cache((ROOT/src['path']).resolve(),'local')
                else:_,(k,v),src['commit']=git_package(src['github'],src['ref'])
                require(k==n,'パッケージ名の変更');deps[n]=v
        else:require(cmd=='restore','不明なコマンド')
        if frozen:require(LOCK.exists() and deps==lock.get('dependencies'),'--frozen: ロックが一致しません')
        chosen=solve(deps,old,updates,frozen)
        rows={}
        for n,v in chosen.items():
            path=candidates(n)[v];h=digest(path)
            if old.get(n,{}).get('version')==v:require(old[n]['sha256']==h,'ハッシュ不一致 '+n)
            rows[n]={'version':v,'sha256':h,'dependencies':meta(path).get('dependencies',{}),
                     'source':man.get('sources',{}).get(n,'bundled' if (REG/n).exists() else 'cached')}
        new={'format':1,'dependencies':deps,'packages':rows}
        if frozen:require(new==lock,'--frozen: ロックが一致しません')
        commit(man,new)
        if not auto:
            for n,v in sorted(chosen.items()):print(n+'@'+v)
if __name__=='__main__':
    try:main(*sys.argv[2:])
    except Exception as exc:print('NEXA:',exc,file=sys.stderr);sys.exit(1)
