const char embedded[]=R"NEXA(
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
)NEXA";
const char taskSource[]=R"TASKS(
#include <set>
#include <charconv>
#include <limits>
#include <cctype>
#include <algorithm>
#include <unistd.h>

// Property names are shared by the parser, class lowering and runtime.
inline const map<string,pair<int,int>>& properties(){
    static const map<string,pair<int,int>> arities={
        {"base64",{0,0}},{"bytes",{0,0}},{"duration",{0,0}},{"sort",{0,0}},{"unique",{0,0}},{"slice",{2,3}},{"hex",{0,1}},{"bin",{0,1}},{"oct",{0,1}},{"int",{0,1}},
        {"float",{0,0}},{"str",{0,0}},{"bool",{0,0}},{"type",{0,0}},
        {"len",{0,0}},{"length",{0,0}},{"empty",{0,0}},{"trim",{0,0}},
        {"upper",{0,0}},{"lower",{0,0}},{"split",{1,1}},{"join",{1,1}},
        {"replace",{2,2}},{"contains",{1,1}},{"startsWith",{1,1}},{"endsWith",{1,1}},
        {"abs",{0,0}},{"round",{0,1}},{"reverse",{0,0}},{"comma",{0,0}},{"floor",{0,0}},{"ceil",{0,0}},
        {"first",{0,0}},{"last",{0,0}},{"sum",{0,0}},{"keys",{0,0}},{"values",{0,0}},
        {"decode",{0,1}},{"encode",{0,1}},{"message",{0,0}}
    };
    return arities;
}
inline string nxType(const Value& v){
    static const char* names[]={"i64","f64","bool","string","array","dict","task","null","lambda","bytes","exception","generator","cell"};
    return names[v.data.index()];
}
inline string trimmed(const string& text){
    auto a=text.find_first_not_of(" \t\n\r\f\v");
    if(a==string::npos)return "";
    return text.substr(a,text.find_last_not_of(" \t\n\r\f\v")-a+1);
}
inline I integerText(string text,I base=0){
    if(base!=0&&(base<2||base>36))throw runtime_error("基数は2〜36です");
    text=trimmed(text);
    bool neg=text[0]=='-';
    size_t i=(neg||text[0]=='+')?1:0;
    if(i+1<text.size()&&text[i]=='0'){
        char c=tolower((unsigned char)text[i+1]);
        int prefix=c=='x'?16:c=='o'?8:c=='b'?2:0;
        if(prefix&&(!base||base==prefix)){base=prefix;i+=2;}
    }
    if(!base)base=10;
    string digits;
    for(;i<text.size();++i){
        if(text[i]=='_'){
            if(digits.empty()||i+1==text.size()||text[i+1]=='_')throw runtime_error("数字の区切り位置が不正です");
        }else digits+=text[i];
    }
    uint64_t mag=0;
    auto parsed=from_chars(digits.data(),digits.data()+digits.size(),mag,int(base));
    if(parsed.ec==errc::result_out_of_range||mag>uint64_t(INT64_MAX)+neg)
        throw runtime_error("整数が大きすぎます");
    if(parsed.ec!=errc()||parsed.ptr!=digits.data()+digits.size())
        throw runtime_error("整数に変換できません");
    if(neg&&mag==uint64_t(INT64_MAX)+1)return INT64_MIN;
    return neg?-I(mag):I(mag);
}
inline I checkedInteger(double v){
    if(!isfinite(v)||v < -0x1p63 ||v >= 0x1p63)throw runtime_error("整数の範囲外です");
    return I(v);
}
inline string radixText(I n,int base,I width,bool prefix=true,bool caps=false){
    if(width<0||width>1024)throw runtime_error("桁数は0〜1024です");
    uint64_t mag=n<0?uint64_t(0)-uint64_t(n):uint64_t(n);
    char buf[65];auto converted=to_chars(buf,buf+65,mag,base);
    string digits(buf,converted.ptr);
    if(caps)for(auto& c:digits)c=toupper((unsigned char)c);
    if(size_t(width)>digits.size())digits.insert(0,width-digits.size(),'0');
    string pre=prefix?(base==16?"0x":base==2?"0b":"0o"):"";
    return (n<0?"-":"")+pre+digits;
}
inline Value property(const Value &v,const string &key,const List &args,bool called,bool safe){
    if(v.is<Exc>()){
        if(key=="type")return v.as<Exc>().type;
        if(key=="message")return v.as<Exc>().message;
        if(key=="str")return v.show();
    }
    if(key=="decode"){
        if(v.is<Bytes>())return v.as<Bytes>().data;
        if(v.is<string>())return v;
        throw typeError("decodeはbytes専用です");
    }
    if(key=="encode"){
        if(v.is<string>())return Bytes{v.as<string>()};
        if(v.is<Bytes>())return v;
        throw typeError("encodeは文字列専用です");
    }
    if(v.is<Bytes>()&&key=="hex"){
        string out;char buf[4];
        for(unsigned char c:v.as<Bytes>().data){snprintf(buf,sizeof buf,"%02x",c);out+=buf;}
        return out;
    }
    if(v.is<Bytes>()&&key=="base64"){
        static const char chars[]="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
        unsigned x=0;int bits=0;string out;
        for(unsigned char c:v.as<Bytes>().data){
            x=(x<<8)|c;bits+=8;
            while(bits>=6){bits-=6;out+=chars[(x>>bits)&63];}
        }
        if(bits)out+=chars[(x<<(6-bits))&63];
        while(out.size()%4)out+='=';
        return out;
    }
    if(v.is<Bytes>()&&(key=="len"||key=="length"))return I(v.as<Bytes>().data.size());
    if(v.is<Bytes>()&&key=="empty")return v.as<Bytes>().data.empty();
    if(v.is<Bytes>()&&key=="type")return string("bytes");
    if(v.is<Bytes>()&&key=="str")return v.show();
    if(v.is<Bytes>()&&key=="reverse"){
        auto &d=v.as<Bytes>().data;return Bytes{string(d.rbegin(),d.rend())};
    }
    if(v.is<Bytes>()&&key=="slice"){
        auto &d=v.as<Bytes>().data;I length=I(d.size());
        I step=args.size()<3?1:args[2].as<I>();
        if(!step)throw NxError("ValueError","スライスの間隔は0にできません");
        auto bound=[&](int i,I fallback){
            if(args[i].nil())return fallback;
            I x=args[i].as<I>();if(x<0)x+=length;
            return step>0?clamp(x,I(0),length):clamp(x,I(-1),length-1);
        };
        I i=bound(0,step>0?0:length-1),stop=bound(1,step>0?length:-1);
        string out;
        for(;step>0?i<stop:i>stop;){
            out+=d[size_t(i)];
            if(step>length||step<-length)break;
            i+=step;
        }
        return Bytes{out};
    }
    if(v.is<Bytes>()&&key=="contains"){
        auto &d=v.as<Bytes>().data;
        if(args.at(0).is<Bytes>())return d.find(args.at(0).as<Bytes>().data)!=string::npos;
        if(args.at(0).is<I>())return d.find(char(args.at(0).as<I>()))!=string::npos;
        throw typeError("containsの引数が不正です");
    }
    if(!called&&v.is<Dict>()){
        const auto &dict=v.as<Dict>();auto it=dict.find(key);
        if(it!=dict.end())return it->second;
        if(key!="keys"&&key!="values"&&key!="len"&&key!="length"&&key!="empty"&&key!="type"&&key!="str"){
            if(safe)return nullptr;
            throw NxError("KeyError","キーがありません: "+key);
        }
    }
    if(key=="slice"){
        vector<size_t> offsets;bool array=v.is<List>();
        if(!array){
            auto& text=v.as<string>();
            for(size_t i=0;i<text.size();++i)if((text[i]&192)!=128)offsets.push_back(i);
            offsets.push_back(text.size());
        }
        I length=array?v.as<List>().size():offsets.size()-1;
        I step=args.size()<3?1:args[2].as<I>();
        if(!step)throw runtime_error("スライスの間隔は0にできません");
        auto bound=[&](int i,I fallback){
            if(args[i].nil())return fallback;
            I x=args[i].as<I>();if(x<0)x+=length;
            return step>0?clamp(x,I(0),length):clamp(x,I(-1),length-1);
        };
        I i=bound(0,step>0?0:length-1),stop=bound(1,step>0?length:-1);
        List result;string text;
        for(;step>0?i<stop:i>stop;){
            if(array)result.push_back(v.as<List>()[i]);
            else text.append(v.as<string>(),offsets[i],offsets[i+1]-offsets[i]);
            if(step>length||step< -length)break;
            i+=step;
        }
        if(array)return result;
        return text;
    }
    if(key=="base64"){
        static const char chars[]="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
        unsigned x=0;int bits=0;string out;
        for(unsigned char c:v.as<string>()){
            x=(x<<8)|c;bits+=8;
            while(bits>=6){bits-=6;out+=chars[(x>>bits)&63];}
        }
        if(bits)out+=chars[(x<<(6-bits))&63];
        while(out.size()%4)out+='=';
        return out;
    }
    if(key=="bytes"){
        double n=v.as<I>();int unit=0;const char* names[]={"B","KiB","MiB","GiB","TiB","PiB","EiB"};
        while(fabs(n)>=1024&&unit<6){n/=1024;unit++;}
        ostringstream out;out<<setprecision(5)<<n<<" "<<names[unit];return out.str();
    }
    if(key=="duration"){
        auto t=v.as<I>();if(t<0)throw runtime_error("負の時間です");
        ostringstream out;out<<setfill('0')<<setw(2)<<t/3600<<":"<<setw(2)<<t/60%60<<":"<<setw(2)<<t%60;
        return out.str();
    }
    if(key=="sort"||key=="unique"){
        List out;const auto &a=v.as<List>();if(a.empty())return v;
        if(key=="sort"){
            out=a;auto type=a.front().data.index();
            for(auto& item:a)if(item.data.index()!=type||type>3)throw runtime_error("同じ型の数値・文字列・真偽値が必要です");
            stable_sort(out.begin(),out.end(),[](const Value& x,const Value& y){
                if(x.is<I>())return x.as<I>()<y.as<I>();
                if(x.is<double>())return x.as<double>()<y.as<double>();
                if(x.is<bool>())return x.as<bool>()<y.as<bool>();
                return x.as<string>()<y.as<string>();
            });
        }else{
            set<variant<I,double,bool,string,monostate>> seen;
            for(auto& x:a){
                bool add;
                if(x.is<I>())add=seen.emplace(x.as<I>()).second;
                else if(x.is<double>())add=seen.emplace(x.as<double>()).second;
                else if(x.is<string>())add=seen.emplace(x.as<string>()).second;
                else if(x.is<bool>())add=seen.emplace(x.as<bool>()).second;
                else if(x.nil())add=seen.emplace(monostate{}).second;
                else throw runtime_error("unique は単純な値専用です");
                if(add)out.push_back(x);
            }
        }
        return out;
    }
    if(key=="type")return nxType(v);
    if(key=="str"){if(v.is<string>())return v;return v.show();}
    if(key=="bool"){
        if(v.is<string>()){
            auto s=trimmed(v.as<string>());
            if(s=="true"||s=="1")return true;
            if(s=="false"||s=="0")return false;
            throw runtime_error("bool に変換できません");
        }
        return v.truth();
    }
    if(key=="hex"||key=="oct"||key=="bin")
        return radixText(v.as<I>(),key=="hex"?16:key=="bin"?2:8,args.empty()?0:args[0].as<I>());
    if(key=="int"){
        if(v.is<string>()){
            if(!args.empty()&&args[0].as<I>()==0)throw runtime_error("基数は2〜36です");
            return integerText(v.as<string>(),args.empty()?0:args[0].as<I>());
        }
        if(!args.empty())throw runtime_error("基数を指定できるのは文字列だけです");
        if(v.is<I>())return v;
        if(v.is<bool>())return I(v.truth());
        return checkedInteger(v.as<double>());
    }
    if(key=="float"){
        if(v.is<I>())return double(v.as<I>());
        if(v.is<double>())return v;
        string s=trimmed(v.as<string>());size_t end=0;double d;
        try{d=stod(s,&end);}catch(const exception&){throw runtime_error("小数に変換できません");}
        if(end!=s.size()||!isfinite(d))throw runtime_error("小数に変換できません");
        return d;
    }
    if(key=="abs"){
        if(v.is<double>())return fabs(v.as<double>());
        auto x=v.as<I>();if(x==INT64_MIN)throw runtime_error("整数の範囲外です");
        return x<0?-x:x;
    }
    if(key=="comma"){
        string t=to_string(v.as<I>());int first=t[0]=='-';
        for(int i=int(t.size())-3;i>first;i-=3)t.insert(i,",");
        return t;
    }
    if(key=="reverse"){
        if(v.is<List>()){auto& a=v.as<List>();return List(a.rbegin(),a.rend());}
        auto& t=v.as<string>();string result;result.reserve(t.size());
        for(size_t j=t.size();j;){
            size_t i=j-1;while(i&&((unsigned char)t[i]&192)==128)--i;
            result.append(t,i,j-i);j=i;
        }
        return result;
    }
    if(key=="round"&&!args.empty()){
        I digits=args[0].as<I>();
        if(digits<0||digits>15)throw runtime_error("小数桁数は0〜15です");
        if(v.is<I>())return v;
        double scale=pow(10.,digits),x=v.as<double>();
        if(!isfinite(x*scale))return v;
        return round(x*scale)/scale;
    }
    if(key=="floor"||key=="round"||key=="ceil"){
        if(v.is<I>())return v;
        double x=v.as<double>();return checkedInteger(key=="round"?round(x):key=="ceil"?ceil(x):floor(x));
    }
    if(key=="len"||key=="length"||key=="empty"){
        I size=0;
        if(v.is<List>())size=v.as<List>().size();
        else if(v.is<Dict>())size=v.as<Dict>().size();
        else if(key=="length"){
            for(unsigned char c:v.as<string>())size+=(c&0xc0)!=0x80;
        }else size=v.as<string>().size();
        if(key=="empty")return size==0;
        return size;
    }
    if(key=="first"||key=="last"){
        auto &a=v.as<List>();if(a.empty())return nullptr;
        return key=="first"?a.front():a.back();
    }
    if(key=="keys"||key=="values"){
        List list;
        for(auto &[k,x]:v.as<Dict>())list.push_back(key=="keys"?Value(k):x);
        return list;
    }
    if(key=="sum"){
        Value total=I(0);
        for(auto &x:v.as<List>())total=binary(ADD,total,x);
        return total;
    }
    if(key=="join"){
        string out;bool first=true;auto &sep=args.at(0).as<string>();
        for(auto &x:v.as<List>()){if(!first)out+=sep;out+=x.show();first=false;}
        return out;
    }
    if(key=="contains"&&v.is<Dict>())return bool(v.as<Dict>().count(args.at(0).as<string>()));
    if(key=="contains"&&v.is<List>()){
        auto &needle=args.at(0);
        for(auto &x:v.as<List>()){
            if(x.data.index()!=needle.data.index()&&!(x.is<I>()&&needle.is<double>())&&!(x.is<double>()&&needle.is<I>()))continue;
            if(binary(EQ,x,needle).truth())return true;
        }
        return false;
    }
    const string& s=v.as<string>();
    if(key=="trim")return trimmed(s);
    if(key=="upper"||key=="lower"){
        string result=s;
        for(char &c:result)if((unsigned char)c<128)c=key=="upper"?toupper(c):tolower(c);
        return result;
    }
    const string& part=args.at(0).as<string>();
    if(key=="contains")return s.find(part)!=string::npos;
    if(key=="startsWith")return s.rfind(part,0)==0;
    if(key=="endsWith")return part.size()<=s.size()&&s.compare(s.size()-part.size(),part.size(),part)==0;
    if(part.empty())throw runtime_error("検索文字列は空にできません");
    size_t start=0;List list;string out;
    for(;;){
        size_t end=s.find(part,start);
        if(key=="split")list.emplace_back(s.substr(start,end-start));else out.append(s,start,end-start);
        if(end==string::npos)break;
        if(key=="replace")out+=args.at(1).as<string>();
        start=end+part.size();
    }
    if(key=="split")return list;
    return out;
}
// Interpret only a small, typed format language. Never treat user input as a C format string.
inline string formatValues(const List &args){
    const auto &fmt=args.at(0).as<string>();
    string out;size_t arg=1;
    for(size_t i=0;i<fmt.size();i++){
        if(fmt[i]!='%'){out+=fmt[i];continue;}
        ++i;if(fmt[i]=='%'){out+='%';continue;}
        bool zero=fmt[i]=='0';
        auto number=[&](){
            int n=0;
            while(i<fmt.size()&&isdigit((unsigned char)fmt[i])){
                n=n*10+fmt[i++]-'0';
                if(n>1024)throw runtime_error("書式の桁数が大きすぎます");
            }
            return n;
        };
        int width=number(),prec=6;
        if(fmt[i]=='.'){++i;prec=number();}
        if(i>=fmt.size()||arg>=args.size())throw runtime_error("書式と引数が一致しません");
        auto &val=args[arg++];string text;
        switch(fmt[i]){
            case 's':text=val.show();break;
            case 'd':text=to_string(val.as<I>());break;
            case 'x':case 'X':case 'b':case 'o':
                text=radixText(val.as<I>(),fmt[i]=='b'?2:fmt[i]=='o'?8:16,0,false,fmt[i]=='X');break;
            case 'f':{
                ostringstream ss;ss<<fixed<<setprecision(prec)<<(val.is<I>()?double(val.as<I>()):val.as<double>());
                text=ss.str();break;
            }
            default:throw runtime_error("未対応の書式です");
        }
        if(text.size()<size_t(width))text.insert(zero&&text[0]=='-'?1:0,width-text.size(),zero?'0':' ');
        out+=text;
    }
    if(arg!=args.size())throw runtime_error("書式と引数が一致しません");
    return out;
}
inline void outputLine(const string& mode,const List& args,int n){
    if(mode=="printf"){cout<<formatValues(args)<<flush;return;}
    if(mode=="write"){cout<<args.at(0).show()<<flush;return;}
    bool color=isatty(STDERR_FILENO)&&!getenv("NO_COLOR")&&mode!="debug";
    string tag=mode=="warn"?"WARN":mode=="error"?"ERROR":"DEBUG";
    string text="["+tag+" "+to_string(n)+"行目]";
    for(auto &x:args)text+=" "+(mode=="debug"?nxType(x)+"=":"")+x.show();
    if(color)text=(mode=="warn"?"\033[33m":"\033[31m")+text+"\033[0m";
    cerr<<text<<'\n';
}
#include <future>
#include <condition_variable>
#include <deque>
#include <thread>
#include <mutex>
#include <chrono>
#include <cstdlib>
#include <algorithm>
struct Task { shared_future<Value> result; };
inline thread_local int workerNumber=0;
struct TaskProgram {
    const vector<Ins>& ops;
    const vector<string>& pool;
    using Job=packaged_task<Value()>;
    mutex lock,output;
    condition_variable wake;
    deque<Job> queue;
    vector<thread> workers;
    bool closing=false;
    int limit;
    TaskProgram(const vector<Ins>& o,const vector<string>& p):ops(o),pool(p){
        limit=clamp(int(thread::hardware_concurrency()),2,4);
        if(auto e=getenv("NEXA_THREADS")){
            char *end=nullptr;long n=strtol(e,&end,10);
            if(*end||n<1||n>32)throw runtime_error("NEXA_THREADS は1〜32");
            limit=int(n);
        }
    }
    ~TaskProgram(){
        {lock_guard<mutex> g(lock);closing=true;}
        wake.notify_all();
        for(auto &w:workers)w.join();
    }
    void work(int id){
        workerNumber=id;
        for(;;){
            Job task;
            {
                unique_lock<mutex> g(lock);
                wake.wait(g,[this]{return closing||!queue.empty();});
                if(queue.empty())return;
                task=move(queue.front());queue.pop_front();
            }
            task();
        }
    }
    Value launch(size_t pc,List args,int level){
        if(level>64)throw runtime_error("非同期呼び出し上限");
        Job task([this,pc,level,args=move(args)]() mutable {
            return execute(pc,move(args),level);
        });
        Task result{task.get_future().share()};
        // Nested jobs run locally, so a single worker cannot starve its own child.
        if(workerNumber)task();
        else{
            unique_lock<mutex> g(lock);
            if(queue.size()>=1024)throw runtime_error("タスク待機上限");
            if(int(workers.size())<limit){
                int id=int(workers.size())+1;
                workers.emplace_back([this,id]{work(id);});
            }
            queue.push_back(move(task));g.unlock();wake.notify_one();
        }
        return result;
    }
    struct Handler {size_t target,calls,stack;};
    struct State {
        Runtime r;size_t pc=0;vector<size_t> ret;vector<Handler> handlers;
        int level=0;bool gen=false,done=false,started=false;List* session=nullptr;
    };
    void initCallback(State& st){
        int level=st.level;
        st.r.host.onCallback=[this,level](const Closure& fn,List cargs){
            List session;
            for(auto &[k,v]:fn.captured){
                if(int(session.size())<=k)session.resize(k+1);
                session[k]=v;
            }
            return execute(fn.entry,move(cargs),level+1,&session);
        };
    }
    Value makeGenerator(size_t entry,List args,const vector<pair<int,Value>>& captured,int level){
        auto st=make_shared<State>();
        st->pc=entry;st->level=level;st->gen=true;st->r.s=move(args);
        for(auto &[k,v]:captured)st->r.local(k)=v;
        initCallback(*st);
        Generator g;g.state=st;
        g.resume=[this,st](const Value& send)->Value{
            if(st->done)throw NxError("StopIteration","");
            if(st->started)st->r.s.push_back(send);
            st->started=true;
            auto [value,yielded]=runState(*st);
            if(yielded)return value;
            st->done=true;
            throw NxError("StopIteration",value.nil()?"":value.show());
        };
        return g;
    }
    Value execute(size_t pc=0,List args={},int level=0,List* session=nullptr){
        State st;st.pc=pc;st.level=level;st.session=session;
        st.r.s=move(args);if(session)st.r.locals=*session;
        initCallback(st);
        return runState(st).first;
    }
    pair<Value,bool> runState(State& st){
        Runtime& r=st.r;size_t& pc=st.pc;
        vector<size_t>& ret=st.ret;vector<Handler>& handlers=st.handlers;
        int level=st.level;List* session=st.session;
        for(;;){
            auto [op,a,n]=ops.at(pc++);r.line=n;
            try{
                if(r.s.size()>65536)throw runtime_error("スタック上限");
                switch(op){
                    case NIL:r.s.emplace_back(nullptr);break;
                    case DUP:r.s.push_back(r.s.back());break;
                    case NOTV:r.s.back()=!r.s.back().truth();break;
                    case TRUTH:r.s.back()=r.s.back().truth();break;
                    case OR_JUMP:case AND_JUMP:{
                        bool v=r.pop().truth();
                        if(v==(op==OR_JUMP)){r.s.emplace_back(v);pc=a;}
                        break;
                    }
                    case COALESCE:if(!r.s.back().nil())pc=a;else r.pop();break;
                    case SAFE_SKIP:if(r.s.back().nil())pc=a;break;
                    case SAFE_INDEX:{
                        auto key=r.pop(),obj=r.pop();
                        if(obj.nil()){r.s.emplace_back(nullptr);break;}
                        if(obj.is<List>()){
                            const auto &l=obj.as<List>();size_t idx=key.as<I>();
                            if(idx>=l.size())r.s.emplace_back(nullptr);else r.s.push_back(l[idx]);
                        }else{
                            const auto &d=obj.as<Dict>();auto it=d.find(key.as<string>());
                            if(it==d.end())r.s.emplace_back(nullptr);else r.s.push_back(it->second);
                        }
                        break;
                    }
                    case PUSH_ITEM:case POP_ITEM:{
                        auto &obj=r.local(a);
                        if(!obj.is<List>())throw runtime_error("配列が必要です");
                        auto &l=obj.edit<List>();
                        if(op==PUSH_ITEM){
                            if(l.size()>=16777216)throw runtime_error("配列サイズ上限");
                            if(l.empty()&&!l.capacity())l.reserve(4);
                            l.push_back(r.pop());r.s.emplace_back(I(l.size()));
                        }else if(l.empty())r.s.emplace_back(nullptr);
                        else{r.s.push_back(move(l.back()));l.pop_back();}
                        break;
                    }
                    case TO_ITER:{
                        auto &iter=r.s.back();
                        if(iter.is<Dict>()){
                            List keys;for(auto &[key,v]:iter.as<Dict>())keys.emplace_back(key);
                            iter=move(keys);
                        }else if(iter.is<Bytes>()||iter.is<string>()||iter.is<Generator>()){
                            // GEN_LIST相当へ変換（ジェネレータは有限分を実体化）
                            Value v=move(iter);
                            List out;
                            if(v.is<Bytes>()){
                                for(unsigned char c:v.as<Bytes>().data)out.emplace_back(I(c));
                            }else if(v.is<string>()){
                                auto &t=v.as<string>();
                                for(size_t i=0;i<t.size();){
                                    size_t j=i+1;while(j<t.size()&&(t[j]&192)==128)++j;
                                    out.emplace_back(t.substr(i,j-i));i=j;
                                }
                            }else{
                                for(;;){
                                    try{out.push_back(v.as<Generator>().resume(Value(nullptr)));}
                                    catch(const NxError& e){
                                        if(e.type=="StopIteration")break;
                                        throw;
                                    }
                                    if(out.size()>16777216)throw NxError("OverflowError","要素が多すぎます");
                                }
                            }
                            r.s.back()=move(out);
                        }else if(!iter.is<List>())throw typeError("配列または辞書が必要です");
                        break;
                    }
                    case CHANCE:{
                        auto v=r.pop();double p=v.is<I>()?double(v.as<I>()):v.as<double>();
                        if(!(p>=0&&p<=100))throw runtime_error("確率は0〜100%です");
                        bool hit=p==100;
                        if(p>0&&p<100){
                            static thread_local mt19937_64 gen{random_device{}()};
                            hit=uniform_real_distribution<double>(0,100)(gen)<p;
                        }
                        r.s.emplace_back(hit);break;
                    }
                    case IS_MATCH:{
                        auto y=r.pop(),x=r.pop();
                        bool numeric=(x.is<I>()||x.is<double>())&&(y.is<I>()||y.is<double>());
                        bool same=(x.nil()&&y.nil())||(x.is<string>()&&y.is<string>())||
                                  (x.is<bool>()&&y.is<bool>());
                        r.s.emplace_back((same||numeric)&&binary(EQ,x,y).truth());break;
                    }
                    case MAKE_FN:{
                        Closure fn{size_t(a>>18),int((a>>9)&511),{}};
                        for(int i=0;i<(a&511);++i){
                            auto v=r.pop();int slot=int(r.pop().as<I>());
                            fn.captured.emplace_back(slot,move(v));
                        }
                        r.s.emplace_back(move(fn));break;
                    }
                    case INVOKE:{
                        auto it=r.s.end()-a-1;Value callee=move(*it);r.s.erase(it);
                        if(callee.is<Dict>()&&callee.as<Dict>().count("__method__")){
                            List cargs(a);
                            while(a)cargs[--a]=r.pop();
                            if(callee.as<Dict>().count("__bound_args__")){
                                List bound=callee.as<Dict>().at("__bound_args__").as<List>();
                                bound.insert(bound.end(),cargs.begin(),cargs.end());
                                cargs=move(bound);
                            }
                            Value handle=callee.as<Dict>().at("__handle__");
                            r.s.push_back(r.hostOp(handle,"__method__",
                                List{handle,callee.as<Dict>().at("__method__"),Value(move(cargs))}));
                            break;
                        }
                        if(!callee.is<Closure>())throw typeError("呼び出せるラムダ式が必要です");
                        auto &fn=callee.as<Closure>();
                        int required=fn.arity-int(fn.defaults.size());
                        if(int(a)<required||int(a)>fn.arity)
                            throw typeError("ラムダの引数の数が違います");
                        for(size_t di=size_t(a)-required;di<fn.defaults.size();++di)
                            r.s.push_back(fn.defaults[di]);
                        if(fn.generator){
                            List gargs(fn.arity);
                            for(int gi=fn.arity-1;gi>=0;--gi)gargs[gi]=r.pop();
                            r.s.push_back(makeGenerator(fn.entry,move(gargs),fn.captured,level));
                            break;
                        }
                        r.enter(n);ret.push_back(pc);
                        for(auto &[k,v]:fn.captured)r.local(k)=v;
                        pc=fn.entry;break;
                    }
                    case END:if(session)*session=move(r.locals);return {I(0),false};
                    case YIELD:{
                        if(!st.gen)throw NxError("RuntimeError","yieldはジェネレータ関数内専用です");
                        return {r.pop(),true};
                    }
                    case JMP:pc=a;break;
                    case JZ:if(!r.pop().truth())pc=a;break;
                    case CALL:r.enter(n);ret.push_back(pc);pc=a;break;
                    case RET:
                        if(ret.empty())return {r.pop(),false};
                        while(!handlers.empty()&&handlers.back().calls==ret.size())handlers.pop_back();
                        r.leave();pc=ret.back();ret.pop_back();break;
                    case PROTECT:handlers.push_back({size_t(a),ret.size(),r.s.size()});break;
                    case UNPROTECT:handlers.pop_back();break;
                    case RAISE:{
                        auto v=r.pop();
                        if(v.is<Exc>())throw NxError(v.as<Exc>().type,v.as<Exc>().message);
                        if(v.is<string>())throw NxError("RuntimeError",v.as<string>());
                        throw NxError("RuntimeError",v.show());
                    }
                    case EXC_MATCH:{
                        auto &types=pool.at(size_t(a));
                        string cur=r.s.back().is<Exc>()?r.s.back().as<Exc>().type:"RuntimeError";
                        bool hit=false;size_t pos=0;
                        while(pos<=types.size()){
                            auto cut=types.find(',',pos);
                            string want=types.substr(pos,cut-pos);
                            static const map<string,vector<string>> parents={
                                {"ModuleNotFoundError",{"ImportError"}},
                                {"FileNotFoundError",{"OSError","IOError"}},
                                {"PermissionError",{"OSError","IOError"}},
                                {"IsADirectoryError",{"OSError","IOError"}},
                                {"NotADirectoryError",{"OSError","IOError"}},
                                {"TimeoutError",{"OSError","IOError"}},
                                {"ConnectionError",{"OSError","IOError"}},
                                {"IOError",{"OSError"}},{"OSError",{"IOError"}},
                                {"KeyError",{"LookupError"}},{"IndexError",{"LookupError"}},
                                {"ZeroDivisionError",{"ArithmeticError"}},
                                {"OverflowError",{"ArithmeticError"}},
                                {"UnicodeDecodeError",{"ValueError"}},
                                {"UnboundLocalError",{"NameError"}},
                                {"RecursionError",{"RuntimeError"}},
                            };
                            if(want=="Exception"||want==cur)hit=true;
                            else if(parents.count(cur))
                                for(auto& par:parents.at(cur))if(par==want)hit=true;
                            if(cut==string::npos)break;
                            pos=cut+1;
                        }
                        r.s.emplace_back(hit);break;
                    }
                    case EXC_STR:{
                        auto v=r.pop();
                        r.s.emplace_back(v.is<Exc>()?v.as<Exc>().message:v.show());
                        break;
                    }
                    case FN_DEFAULTS:{
                        auto &spec=pool.at(size_t(a));
                        vector<Value> defaults;size_t pos=0;
                        while(pos<spec.size()){
                            auto cut=spec.find('\x1f',pos);
                            string item=spec.substr(pos,cut-pos);
                            if(item=="n")defaults.emplace_back(nullptr);
                            else if(item=="t")defaults.emplace_back(true);
                            else if(item=="f")defaults.emplace_back(false);
                            else if(item.rfind("i:",0)==0)defaults.emplace_back(I(stoll(item.substr(2))));
                            else if(item.rfind("d:",0)==0)defaults.emplace_back(stod(item.substr(2)));
                            else if(item.rfind("s:",0)==0)defaults.emplace_back(item.substr(2));
                            if(cut==string::npos)break;
                            pos=cut+1;
                        }
                        r.s.back().edit<Closure>().defaults=move(defaults);
                        break;
                    }
                    case FN_GENERATOR:r.s.back().edit<Closure>().generator=true;break;
                    case FN_SELF:{
                        auto self=r.local(a);
                        auto &cl=r.local(a).edit<Closure>();
                        for(auto &[k,val]:cl.captured)if(k==int(a))val=self;
                        break;
                    }
                    case FN_SELF_FROM:{
                        // a = 元関数スロット | 装飾後スロット<<9
                        int orig=int(a&511),target=int(a>>9);
                        auto decorated=r.local(target);
                        if(r.local(orig).is<Closure>()){
                            auto &cl=r.local(orig).edit<Closure>();
                            for(auto &[k,val]:cl.captured)if(k==target)val=decorated;
                        }
                        break;
                    }
                    case GEN_CALL:{
                        size_t argc=size_t(a)&65535;
                        List gargs(argc);
                        while(argc)gargs[--argc]=r.pop();
                        r.s.push_back(makeGenerator(size_t(a)>>16,move(gargs),{},level));
                        break;
                    }
                    case GEN_NEXT:{
                        Value fallback;bool hasFallback=a>1;
                        if(hasFallback)fallback=r.pop();
                        auto v=r.pop();
                        if(!v.is<Generator>())throw typeError("nextにはジェネレータが必要です");
                        try{r.s.push_back(v.as<Generator>().resume(Value(nullptr)));}
                        catch(const NxError& e){
                            if(e.type=="StopIteration"&&hasFallback)r.s.push_back(fallback);
                            else throw;
                        }
                        break;
                    }
                    case GEN_LIST:{
                        auto v=r.pop();List out;
                        if(v.is<Generator>()){
                            for(;;){
                                try{out.push_back(v.as<Generator>().resume(Value(nullptr)));}
                                catch(const NxError& e){
                                    if(e.type=="StopIteration")break;
                                    throw;
                                }
                                if(out.size()>16777216)throw NxError("OverflowError","要素が多すぎます");
                            }
                        }else if(v.is<Bytes>()){
                            for(unsigned char c:v.as<Bytes>().data)out.emplace_back(I(c));
                        }else if(v.is<string>()){
                            auto &t=v.as<string>();
                            for(size_t i=0;i<t.size();){
                                size_t j=i+1;while(j<t.size()&&(t[j]&192)==128)++j;
                                out.emplace_back(t.substr(i,j-i));i=j;
                            }
                        }else if(v.is<Dict>()){
                            for(auto &[k,x]:v.as<Dict>())out.emplace_back(k);
                        }else if(v.is<List>())out=v.as<List>();
                        else throw typeError("listに変換できません");
                        r.s.emplace_back(move(out));break;
                    }
                    case WITH_CLOSE:{
                        auto obj=r.pop();
                        if(isHandle(obj)){
                            try{r.s.push_back(r.hostOp(obj,"__method__",
                                List{obj,Value(string("close")),Value(List{})}));}
                            catch(const exception&){
                                r.s.push_back(r.hostOp(obj,"__method__",
                                    List{obj,Value(string("dispose")),Value(List{})}));
                            }
                        }else if(obj.is<Dict>()&&(obj.as<Dict>().count("close")||obj.as<Dict>().count("dispose"))){
                            auto fn=obj.as<Dict>().at(obj.as<Dict>().count("close")?"close":"dispose");
                            if(fn.is<Closure>()){
                                auto &cl=fn.as<Closure>();
                                if(cl.arity==1)r.s.push_back(obj);
                                else if(cl.arity!=0)throw typeError("closeの引数が不正です");
                                r.enter(n);ret.push_back(pc);
                                for(auto &[k,val]:cl.captured)r.local(k)=val;
                                pc=cl.entry;
                            }else r.s.emplace_back(nullptr);
                        }else r.s.emplace_back(nullptr);
                        break;
                    }
                    case LAUNCH:{
                        size_t argc=a&65535;
                        List params(argc);
                        while(argc)params[--argc]=r.pop();
                        r.s.push_back(launch(size_t(a>>16),move(params),level+1));break;
                    }
                    case WAIT_ONE:{
                        auto v=r.pop();
                        if(!v.is<Task>())throw runtime_error("await にはタスクが必要です");
                        r.s.push_back(v.as<Task>().result.get());break;
                    }
                    case WAIT_ALL:{
                        auto group=r.pop();List values;
                        for(auto &v:group.as<List>())values.push_back(v.as<Task>().result.get());
                        r.s.emplace_back(move(values));break;
                    }
                    case DONE:{
                        auto v=r.pop();
                        r.s.emplace_back(v.as<Task>().result.wait_for(chrono::seconds(0))==future_status::ready);break;
                    }
                    case WORKER:r.s.emplace_back(I(workerNumber));break;
                    case TIME_NOW:{
                        r.s.emplace_back(I(chrono::duration_cast<chrono::seconds>(chrono::system_clock::now().time_since_epoch()).count()));break;
                    }
                    case RAND_INT:{
                        I hi=r.pop().as<I>(),lo=r.pop().as<I>();
                        if(lo>hi)throw runtime_error("乱数の下限が上限を超えています");
                        static thread_local mt19937_64 rng{random_device{}()};
                        r.s.emplace_back(uniform_int_distribution<I>(lo,hi)(rng));break;
                    }
                    case SLEEP_SEC:{
                        auto v=r.pop();double sec=v.is<I>()?double(v.as<I>()):v.as<double>();
                        if(!(sec>=0&&sec<=86400))throw runtime_error("待機時間が範囲外です");
                        this_thread::sleep_for(chrono::duration<double>(sec));r.s.emplace_back(true);break;
                    }
                    case PAUSE_MS:{
                        I ms=r.pop().as<I>();
                        if(ms<0||ms>86400000)throw runtime_error("待機時間が範囲外です");
                        this_thread::sleep_for(chrono::milliseconds(ms));r.s.emplace_back(true);break;
                    }
                    case PROP:case OUTPUT:{
                        size_t count=a&255;List values(count);
                        while(count)values[--count]=r.pop();
                        const auto &key=pool.at(size_t(a>>10));
                        if(op==OUTPUT){
                            lock_guard<mutex> g(output);outputLine(key,values,n);
                            r.s.emplace_back(true);
                        }else{
                            Value source=r.pop();
                            if(isHandle(source)&&key=="slice")
                                r.s.push_back(r.hostOp(source,"__slice__",
                                    List{source,values[0],values[1],values[2]}));
                            else if(isHandle(source)&&(key=="len"||key=="length"))
                                r.s.push_back(r.hostOp(source,"__len__",List{source}));
                            else if(isHandle(source)&&key!="type"&&key!="str"){
                                if(a&256)
                                    r.s.push_back(r.hostOp(source,"__method__",
                                        List{source,Value(key),Value(move(values))}));
                                else
                                    r.s.push_back(r.hostOp(source,"__attr__",
                                        List{source,Value(key)}));
                            }
                            else
                                r.s.push_back(property(source,key,values,a&256,a&512));
                        }
                        break;
                    }
                    case PRINT:{
                        auto v=r.pop();lock_guard<mutex> g(output);
                        if(v.is<string>())cout<<v.as<string>();else cout<<v.show();
                        if(pc<ops.size()&&ops[pc].op==TXT&&ops[pc].a==0){cout<<'\n';++pc;}
                        break;
                    }
                    case TXT:{
                        lock_guard<mutex> g(output);cout<<pool[a];
                        if(a&&pc<ops.size()&&ops[pc].op==TXT&&ops[pc].a==0){cout<<'\n';++pc;}
                        break;
                    }
                    case INPUT:if(workerNumber)throw runtime_error("input はメイン専用です");
                        [[fallthrough]];
                    default:r.step(op,a,n,pool);
                }
            }catch(const NxError &e){
                if(handlers.empty())throw NxError(e.type,to_string(n)+"行目: "+e.msg);
                auto h=handlers.back();handlers.pop_back();
                while(ret.size()>h.calls){r.leave();ret.pop_back();}
                r.s.resize(h.stack);r.s.emplace_back(Exc{e.type,e.msg});pc=h.target;
            }catch(const exception &e){
                if(handlers.empty())throw NxError("RuntimeError",to_string(n)+"行目: "+e.what());
                auto h=handlers.back();handlers.pop_back();
                while(ret.size()>h.calls){r.leave();ret.pop_back();}
                r.s.resize(h.stack);r.s.emplace_back(Exc{"RuntimeError",e.what()});pc=h.target;
            }
        }
    }
};
)TASKS";
