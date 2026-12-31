#pragma once
// Class syntax lowers to typed constructor functions and dispatch functions.
// "$" is private to generated identifiers; it isn't a source identifier character.
void lowerClasses(){
    struct ClassInfo {
        vector<pair<string,string>> fields;
        map<pair<string,int>,string> methods;
    };
    map<string,ClassInfo> classes;
    vector<Token> expanded;
    size_t i=0;
    auto more=[&](){return i<tokens.size();};
    auto get=[&](){if(!more())fail("クラスの末尾が不正です");line=tokens[i].line;return tokens[i++].s;};
    auto accept=[&](string s){if(more()&&tokens[i].s==s){get();return true;}return false;};
    auto expect=[&](string s){if(!accept(s))fail("クラス内に "+s+" が必要です");};
    auto add=[&](string s){expanded.push_back({s,line});};
    auto put=[&](initializer_list<string> block){for(auto &s:block)add(s);};
    auto quote=[](string s){return "\""+s+"\"";};
    auto dispatch=[](string s,int count){return "method$"+s+"$"+to_string(count);};
    int nesting=0;
    while(more()){
        if(!accept("class")){
            auto s=get();nesting+=(s=="{")-(s=="}");add(s);continue;
        }
        if(nesting)fail("class はトップレベル専用です");
        string id=get();
        if(!identifier(id.substr(id.rfind('.')+1))||classes.count(id))fail("クラス名が不正または重複しています");
        ClassInfo info;
        if(accept(":")){
            string parent=get();
            if(!classes.count(parent))fail("先に親クラスを定義してください "+parent);
            info=classes.at(parent);
        }
        expect("{");
        set<pair<string,int>> own;
        while(!accept("}")){
            if(accept("let")){
                string key=get();
                if(!identifier(key)||any_of(info.fields.begin(),info.fields.end(),[&](auto &f){return f.first==key;}))
                    fail("フィールド名が不正または重複しています "+key);
                string type;
                if(accept(":")){
                    int d=0;
                    while(true){
                        string w=get();type+=w;
                        if(w=="[")++d;else if(w=="]")--d;
                        if(d==0&&more()&&(tokens[i].s=="let"||tokens[i].s=="fn"||tokens[i].s=="}"||tokens[i].s==";"||tokens[i].s=="@"))break;
                    }
                }
                info.fields.emplace_back(key,type);accept(";");continue;
            }
            vector<string> decs;
            while(accept("@")){
                decs.push_back("@");
                int d=0;
                while(more()){
                    if(d==0&&tokens[i].s=="fn")break;
                    if(d==0&&tokens[i].s=="@")break;
                    string w=get();decs.push_back(w);
                    if(w=="("||w=="[")++d;
                    else if(w==")"||w=="]")--d;
                }
            }
            expect("fn");string method=get();
            if(!identifier(method))fail("メソッド名が不正です");
            expect("(");expect("self");
            vector<string> params;
            int count=0;
            while(accept(",")){
                ++count;params.push_back(",");params.push_back(get());
                if(accept(":")){params.push_back(":");params.push_back(get());}
            }
            expect(")");
            if(!own.emplace(method,count).second)fail("メソッドの重複 "+method);
            string target=id+"$"+method+"$"+to_string(count);
            info.methods[{method,count}]=target;
            for(auto &s:decs)add(s);
            put({"fn",target,"(","self"});
            for(auto &s:params)add(s);
            add(")");
            if(accept("->"))put({"->",get()});
            expect("{");add("{");int depth=1;
            while(depth){auto s=get();depth+=(s=="{")-(s=="}");add(s);}
        }
        accept(";");
        put({"fn",id,"("});
        bool first=true;
        for(auto &[key,type]:info.fields){
            if(!first)add(",");
            first=false;add(key);
            if(!type.empty()){
                add(":");
                string cur;
                for(char c:type){
                    if(c=='['||c==']'||c=='|'||c==','){
                        if(!cur.empty()){add(cur);cur.clear();}
                        add(string(1,c));
                    }else cur+=c;
                }
                if(!cur.empty())add(cur);
            }
        }
        put({")","{","return","{",quote("$class"),":",quote(id)});
        for(auto &[key,type]:info.fields)put({",",quote(key),":",key});
        put({"}","}"});classes[id]=move(info);
    }
    map<pair<string,int>,vector<pair<string,string>>> table;
    for(auto &[id,c]:classes)for(auto &[sig,fn]:c.methods)table[sig].push_back({id,fn});
    for(auto &[sig,variants]:table){
        auto [method,count]=sig;
        auto args=[&](){for(int j=0;j<count;++j)put({",","arg$"+to_string(j)});};
        put({"fn",dispatch(method,count),"(","self"});args();put({")","{"});
        for(auto &[id,target]:variants){
            put({"if","self","[",quote("$class"),"]","==",quote(id),"{","return",target,"(","self"});
            args();put({")","}"});
        }
        put({"throw",quote("未定義のメソッド "+method),"}"});
    }
    tokens.clear();
    for(i=0;i<expanded.size();++i){
        if(i+3<expanded.size()&&identifier(expanded[i].s)&&expanded[i+1].s=="."&&expanded[i+3].s=="("&&
           expanded[i+2].s!="push"&&expanded[i+2].s!="pop"&&expanded[i+2].s!="map"&&
           expanded[i+2].s!="filter"&&expanded[i+2].s!="len"){
            auto receiver=expanded[i],method=expanded[i+2];
            int count=0,d=0;
            for(size_t j=i+4;j<expanded.size();++j){
                auto &s=expanded[j].s;
                if(!d&&s==")")break;
                if(!d&&(j==i+4||s==","))++count;
                d+=(s=="("||s=="["||s=="{")-(s==")"||s=="]"||s=="}");
            }
            if(properties().count(method.s)&&!table.count({method.s,count})){
                tokens.push_back(move(expanded[i]));continue;
            }
            tokens.push_back({dispatch(method.s,count),method.line});
            tokens.push_back({"(",method.line});tokens.push_back(receiver);
            if(count)tokens.push_back({",",method.line});
            i+=3;
        }else tokens.push_back(move(expanded[i]));
    }
}
