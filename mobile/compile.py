"""Generate a single-file WebAssembly build of the NEXA interpreter with Emscripten."""
from pathlib import Path
import subprocess as sp, tempfile, os,sys
base=Path(__file__).resolve().parent.parent
def read(name):return (base/name).read_text()
def swap(s,start,end,value):return s[:s.index(start)]+value+s[s.index(end,s.index(start)):]
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp)
    for p in base.glob('*.hpp'):
        if p.name not in ('embedded.hpp','runtime.hpp','tasks.hpp'):(folder/p.name).write_text(p.read_text())
    r=swap(read('runtime.hpp'),'#include <dlfcn.h>','struct Runtime {','struct Task {};\n')
    r=r.replace('    Host host;','').replace('    Foreign foreign;','')
    r=swap(r,'            case HOST:', '            case NUM:', '            case HOST:case FOREIGN:throw runtime_error("外部関数はPC版で実行してください");\n')
    (folder/'runtime.hpp').write_text(r)
    t=swap(read('tasks.hpp'),'#include <future>','    struct Handler','''#include <chrono>
#include <thread>
constexpr int workerNumber=0;
struct TaskProgram {
    const vector<Ins>& ops;
    const vector<string>& pool;
    TaskProgram(const vector<Ins>& c,const vector<string>& s):ops(c),pool(s){}
''')
    t=swap(t,'                    case LAUNCH:', '                    case WORKER:', '''                    case LAUNCH:case WAIT_ONE:case WAIT_ALL:case DONE:
                        throw runtime_error("ブラウザ版は非同期タスクに未対応です");
''').replace('lock_guard<mutex> g(output);','')
    t=swap(t,'                    case SLEEP_SEC:', '                    case PROP:', '''                    case SLEEP_SEC:case PAUSE_MS:{
                        auto val=r.pop();double ms=(val.is<I>()?double(val.as<I>()):val.as<double>())*(op==PAUSE_MS?1:1000);
                        if(!(ms>=0&&ms<10000))throw runtime_error("待機時間は10秒未満にしてください");
                        emscripten_sleep(int(ms));
                        r.s.emplace_back(true);break;
                    }
''')
    (folder/'tasks.hpp').write_text(t)
    s=read('nexa.cpp').replace('#include "embedded.hpp"','').replace('#include "modules.hpp"','namespace fs=filesystem;fs::path home;')
    s='#include <emscripten.h>\n'+s
    a=s.index('void generate(ostream')
    s=s[:a]+s[s.index('#if defined(__GNUC__)',a):]
    s=s[:s.index('void generateDynamic(')]+'''int main(int argc,char** argv){
    if(argc<3)return 1;
    istringstream stream(argv[2]);
    auto old=cin.rdbuf(stream.rdbuf());
    try{
        lex(argv[1]);tokens.pop_back();
        for(auto& t:tokens)if(t.s=="import"||t.s=="extern"||t.s=="__host")
            fail("ブラウザ版で外部ライブラリは使えません",t.line);
        if(any_of(tokens.begin(),tokens.end(),[](auto &t){return t.s=="class";}))lowerClasses();
        tokens.push_back({"",line});parse();
        vector<Token>().swap(tokens);
        TaskProgram(code,strings).execute();
        cout.flush();cin.rdbuf(old);return 0;
    }catch(const exception &e){cin.rdbuf(old);cerr<<e.what()<<"\\n";return 1;}
}
'''
    (folder/'engine.cpp').write_text(s)
    sp.run([os.getenv('EMXX','em++'),'engine.cpp','-std=c++17','-Oz','-fexceptions','-fno-rtti','-Wno-unqualified-std-cast-call','-sSINGLE_FILE=1','-sMODULARIZE=1','-sEXPORT_NAME=NexaEngine','-sENVIRONMENT=worker','-sALLOW_MEMORY_GROWTH=1','-sMAXIMUM_MEMORY=67108864','-sSTACK_SIZE=2097152','-sMIN_SAFARI_VERSION=130000','-sEXIT_RUNTIME=1','-sASYNCIFY=1','-sASYNCIFY_STACK_SIZE=131072','-o',str(base/'mobile/engine.js')],cwd=folder,check=True)
