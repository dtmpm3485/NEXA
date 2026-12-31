#pragma once
#include <cmath>
#include <random>
#include <memory>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <variant>
#include <vector>
#include <mutex>
#include <functional>
using namespace std;
using I=int64_t;
enum Op {NUM,GET,SET,ADD,SUB,MUL,DIV,MOD,EQ,NE,LT,LE,GT,GE,JZ,JMP,CALL,RET,PRINT,TXT,END,
    STR,REAL,BOOL,LIST,DICT,INDEX,STORE,LENGTH,INPUT,READ,WRITE,CONVERT,DISCARD,CHECK,LOCAL_INDEX,FILL,FOREIGN,HOST,INFER_CHECK,FAST,LAUNCH,WAIT_ONE,WAIT_ALL,DONE,WORKER,PAUSE_MS,PROTECT,UNPROTECT,RAISE,
    NIL,NOTV,TRUTH,OR_JUMP,AND_JUMP,COALESCE,SAFE_INDEX,SAFE_SKIP,DUP,
    PUSH_ITEM,POP_ITEM,CHANCE,MAKE_FN,INVOKE,IS_MATCH,TO_ITER,PROP,OUTPUT,SLEEP_SEC,RAND_INT,TIME_NOW,
    BYTES_LIT,BYTES_CONV,MAKE_EXC,EXC_MATCH,EXC_STR,WITH_CLOSE,IS_CALLABLE,FN_DEFAULTS,FN_GENERATOR,
    YIELD,GEN_CALL,GEN_NEXT,GEN_LIST,FN_SELF,IS_INSTANCE,
    MAKE_CELL,CELL_GET,CELL_SET,GLOBAL_GET,GLOBAL_SET,CHECK_SPEC,FN_SELF_FROM};
struct Ins {Op op; I a; int n;};
struct Task;
struct Closure;
struct Value;
struct Bytes {string data;};
struct Exc {string type;string message;};
struct Generator {shared_ptr<void> state;function<Value(const Value&)> resume;bool done=false;};
struct Cell {shared_ptr<Value> v;};
struct NxError : runtime_error {
    string type;string msg;
    NxError(string t,string m):runtime_error(m.empty()?t:t+": "+m),type(t),msg(move(m)){}
};
inline NxError typeError(string msg){return NxError("TypeError",move(msg));}
using List=vector<Value>;
using Dict=map<string,Value>;
struct Value {
    template<class T> using Storage=conditional_t<is_arithmetic_v<T>,T,shared_ptr<T>>;
    variant<I,double,bool,Storage<string>,Storage<List>,Storage<Dict>,Storage<Task>,monostate,Storage<Closure>,Storage<Bytes>,Storage<Exc>,Storage<Generator>,Storage<Cell>> data;
    Value():data(I(0)){}
    Value(nullptr_t):data(monostate{}){}
    bool nil()const{return holds_alternative<monostate>(data);}
    template<class T> static Storage<T> store(T&& t){
        if constexpr(is_arithmetic_v<T>)return t;
        else return make_shared<T>(move(t));
    }
    template<class T> Value(T t):data(store(move(t))){}
    template<class T> bool is()const{return holds_alternative<Storage<T>>(data);}
    template<class T> const T& as()const {
        if(!is<T>())throw typeError("型が違います");
        if constexpr(is_arithmetic_v<T>)return get<T>(data);
        else return *get<Storage<T>>(data);
    }
    // Preserve independent assignment semantics, sharing untouched children.
    template<class T> T& edit(){
        auto &p=get<Storage<T>>(data);
        if(!p.unique())p=make_shared<T>(*p);
        return *p;
    }
    bool truth()const {
        if(is<Cell>())return as<Cell>().v->truth();
        if(nil())return false;
        if(is<bool>())return as<bool>();
        if(is<I>())return as<I>()!=0;
        if(is<double>())return as<double>()!=0;
        if(is<string>())return !as<string>().empty();
        if(is<Bytes>())return !as<Bytes>().data.empty();
        if(is<List>())return !as<List>().empty();
        if(is<Dict>())return !as<Dict>().empty();
        return true;
    }
    string show()const {
        if(is<Cell>())return as<Cell>().v->show();
        if(nil())return "null";
        if(is<Exc>()){auto &e=as<Exc>();return e.message.empty()?e.type:e.message;}
        if(is<Bytes>()){
            string out="b'";
            for(unsigned char c:as<Bytes>().data){
                if(c=='\\')out+="\\\\";
                else if(c=='\'')out+="\\'";
                else if(c=='\n')out+="\\n";
                else if(c=='\t')out+="\\t";
                else if(c=='\r')out+="\\r";
                else if(c>=32&&c<127)out+=char(c);
                else{char buf[8];snprintf(buf,sizeof buf,"\\x%02x",c);out+=buf;}
            }
            return out+"'";
        }
        if(is<Generator>())return "<generator>";
        if(is<Closure>())return "<lambda>";
        if(is<Task>())return "<task>";
        if(is<I>())return to_string(as<I>());
        if(is<bool>())return as<bool>()?"true":"false";
        if(is<string>())return as<string>();
        if(is<double>()){ostringstream s;s<<setprecision(15)<<as<double>();return s.str();}
        string out=is<List>()?"[":"{";
        auto add=[&](const string& item){if(out.size()>1)out+=", ";out+=item;};
        if(is<List>())for(auto &v:as<List>())add(v.show());
        else for(auto &[k,v]:as<Dict>())add(k+": "+v.show());
        return out+(is<List>()?"]":"}");
    }
};
struct Closure {size_t entry;int arity;vector<pair<int,Value>> captured;vector<Value> defaults;bool generator=false;};
inline Value binary(Op op,const Value &x,const Value &y){
    if((op==EQ||op==NE)&&(x.nil()||y.nil()))return I((x.nil()==y.nil())==(op==EQ));
    if(op==MUL&&x.is<string>()&&y.is<I>()){
        auto& src=x.as<string>();I n=y.as<I>();
        if(src.empty()||n<=0)return string();
        if(uint64_t(n)>268435456/src.size())throw runtime_error("文字列が長すぎます");
        string out;out.reserve(src.size()*n);while(n-->0)out+=src;return out;
    }
    if(x.is<string>()&&y.is<string>()){
        auto &a=x.as<string>(),&b=y.as<string>();
        if(op==ADD)return a+b;
        if(op==EQ)return I(a==b);
        if(op==NE)return I(a!=b);
    }
    if(x.is<Bytes>()||y.is<Bytes>()){
        if(op==EQ||op==NE){
            bool same=x.is<Bytes>()&&y.is<Bytes>()&&x.as<Bytes>().data==y.as<Bytes>().data;
            return I(same==(op==EQ));
        }
        if(x.is<Bytes>()&&y.is<Bytes>()){
            auto &a=x.as<Bytes>().data,&b=y.as<Bytes>().data;
            if(op==ADD)return Bytes{a+b};
            if(op==LT)return I(a<b);
            if(op==LE)return I(a<=b);
            if(op==GT)return I(a>b);
            if(op==GE)return I(a>=b);
        }
        if(op==MUL&&x.is<Bytes>()&&y.is<I>()){
            auto& src=x.as<Bytes>().data;I n=y.as<I>();
            if(src.empty()||n<=0)return Bytes{};
            if(uint64_t(n)>268435456/src.size())throw NxError("OverflowError","bytesが長すぎます");
            string out;out.reserve(src.size()*n);while(n-->0)out+=src;return Bytes{out};
        }
        if(op==MUL&&x.is<I>()&&y.is<Bytes>())return binary(op,y,x);
        throw typeError("bytesの演算が不正です");
    }
    if(x.is<bool>()&&y.is<bool>()&&(op==EQ||op==NE))
        return I((x.truth()==y.truth())==(op==EQ));
    if(x.is<I>()&&y.is<I>()){
        I a=x.as<I>(),b=y.as<I>();
        if((op==DIV||op==MOD)&&(!b||(a==INT64_MIN&&b==-1)))throw NxError("ZeroDivisionError","除算エラー");
        switch(op){
            case ADD:return I(uint64_t(a)+b);
            case SUB:return I(uint64_t(a)-b);
            case MUL:return I(uint64_t(a)*b);
            case DIV:return a/b;
            case MOD:return a%b;
            case EQ:return I(a==b);
            case NE:return I(a!=b);
            case LT:return I(a<b);
            case LE:return I(a<=b);
            case GT:return I(a>b);
            case GE:return I(a>=b);
            default:break;
        }
    }
    auto number=[](const Value& v){
        if(v.is<I>())return double(v.as<I>());
        if(v.is<double>())return v.as<double>();
        if(v.is<bool>())return v.truth()?1.0:0.0;
        throw typeError("数値が必要です");
    };
    double a=number(x),b=number(y);
    if((op==DIV||op==MOD)&&!b)throw NxError("ZeroDivisionError","除算エラー");
    switch(op){
        case ADD:return a+b;
        case SUB:return a-b;
        case MUL:return a*b;
        case DIV:return a/b;
        case MOD:return fmod(a,b);
        case EQ:return I(a==b);
        case NE:return I(a!=b);
        case LT:return I(a<b);
        case LE:return I(a<=b);
        case GT:return I(a>b);
        case GE:return I(a>=b);
        default:throw runtime_error("未対応の演算");
    }
}
#include <dlfcn.h>
// Only explicit paths and signatures. The caller must match the library ABI.
struct NativeModule {
    void *handle=nullptr;
    NativeModule()=default;
    NativeModule(const NativeModule&)=delete;
    ~NativeModule(){if(handle)dlclose(handle);}
};
struct Foreign {
    map<string,NativeModule> modules;
    map<I,void*> symbols;
    template<class T> static Value call(void *fn,int argc,vector<Value>& stack){
        T a[4]{};
        for(int i=argc-1;i>=0;--i){a[i]=stack.back().as<T>();stack.pop_back();}
        switch(argc){
            case 0:return reinterpret_cast<T(*)()>(fn)();
            case 1:return reinterpret_cast<T(*)(T)>(fn)(a[0]);
            case 2:return reinterpret_cast<T(*)(T,T)>(fn)(a[0],a[1]);
            case 3:return reinterpret_cast<T(*)(T,T,T)>(fn)(a[0],a[1],a[2]);
            case 4:return reinterpret_cast<T(*)(T,T,T,T)>(fn)(a[0],a[1],a[2],a[3]);
        }
        throw runtime_error("外部関数の引数上限");
    }
    void invoke(I id,const vector<string>& pool,vector<Value>& stack){
        auto &fn=symbols[id];
        if(!fn){
            auto &path=pool[id];auto &name=pool[id+1];
            auto &lib=modules[path];
            if(!lib.handle)lib.handle=dlopen(path.c_str(),RTLD_NOW|RTLD_LOCAL);
            if(!lib.handle)throw runtime_error("共有ライブラリを開けません "+path);
            fn=dlsym(lib.handle,name.c_str());
            if(!fn)throw runtime_error("外部シンボルがありません "+name);
        }
        int count=pool[id+2][0]-'0';
        auto result=pool[id+3]=="i64"?call<I>(fn,count,stack):call<double>(fn,count,stack);
        stack.push_back(move(result));
    }
};

#include <sys/socket.h>
#include <spawn.h>
#include <fcntl.h>
#ifdef __APPLE__
#include <crt_externs.h>
#endif
#include <sys/wait.h>
#include <unistd.h>
#include <cstring>
// A private, length-prefixed channel keeps user stdin/stdout independent.
struct Host {
    inline static int fd=-1;
    inline static pid_t child=-1;
    inline static map<I,Closure> callbacks;
    inline static I nextCallback=1;
    inline static thread_local function<Value(const Closure&,List)> onCallback;
    static recursive_mutex& channelLock(){static recursive_mutex m;return m;}
    ~Host(){} // Shared channel lives for the whole program.
    void start(const string& path){
        if(fd>=0)return;
        int p[2];
#ifdef __APPLE__
        if(socketpair(AF_UNIX,SOCK_STREAM,0,p))throw runtime_error("IPC 作成失敗");
        for(int f:p)fcntl(f,F_SETFD,FD_CLOEXEC);
        auto environ=*_NSGetEnviron();
#else
        if(socketpair(AF_UNIX,SOCK_STREAM|SOCK_CLOEXEC,0,p))throw runtime_error("IPC 作成失敗");
#endif
        int target=p[1]==3?4:3;
        string number=to_string(target);
        vector<string> cmd={"python3","-I",path,number};
        char* argv[]={cmd[0].data(),cmd[1].data(),cmd[2].data(),cmd[3].data(),nullptr};
#if defined(__ANDROID__) && __ANDROID_API__ < 28
        child=fork();
        int err=child<0;
        if(!child){
            if(dup2(p[1],target)<0)_exit(126);
            execvp(argv[0],argv);_exit(127);
        }
#else
        posix_spawn_file_actions_t actions;
        int err=posix_spawn_file_actions_init(&actions);
        if(!err){
            err=posix_spawn_file_actions_adddup2(&actions,p[1],target);
            if(!err)err=posix_spawnp(&child,argv[0],&actions,nullptr,argv,environ);
            posix_spawn_file_actions_destroy(&actions);
        }
#endif
        close(p[1]);
        if(err){close(p[0]);child=-1;throw runtime_error("Python 起動失敗");}
        fd=p[0];
    }
    void pack(string& out,const Value& v,int depth=0){
        if(depth>100||out.size()>33554432)throw runtime_error("送信上限");
        if(v.nil()){out+="n0:";return;}
        if(v.is<Closure>()){
            I id=nextCallback++;callbacks[id]=v.as<Closure>();
            out+="c"+to_string(id)+":";return;
        }
        if(v.is<List>()){
            auto &l=v.as<List>();out+="l"+to_string(l.size())+":";
            for(auto &x:l)pack(out,x,depth+1);
        }else if(v.is<Dict>()){
            auto &d=v.as<Dict>();out+="d"+to_string(d.size())+":";
            for(auto &[k,x]:d){pack(out,Value(k),depth+1);pack(out,x,depth+1);}
        }else if(v.is<Bytes>()){
            auto &s=v.as<Bytes>().data;out+="y"+to_string(s.size())+":"+s;
        }else if(v.is<string>()){
            auto &s=v.as<string>();out+="s"+to_string(s.size())+":"+s;
        }else if(v.is<double>()){
            ostringstream m;m<<setprecision(17)<<v.as<double>();out+="f"+m.str()+":";
        }else if(v.is<bool>())out+=v.truth()?"b1:":"b0:";
        else out+="i"+to_string(v.as<I>())+":";
    }
    static Value unpack(const string& b,size_t& pos,int depth=0){
        if(depth>100)throw runtime_error("受信深度上限");
        char tag=b.at(pos++);auto end=b.find(':',pos);
        if(end==string::npos)throw runtime_error("応答形式エラー");
        auto token=b.substr(pos,end-pos);pos=end+1;
        if(tag=='n')return nullptr;
        if(tag=='f')return stod(token);
        if(tag=='i')return I(stoll(token));
        if(tag=='b')return token=="1";
        size_t count=stoull(token);
        if(count>b.size()-pos)throw runtime_error("応答サイズエラー");
        if(tag=='s'||tag=='e'||tag=='y'){
            auto s=b.substr(pos,count);pos+=count;
            if(tag=='y')return Bytes{s};
            if(tag=='e'){
                auto cut=s.find('\x1f');
                if(cut!=string::npos)throw NxError(s.substr(0,cut),s.substr(cut+1));
                throw NxError("RuntimeError",s);
            }
            return s;
        }
        if(tag=='l'){List l;while(count--)l.push_back(unpack(b,pos,depth+1));return l;}
        if(tag=='d'){Dict d;while(count--){auto key=unpack(b,pos,depth+1);d.emplace(key.as<string>(),unpack(b,pos,depth+1));}return d;}
        throw runtime_error("応答型エラー");
    }
    void transfer(char *p,size_t n,bool writing){
        while(n){
            auto k=writing?send(fd,p,n,MSG_NOSIGNAL):recv(fd,p,n,0);
            if(k<0&&errno==EINTR)continue;
            if(k<=0)throw runtime_error("ライブラリ接続終了。Python 3 と tools の配置を確認してください");
            p+=k;n-=k;
        }
    }
    Value call(const string& path,const Value& name,const Value& args){
        lock_guard<recursive_mutex> guard(channelLock());
        start(path);string b;pack(b,name);pack(b,args);
        if(b.size()>33554432)throw runtime_error("送信上限");
        uint32_t n=b.size();
        transfer((char*)&n,4,true);transfer(b.data(),b.size(),true);
        for(;;){
            transfer((char*)&n,4,false);
            if(n>33554432)throw runtime_error("受信上限");
            b.resize(n);transfer(b.data(),n,false);
            if(b.empty()||b[0]!='C'){size_t pos=0;return unpack(b,pos);}
            size_t pos=1;
            I id=unpack(b,pos).as<I>();
            List cargs=unpack(b,pos).as<List>();
            string reply;
            try{
                if(!onCallback)throw runtime_error("コールバック未対応の実行経路です");
                reply="R";pack(reply,onCallback(callbacks.at(id),move(cargs)));
            }catch(const NxError& e){
                reply="E";pack(reply,Value(e.type+"\x1f"+string(e.what())));
            }catch(const exception& e){
                reply="E";pack(reply,Value(string("RuntimeError\x1f")+e.what()));
            }
            uint32_t m=reply.size();
            transfer((char*)&m,4,true);transfer(reply.data(),reply.size(),true);
        }
    }
};

// 型注釈スペック（int / list[int] / Optional[str] / int|None 等）の実行時検査
inline bool typeSpecMatch(const Value& v,const string& spec){
    string s;
    for(char c:spec)if(c!=' '&&c!='\t')s+=c;
    if(s.empty()||s=="any"||s=="auto")return true;
    if(v.is<Cell>())return typeSpecMatch(*v.as<Cell>().v,s);
    // A|B 形式
    int depth=0;
    for(size_t i=0;i<s.size();++i){
        if(s[i]=='[')++depth;
        else if(s[i]==']')--depth;
        else if(s[i]=='|'&&depth==0)
            return typeSpecMatch(v,s.substr(0,i))||typeSpecMatch(v,s.substr(i+1));
    }
    auto inner=[&](const string& name)->string{
        if(s.rfind(name+"[",0)==0&&s.back()==']')return s.substr(name.size()+1,s.size()-name.size()-2);
        return "";
    };
    if(auto t=inner("Optional");!t.empty())return v.nil()||typeSpecMatch(v,t);
    if(auto t=inner("list");!t.empty()||s.rfind("list[",0)==0){
        if(!v.is<List>())return false;
        for(auto& x:v.as<List>())if(!typeSpecMatch(x,t))return false;
        return true;
    }
    if(auto t=inner("array");!t.empty()||s.rfind("array[",0)==0){
        if(!v.is<List>())return false;
        for(auto& x:v.as<List>())if(!typeSpecMatch(x,t))return false;
        return true;
    }
    if(auto t=inner("dict");!t.empty()||s.rfind("dict[",0)==0){
        if(!v.is<Dict>())return false;
        // dict[str, int] の値側だけ検査
        auto cut=t.find(',');
        string vt=cut==string::npos?t:t.substr(cut+1);
        for(auto& [k,x]:v.as<Dict>())if(!typeSpecMatch(x,vt))return false;
        return true;
    }
    if(s=="int"||s=="i64")return v.is<I>();
    if(s=="float"||s=="f64")return v.is<double>()||v.is<I>();
    if(s=="str"||s=="string")return v.is<string>();
    if(s=="bool")return v.is<bool>();
    if(s=="bytes")return v.is<Bytes>();
    if(s=="list"||s=="array")return v.is<List>();
    if(s=="dict")return v.is<Dict>();
    if(s=="None"||s=="null")return v.nil();
    if(s=="lambda"||s=="callable")return v.is<Closure>()||(v.is<Dict>()&&v.as<Dict>().count("__method__"));
    return true; // 未知の型名は通す（クラス名等）
}
inline bool isHandle(const Value& v){
    return v.is<Dict>()&&v.as<Dict>().count("handle")&&v.as<Dict>().count("pkg");
}
struct Runtime {
    Runtime(){s.reserve(8);locals.reserve(8);}
    Host host;
    string hostPath;
    Value hostOp(const Value& handle,const string& fn,List args){
        auto &pkg=handle.as<Dict>().at("pkg").as<string>();
        return host.call(hostPath,Value(pkg+"."+fn),Value(move(args)));
    }
    Foreign foreign;
    vector<Value> s,locals;
    vector<size_t> frames{0};
    int line=1;
    Value& local(size_t k){
        auto i=frames.back()+k;
        if(i>=locals.size())locals.resize(i+1);
        return locals[i];
    }
    Value pop(){auto v=move(s.back());s.pop_back();return v;}
    void enter(int n){
        line=n;
        if(frames.size()>1024)throw runtime_error("呼び出し上限");
        frames.push_back(locals.size());
    }
    void leave(){locals.resize(frames.back());frames.pop_back();}
    void step(Op op,I a,int n,const vector<string>& pool){
        line=n;
        if(s.size()>=65536)throw runtime_error("スタック上限");
        switch(op){
            case HOST:{auto args=pop(),name=pop();hostPath=pool[a];s.push_back(host.call(pool[a],name,args));break;}
            case FOREIGN:foreign.invoke(a,pool,s);break;
            case NUM:s.emplace_back(a);break;
            case GET:s.push_back(local(a));break;
            case SET:local(a)=pop();break;
            case INFER_CHECK:if(s.back().data.index()!=local(a).data.index())throw runtime_error("推論した型と違います");break;
            case CHECK:if(s.back().data.index()!=size_t(a))throw NxError("TypeError","型が違います");break;
            case CHECK_SPEC:{
                if(!typeSpecMatch(s.back(),pool[a]))
                    throw NxError("TypeError","型が違います（注釈 "+pool[a]+"）");
                break;
            }
            case MAKE_CELL:{auto v=pop();s.emplace_back(Cell{make_shared<Value>(move(v))});break;}
            case CELL_GET:{
                auto& obj=local(a);
                if(obj.is<Cell>())s.push_back(*obj.as<Cell>().v);
                else s.push_back(obj);
                break;
            }
            case CELL_SET:{
                auto v=pop();auto& obj=local(a);
                if(obj.is<Cell>())*obj.as<Cell>().v=move(v);
                else obj=Cell{make_shared<Value>(move(v))};
                break;
            }
            case GLOBAL_GET:case GLOBAL_SET:{
                static map<string,Value> globals;
                static mutex globalsLock;
                lock_guard<mutex> g(globalsLock);
                if(op==GLOBAL_GET){
                    auto it=globals.find(pool[a]);
                    if(it==globals.end())throw NxError("NameError","未定義のグローバル変数 "+pool[a]);
                    s.push_back(it->second);
                }else globals[pool[a]]=pop();
                break;
            }
            case STR:s.emplace_back(pool[a]);break;
            case BOOL:s.emplace_back(bool(a));break;
            case REAL:s.emplace_back(stod(pool[a]));break;
            case PRINT:{auto v=pop();if(v.is<string>())cout<<v.as<string>();else cout<<v.show();break;}
            case TXT:cout<<pool[a];break;
            case DISCARD:pop();break;
            case CONVERT:if(!s.back().is<string>())s.emplace_back(pop().show());break;
            case FILL:{
                auto initial=pop();I count=pop().as<I>();
                if(count<0||count>16777216)throw runtime_error("配列サイズが範囲外です");
                s.emplace_back(List(size_t(count),initial));break;
            }
            case LIST:{
                List values(a);
                while(a)values[--a]=pop();
                s.emplace_back(move(values));break;
            }
            case DICT:{
                Dict d;
                while(a--){auto v=pop();auto k=pop();d.emplace(k.as<string>(),move(v));}
                s.emplace_back(move(d));break;
            }
            case LOCAL_INDEX:case INDEX:{
                auto key=pop();Value tmp;
                if(op==INDEX)tmp=pop();
                const Value& obj=op==INDEX?tmp:local(a);
                if(isHandle(obj)){
                    if(key.is<string>()&&!obj.as<Dict>().count(key.as<string>()))
                        s.push_back(hostOp(obj,"__attr__",List{obj,key}));
                    else if(key.is<string>())
                        s.push_back(obj.as<Dict>().at(key.as<string>()));
                    else
                        s.push_back(hostOp(obj,"__index__",List{obj,key}));
                }else if(obj.is<Bytes>()){
                    auto &v=obj.as<Bytes>().data;I i=key.as<I>();
                    if(i<0)i+=I(v.size());
                    if(i<0||size_t(i)>=v.size())throw NxError("IndexError","bytesの範囲外");
                    s.emplace_back(I((unsigned char)v[size_t(i)]));
                }else if(obj.is<string>()){
                    auto &v=obj.as<string>();I i=key.as<I>();
                    // 文字列添字はUTF-8文字単位ではなくバイト単位の1文字を返す
                    size_t pos=0;vector<size_t> offs;
                    for(size_t j=0;j<v.size();++j)if((v[j]&192)!=128)offs.push_back(j);
                    if(i<0)i+=I(offs.size());
                    if(i<0||size_t(i)>=offs.size())throw NxError("IndexError","文字列の範囲外");
                    pos=offs[size_t(i)];
                    size_t end=size_t(i)+1<offs.size()?offs[size_t(i)+1]:v.size();
                    s.emplace_back(v.substr(pos,end-pos));
                }else if(obj.is<List>()){
                    auto &v=obj.as<List>();I i=key.as<I>();
                    if(i<0)i+=I(v.size());
                    if(i<0||size_t(i)>=v.size())throw NxError("IndexError","配列の範囲外");
                    s.push_back(v[size_t(i)]);
                }else{
                    auto &d=obj.as<Dict>();auto &k=key.as<string>();
                    auto it=d.find(k);if(it==d.end())throw NxError("KeyError","キーがありません: "+k);
                    s.push_back(it->second);
                }
                break;
            }
            case STORE:{
                auto value=pop(),key=pop();auto &obj=local(a);
                if(isHandle(obj)){
                    hostOp(obj,"__setindex__",List{obj,key,value});
                    s.push_back(value);
                }else if(obj.is<Bytes>()){
                    throw typeError("bytesは変更できません");
                }else if(obj.is<List>()){
                    auto &v=obj.edit<List>();I i=key.as<I>();
                    if(i<0)i+=I(v.size());
                    if(i<0||size_t(i)>=v.size())throw NxError("IndexError","配列の範囲外");
                    v[size_t(i)]=move(value);
                }else{
                    if(!obj.is<Dict>())throw typeError("辞書が必要です");
                    obj.edit<Dict>()[key.as<string>()]=move(value);
                }
                break;
            }
            case LENGTH:{
                auto v=pop();
                if(isHandle(v))s.push_back(hostOp(v,"__len__",List{v}));
                else if(v.is<Bytes>())s.emplace_back(I(v.as<Bytes>().data.size()));
                else s.emplace_back(I(v.is<List>()?v.as<List>().size():v.is<Dict>()?v.as<Dict>().size():v.as<string>().size()));
                break;
            }
            case INPUT:{string t;getline(cin,t);s.emplace_back(move(t));break;}
            case READ:{
                ifstream f(pop().as<string>(),ios::binary);
                if(!f)throw runtime_error("読み込み失敗");
                s.emplace_back(string(istreambuf_iterator<char>(f),{}));break;
            }
            case WRITE:{
                auto val=pop(),path=pop();auto &t=val.as<string>();
                ofstream f(path.as<string>(),ios::binary);f<<t;f.close();
                if(!f)throw runtime_error("書き込み失敗");
                s.emplace_back(true);break;
            }
            case BYTES_LIT:s.emplace_back(Bytes{pool[a]});break;
            case BYTES_CONV:{
                List args(a);while(a)args[--a]=pop();
                if(args.empty()){s.emplace_back(Bytes{});break;}
                if(args.size()>1&&args[1].is<string>()&&
                   args[1].as<string>()!="utf-8"&&args[1].as<string>()!="utf8")
                    throw NxError("LookupError","未対応のエンコーディングです");
                auto &v=args[0];
                if(v.is<Bytes>())s.push_back(v);
                else if(v.is<string>())s.emplace_back(Bytes{v.as<string>()});
                else if(v.is<I>()){
                    if(v.as<I>()<0||v.as<I>()>268435456)throw NxError("ValueError","bytesの長さが範囲外です");
                    s.emplace_back(Bytes{string(size_t(v.as<I>()),'\0')});
                }else if(v.is<List>()){
                    string out;
                    for(auto &x:v.as<List>()){
                        I n=x.as<I>();
                        if(n<0||n>255)throw NxError("ValueError","bytesの要素は0〜255です");
                        out+=char(n);
                    }
                    s.emplace_back(Bytes{out});
                }else throw typeError("bytesに変換できません");
                break;
            }
            case MAKE_EXC:{
                auto msg=(a&1)?pop().show():string();
                s.emplace_back(Exc{pool[size_t(a>>1)],msg});
                break;
            }
            case IS_INSTANCE:{
                auto want=pop().as<string>();auto v=pop();
                string got=v.is<Exc>()?v.as<Exc>().type:
                    v.is<Bytes>()?"bytes":v.is<string>()?"string":v.is<I>()?"i64":
                    v.is<double>()?"f64":v.is<bool>()?"bool":v.is<List>()?"array":
                    v.is<Dict>()?"dict":v.nil()?"null":v.is<Closure>()?"lambda":
                    v.is<Generator>()?"generator":"task";
                bool hit=want==got||want=="Exception"&&v.is<Exc>()||
                    (want=="int"&&v.is<I>())||(want=="float"&&v.is<double>())||
                    (want=="str"&&v.is<string>())||(want=="list"&&v.is<List>())||
                    (want=="dict"&&v.is<Dict>())||(want=="bool"&&v.is<bool>())||
                    ((want=="OSError"&&got=="IOError")||(want=="IOError"&&got=="OSError"));
                s.emplace_back(hit);break;
            }
            case IS_CALLABLE:{
                auto v=pop();
                s.emplace_back(v.is<Closure>()||(v.is<Dict>()&&v.as<Dict>().count("__method__")));
                break;
            }
            default:{
                auto b=pop();auto &x=s.back();
                if(isHandle(x)||isHandle(b)){
                    static const map<Op,string> names={{ADD,"+"},{SUB,"-"},{MUL,"*"},{DIV,"/"},
                        {MOD,"%"},{EQ,"=="},{NE,"!="},{LT,"<"},{LE,"<="},{GT,">"},{GE,">="}};
                    const Value& handle=isHandle(x)?x:b;
                    x=hostOp(handle,"__binary__",List{x,Value(names.at(op)),b});
                }
                else if(op==ADD&&x.is<string>()&&b.is<string>())x.edit<string>()+=b.as<string>();
                else x=binary(op,x,b);
            }
        }
    }
};
