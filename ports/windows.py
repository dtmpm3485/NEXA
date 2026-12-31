"""Generate the Windows translation unit from the shared compiler and runtime."""
from pathlib import Path
import sys,subprocess as sp
base=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]).absolute();dest.mkdir(exist_ok=True)
def read(name):return (base/name).read_text()
def output(name,data):(dest/name).write_text(data)
def between(s,a,b,insert):
    i=s.index(a);return s[:i]+insert+s[s.index(b,i):]
for p in base.glob('*.hpp'):output(p.name,p.read_text())
r=read('runtime.hpp').replace('#pragma once','''#pragma once
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <filesystem>
#include <io.h>
#include <process.h>
#include <unistd.h>
#undef INPUT
#undef OUTPUT
#undef ERROR
#undef OPTIONAL
#undef DELETE
#undef TRUE
#undef FALSE
#define TRUE 1
#define FALSE 0''')
r=r.replace('#include <dlfcn.h>','').replace('dlclose(handle)','FreeLibrary((HMODULE)handle)').replace('dlopen(path.c_str(),RTLD_NOW|RTLD_LOCAL)','LoadLibraryW(filesystem::u8path(path).c_str())').replace('dlsym(lib.handle,name.c_str())','(void*)GetProcAddress((HMODULE)lib.handle,name.c_str())')
r=between(r,'#include <sys/socket.h>','    void pack(',read('ports/winhost.inc'))
r=between(r,'            auto k=writing?send','            if(k<=0)', '''            DWORD k=0;
            if(!(writing?WriteFile(input,p,DWORD(n),&k,nullptr):ReadFile(output,p,DWORD(n),&k,nullptr)))throw runtime_error("Python pipe closed");
''')
output('runtime.hpp',r)
def embed(name,key,body):return 'const char '+name+'[]=R"'+key+'('+body+')'+key+'";\n'
def trim(s):return s.split('\n',1)[1]
output('embedded.hpp',embed('embedded','NEXA',trim(r))+embed('taskSource','TASKS',trim(read('convenience.hpp'))+trim(read('tasks.hpp'))))
cli=read('cli.hpp').replace('"python3"','"python.exe"')
cli=between(cli,'    vector<char*> argv;','}\nfs::path rootFor','''    return executeWindows(cmd);
''')
cli=cli.replace('int manager(',r'''int executeWindows(const vector<string>& args){
    wstring cmd;
    for(auto& a:args){
        if(a.find('"')!=string::npos)throw runtime_error("invalid command argument");
        if(!cmd.empty())cmd+=L" ";
        cmd+=L"\""+fs::u8path(a).wstring()+L"\"";
    }
    PROCESS_INFORMATION process{};STARTUPINFOW si{};si.cb=sizeof(si);
    if(!CreateProcessW(nullptr,cmd.data(),nullptr,nullptr,FALSE,0,nullptr,nullptr,&si,&process))return 1;
    CloseHandle(process.hThread);WaitForSingleObject(process.hProcess,INFINITE);
    DWORD status=1;GetExitCodeProcess(process.hProcess,&status);CloseHandle(process.hProcess);return int(status);
}
int manager(''')
output('cli.hpp',cli)
s=read('nexa.cpp').replace('#include <sys/wait.h>','')
s=between(s,'    string tmp=(dir/', '    struct Cleanup', '''    if(out.extension()!=".exe")out+=".exe";
    string tmp=(dir/(".nexa-"+to_string(GetCurrentProcessId())+"-"+to_string(GetTickCount64()))).string();
    if(!fs::create_directory(tmp))throw runtime_error("temporary directory failed");
''').replace('bin=tmp+"/app"','bin=tmp+"/app.exe"')
s=between(s,'    auto pid=fork();','    fs::create_hard_link', '''    vector<string> command={dynamicMode?"g++.exe":"gcc.exe","-x",dynamicMode?"c++":"c",dynamicMode?"-std=c++17":"-std=c11",smallBuild?"-Os":"-O3",src,"-static","-o",bin};
    if(executeWindows(command))throw runtime_error("build failed: check MinGW-w64");
''')
s=between(s,'#ifdef __APPLE__\n        uint32_t size=0;','        if(argc==2&&string(argv[1])=="repl")','''        SetConsoleOutputCP(CP_UTF8);SetConsoleCP(CP_UTF8);
        vector<wchar_t> exe(32768);
        if(!GetModuleFileNameW(nullptr,exe.data(),DWORD(exe.size())))return 2;
        home=fs::path(exe.data()).parent_path();
''')
output('nexa.cpp',s)
import re
for f in [*dest.glob('*.hpp'),dest/'nexa.cpp']:
    f.write_text(re.sub(r'\b(BOOL|INPUT)\b',r'NX_\1',f.read_text()))
if len(sys.argv)>2:sp.run([sys.argv[2],'c++','-target','x86_64-windows-gnu','-std=c++17','-Os','-fno-rtti','-Wno-unqualified-std-cast-call','-s','nexa.cpp','-o','nexa.exe'],cwd=dest,check=True)
