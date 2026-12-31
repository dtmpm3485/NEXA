#pragma once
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
    Value execute(size_t pc=0,List args={},int level=0,List* session=nullptr){
        
        Runtime r;r.s=move(args);if(session)r.locals=*session;
        r.host.onCallback=[this,level](const Closure& fn,List cargs){
            List session;
            for(auto &[k,v]:fn.captured){
                if(int(session.size())<=k)session.resize(k+1);
                session[k]=v;
            }
            return execute(fn.entry,move(cargs),level+1,&session);
        };
        vector<size_t> ret;
        vector<Handler> handlers;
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
                        }else if(!iter.is<List>())throw runtime_error("配列または辞書が必要です");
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
                            Value handle=callee.as<Dict>().at("__handle__");
                            r.s.push_back(r.hostOp(handle,"__method__",
                                List{handle,callee.as<Dict>().at("__method__"),Value(move(cargs))}));
                            break;
                        }
                        if(!callee.is<Closure>())throw runtime_error("呼び出せるラムダ式が必要です");
                        auto &fn=callee.as<Closure>();
                        if(fn.arity!=a)throw runtime_error("ラムダの引数の数が違います");
                        r.enter(n);ret.push_back(pc);
                        for(auto &[k,v]:fn.captured)r.local(k)=v;
                        pc=fn.entry;break;
                    }
                    case END:if(session)*session=move(r.locals);return I(0);
                    case JMP:pc=a;break;
                    case JZ:if(!r.pop().truth())pc=a;break;
                    case CALL:r.enter(n);ret.push_back(pc);pc=a;break;
                    case RET:
                        if(ret.empty())return r.pop();
                        while(!handlers.empty()&&handlers.back().calls==ret.size())handlers.pop_back();
                        r.leave();pc=ret.back();ret.pop_back();break;
                    case PROTECT:handlers.push_back({size_t(a),ret.size(),r.s.size()});break;
                    case UNPROTECT:handlers.pop_back();break;
                    case RAISE:throw runtime_error(r.pop().show());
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
            }catch(const exception &e){
                if(handlers.empty())throw runtime_error(to_string(n)+"行目: "+e.what());
                auto h=handlers.back();handlers.pop_back();
                while(ret.size()>h.calls){r.leave();ret.pop_back();}
                r.s.resize(h.stack);r.s.emplace_back(string(e.what()));pc=h.target;
            }
        }
    }
};
