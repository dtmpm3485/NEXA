#pragma once
map<int,string> annotations;
set<int> constants;
string returnSpec;
int protectedDepth=0;
set<string> globalNames,nonlocalNames,decoratedNames;
vector<set<string>> fnGlobals,fnNonlocals;
vector<map<string,int>> fnNonlocalBind;
vector<string> typeErrors;
struct Cleanup{int kind;size_t finStart,finEnd;vector<int> withItems;};
vector<Cleanup> cleanups;
vector<int> fnCleanupBase;
vector<bool*> genFlags;      // 現在の関数がyieldを含むか
vector<int> excSlots;        // except節の例外スロット（bare raise用）
const set<string>& excTypes(){
    static const set<string> types={"Exception","RuntimeError","ValueError","TypeError",
        "KeyError","IndexError","ZeroDivisionError","NameError","AttributeError",
        "IOError","OSError","FileNotFoundError","ImportError","NotImplementedError",
        "AssertionError","StopIteration","OverflowError","ArithmeticError","LookupError",
        "PermissionError","TimeoutError","ConnectionError","UnicodeDecodeError",
        "RecursionError","MemoryError","UnboundLocalError","IsADirectoryError",
        "NotADirectoryError","SystemExit","KeyboardInterrupt"};
    return types;
}
string decodeEscapes(const string& body){
    string out;
    for(size_t i=0;i<body.size();++i){
        if(body[i]!='\\'){out+=body[i];continue;}
        char c=body[++i];
        if(c=='n')out+='\n';
        else if(c=='t')out+='\t';
        else if(c=='r')out+='\r';
        else if(c=='0')out+='\0';
        else if(c=='x'){out+=char(stoi(body.substr(i+1,2),nullptr,16));i+=2;}
        else out+=c;
    }
    return out;
}
struct Loop {
    int guards;
    vector<int> exits,continues;
    int cleanupDepth=0;
};
vector<Loop> loops;
string typeSpec(){
    string type=take();
    if(!identifier(type))fail("型名が必要です");
    if(eat("[")){
        string inner=typeSpec();
        while(eat(","))inner+=","+typeSpec();
        need("]");
        type+="["+inner+"]";
    }
    while(eat("|"))type+="|"+typeSpec();
    return type;
}
int typeId(){
    static map<string,int> kinds={{"i64",0},{"int",0},{"f64",1},{"float",1},{"bool",2},{"string",3},{"str",3},{"array",4},{"list",4},{"dict",5},{"bytes",9}};
    string type=typeSpec();
    return kinds.count(type)?kinds[type]:-1;
}
// リテラルの型名（静的検査用）。リテラルでなければ空
string literalKindAt(size_t at){
    if(at>=tokens.size())return "";
    string w=tokens[at].s;
    if(w=="-"&&at+1<tokens.size()&&isdigit((unsigned char)tokens[at+1].s[0]))
        return tokens[at+1].s.find('.')!=string::npos?"float":"int";
    if(isdigit((unsigned char)w[0]))return w.find('.')!=string::npos?"float":"int";
    if(w.size()>=2&&w[0]=='b'&&(w[1]=='"'||w[1]=='\''))return "bytes";
    if(!w.empty()&&w[0]=='"')return "str";
    if(w=="true"||w=="false")return "bool";
    if(w=="null")return "None";
    if(w=="[")return "list";
    if(w=="{")return "dict";
    return "";
}
bool specAcceptsLiteral(const string& spec,const string& kind){
    if(spec.empty()||kind.empty()||spec=="any"||spec=="auto")return true;
    int depth=0;
    for(size_t i=0;i<spec.size();++i){
        if(spec[i]=='[')++depth;
        else if(spec[i]==']')--depth;
        else if(spec[i]=='|'&&depth==0)
            return specAcceptsLiteral(spec.substr(0,i),kind)||specAcceptsLiteral(spec.substr(i+1),kind);
    }
    if(spec.rfind("Optional[",0)==0&&spec.back()==']')
        return kind=="None"||specAcceptsLiteral(spec.substr(9,spec.size()-10),kind);
    if(spec.rfind("list[",0)==0||spec.rfind("array[",0)==0)return kind=="list";
    if(spec.rfind("dict[",0)==0)return kind=="dict";
    static map<string,string> norm={{"i64","int"},{"f64","float"},{"string","str"},{"array","list"},{"null","None"}};
    string want=norm.count(spec)?norm[spec]:spec;
    if(want=="float"&&kind=="int")return true;
    return want==kind;
}
void staticTypeCheck(const string& spec,size_t at,const string& what){
    string kind=literalKindAt(at);
    if(!kind.empty()&&!specAcceptsLiteral(spec,kind))
        typeErrors.push_back(to_string(tokens[at].line)+"行目: 型注釈 "+spec+" に "+kind+" リテラルは代入できません（"+what+"）");
}
const string& ahead(size_t offset=1){return tokens[min(posi+offset,tokens.size()-1)].s;}
int findLocal(const string& id){
    for(auto it=scopes.rbegin();it!=scopes.rend();++it)if(it->count(id))return it->at(id);
    return -1;
}
void writable(int k){if(constants.count(k))fail("const は変更できません");}
bool isGlobalVar(const string& id){
    if(inFn)return !fnGlobals.empty()&&fnGlobals.back().count(id);
    return globalNames.count(id)>0;
}
bool isNonlocalVar(const string& id){
    return inFn&&!fnNonlocalBind.empty()&&fnNonlocalBind.back().count(id);
}
bool isCellVar(const string& id){return nonlocalNames.count(id)>0;}
void emitVarGet(const string& id,int k){
    if(isGlobalVar(id))emit(GLOBAL_GET,literal(id));
    else if(isNonlocalVar(id))emit(CELL_GET,fnNonlocalBind.back()[id]);
    else if(isCellVar(id)&&k>=0)emit(CELL_GET,k);
    else emit(GET,k);
}
void emitVarSet(const string& id,int k){
    if(isGlobalVar(id))emit(GLOBAL_SET,literal(id));
    else if(isNonlocalVar(id))emit(CELL_SET,fnNonlocalBind.back()[id]);
    else if(isCellVar(id)&&k>=0)emit(CELL_SET,k);
    else emit(SET,k);
}
void expr(int minPrec=1,bool allowIf=true);
void statement();
void matchBody(bool result);
void block(){
    Guard guard;need("{");scopes.emplace_back();
    while(!eat("}"))statement();
    scopes.pop_back();
}
map<string,pair<int,Op>> ops={
    {"??",{1,COALESCE}},{"||",{2,OR_JUMP}},{"&&",{3,AND_JUMP}},
    {"==",{4,EQ}},{"!=",{4,NE}},{"<",{5,LT}},{"<=",{5,LE}},{">",{5,GT}},{">=",{5,GE}},
    {"+",{6,ADD}},{"-",{6,SUB}},{"*",{7,MUL}},{"/",{7,DIV}},{"%",{7,MOD}}
};
void checkSlot(int k){if(annotations.count(k)){if(annotations[k]=="auto")emit(INFER_CHECK,k);else if(!annotations[k].empty())emit(CHECK_SPEC,literal(annotations[k]));}}
int arguments(){
    int count=0;
    if(!eat(")")){
        do{expr();++count;}while(eat(",")&&peek()!=")");
        need(")");
    }
    return count;
}
bool startsLambda(){
    if(identifier(peek())&&ahead()=="=>")return true;
    if(peek()!="(")return false;
    size_t i=1;
    while(identifier(ahead(i))){
        ++i;if(ahead(i)==":")i+=2;
        if(ahead(i)!=",")break;
        ++i;
    }
    return ahead(i)==")"&&ahead(i+1)=="=>";
}
struct ParamInfo{string key;string annotation;string fallback;};
string constDefault(){
    bool minus=eat("-");
    string val=take();
    if(minus&&!isdigit((unsigned char)val[0]))fail("既定値は定数を指定してください");
    if(!isdigit((unsigned char)val[0])&&val[0]!='"'&&val!="true"&&val!="false"&&val!="null")
        fail("既定値は定数を指定してください");
    if(val[0]=='"')return "s:"+decodeEscapes(val.substr(1,val.size()-2));
    if(val=="null")return "n";
    if(val=="true")return "t";
    if(val=="false")return "f";
    if(val.find('.')!=string::npos)return string("d:")+(minus?"-":"")+val;
    return string("i:")+(minus?"-":"")+val;
}
// Keep lexical slot indices inside the closure. Capture only referenced outer values.
// style: 0 = 既存ラムダ (x => ...), 1 = lambda x: ..., 2 = def（本体はブロック）
void lambdaExpr(int style=0){
    int skip=emit(JMP),entry=code.size(),base=slots,oldDepth=protectedDepth;
    string oldReturn=returnSpec;
    bool saved=inFn;bool isGen=false;
    auto previousLoops=move(loops);loops.clear();protectedDepth=0;
    auto previousCleanups=move(cleanups);cleanups.clear();
    fnGlobals.emplace_back();fnNonlocals.emplace_back();fnNonlocalBind.emplace_back();
    fnCleanupBase.push_back(0);
    auto oldTypes=annotations;auto oldConstants=constants;
    inFn=true;returnSpec="";scopes.emplace_back();
    vector<ParamInfo> params;
    auto oneParam=[&](){
        ParamInfo info;info.key=name();
        if(style!=1&&eat(":"))info.annotation=typeSpec();
        if(eat("="))info.fallback=constDefault();
        params.push_back(info);
    };
    if(style==1){
        if(peek()!=":"){do{oneParam();}while(eat(","));}
        need(":");
    }else if(eat("(")){
        if(!eat(")")){
            do{oneParam();}while(eat(","));
            need(")");
        }
        if(style==0)need("=>");
    }else{
        oneParam();
        if(style==0)need("=>");
    }
    for(auto& info:params){
        declare(info.key);
        if(!info.annotation.empty())annotations[slots-1]=info.annotation;
    }
    int arity=slots-base;
    for(int k=slots-1;k>=base;--k){checkSlot(k);emit(SET,k);}
    for(auto& info:params)if(nonlocalNames.count(info.key)){
        int k=lookup(info.key);emit(GET,k);emit(MAKE_CELL);emit(SET,k);
    }
    if(style==2&&eat("->"))returnSpec=typeSpec();
    genFlags.push_back(&isGen);
    if(style==2){block();emit(NIL);}
    else if(peek()=="{"){block();emit(NIL);}else expr();
    genFlags.pop_back();
    emit(RET);patch(skip);
    set<int> captured;
    for(int i=entry;i<int(code.size());++i){
        auto [op,a,n]=code[i];
        if(a<base&&(op==GET||op==SET||op==LOCAL_INDEX||op==STORE||op==PUSH_ITEM||op==POP_ITEM||op==CELL_GET||op==CELL_SET))captured.insert(int(a));
    }
    for(int k:captured){emit(NUM,k);emit(GET,k);}
    emit(MAKE_FN,(I(entry)<<18)|(I(arity)<<9)|I(captured.size()));
    string spec;
    for(auto& info:params)if(!info.fallback.empty()){
        if(!spec.empty())spec+='\x1f';
        spec+=info.fallback;
    }
    if(!spec.empty())emit(FN_DEFAULTS,literal(spec));
    if(isGen)emit(FN_GENERATOR);
    scopes.pop_back();slots=base;annotations=move(oldTypes);constants=move(oldConstants);
    loops=move(previousLoops);inFn=saved;returnSpec=oldReturn;protectedDepth=oldDepth;
    cleanups=move(previousCleanups);
    fnGlobals.pop_back();fnNonlocals.pop_back();fnNonlocalBind.pop_back();fnCleanupBase.pop_back();
}
void textExpr(string s){
    bool first=true;string buf;
    auto join=[&](){if(!first)emit(ADD);first=false;};
    auto flush=[&](){if(!buf.empty()){emit(STR,literal(buf));join();buf.clear();}};
    for(size_t i=1;i+1<s.size();++i){
        if(s[i]=='\\'){
            char c=s[++i];
            if(c=='x'){buf+=char(stoi(s.substr(i+1,2),nullptr,16));i+=2;}
            else buf+=c=='n'?'\n':c=='t'?'\t':c=='r'?'\r':c=='0'?'\0':c;
        }
        else if((s[i]=='{'||s[i]=='}')&&s[i+1]==s[i])buf+=s[i++];
        else if(s[i]=='{'){
            auto j=s.find('}',i+1);if(j==string::npos)fail("補間の } がありません");
            flush();auto body=s.substr(i+1,j-i-1);
            auto previous=move(tokens);size_t oldPos=posi;int oldLine=line;
            tokens.clear();posi=0;lex(body);expr();
            if(!peek().empty())fail("文字列内の式が不正です");
            tokens=move(previous);posi=oldPos;line=oldLine;
            emit(CONVERT);join();i=j;
        }else buf+=s[i];
    }
    flush();if(first)emit(STR,literal(""));
}
void increment(int k,int delta=1){
    emit(GET,k);emit(NUM,1);emit(delta==1?ADD:SUB);emit(SET,k);
}
// map/filter run the lambda through the same call frames as normal calls.
void transformList(bool filter){
    int source=allocSlot(),fn=allocSlot(),out=allocSlot(),i=allocSlot();
    emit(SET,source);expr();need(")");emit(SET,fn);
    emit(LIST,0);emit(SET,out);emit(NUM,0);emit(SET,i);
    int start=code.size();emit(GET,i);emit(GET,source);emit(LENGTH);emit(LT);int stop=emit(JZ);
    emit(GET,fn);emit(GET,i);emit(LOCAL_INDEX,source);emit(INVOKE,1);
    int next=-1;
    if(filter){next=emit(JZ);emit(GET,i);emit(LOCAL_INDEX,source);}
    emit(PUSH_ITEM,out);emit(DISCARD);
    if(filter)patch(next);
    increment(i);emit(JMP,start);patch(stop);emit(GET,out);
}
#include "modern.hpp"
// デコレータ: @expr を評価して保持し、関数へ逆順に適用する。
// 戻り値が呼び出し可能でなければ元の関数を保持する（登録系デコレータ用）。
void emitFuncClosure(const string& id){
    if(!funcs.count(id))fail("未定義の関数 "+id);
    auto &f=funcs[id];
    emit(MAKE_FN,(I(f.addr)<<18)|(I(f.argc)<<9));
    if(signatures.count(id)){
        string spec;
        for(auto& param:signatures[id])if(!param.fallback.empty()){
            string v=param.fallback;
            string item;
            if(v[0]=='"')item="s:"+decodeEscapes(v.substr(1,v.size()-2));
            else if(v=="null")item="n";
            else if(v=="true")item="t";
            else if(v=="false")item="f";
            else if(v.find('.')!=string::npos)item="d:"+v;
            else item="i:"+v;
            if(!spec.empty())spec+='\x1f';
            spec+=item;
        }
        if(!spec.empty())emit(FN_DEFAULTS,literal(spec));
    }
    if(f.generator)emit(FN_GENERATOR);
}
vector<int> parseDecorators(){
    vector<int> decs;
    while(eat("@")){
        if(identifier(peek())&&(ahead()=="@"||ahead()=="fn")&&findLocal(peek())<0){
            emitFuncClosure(take());
        }else expr();
        int slot=allocSlot();emit(SET,slot);decs.push_back(slot);
    }
    return decs;
}
void applyDecorators(const vector<int>& decs,int target){
    for(int i=int(decs.size())-1;i>=0;--i){
        emit(GET,decs[i]);emit(GET,target);emit(INVOKE,1);
        int tmp=allocSlot();emit(SET,tmp);
        emit(GET,tmp);emit(IS_CALLABLE);int skip=emit(JZ);
        emit(GET,tmp);emit(SET,target);patch(skip);
    }
}
void expr(int minPrec,bool allowIf){

    Guard guard;
    if(minPrec==1&&allowIf){
        size_t mid=delimiter(posi,"if");
        if(mid!=string::npos&&mid>posi&&delimiter(mid+1,"else")!=string::npos){
            size_t yes=posi;posi=mid+1;expr(1,false);need("else");emit(TRUTH);
            size_t no=posi;int skip=emit(JZ);posi=yes;expr(1,false);
            if(posi!=mid)fail("条件式が不正です");
            int finish=emit(JMP);patch(skip);posi=no;expr();patch(finish);return;
        }
    }
    if(eat("lambda"))lambdaExpr(1);
    else if(eat("yield")){
        if(genFlags.empty())fail("yieldは関数内専用です");
        *genFlags.back()=true;
        if(peek()=="}"||peek()==";"||peek()==")"||peek()=="]"||peek()==","||peek().empty())
            emit(NIL);
        else expr(1,false);
        emit(YIELD);
    }
    else if(startsLambda())lambdaExpr();
    else if(eat("match"))matchBody(true);
    else if(eat("await")){expr(8);emit(WAIT_ONE);}
    else if(eat("!")){expr(8);emit(NOTV);}
    else if(eat("(")){expr();need(")");}
    else if(eat("-")){emit(NUM,0);expr(8);emit(SUB);}
    else if(eat("true"))emit(BOOL,1);
    else if(eat("false"))emit(BOOL,0);
    else if(eat("null"))emit(NIL);
    else if(peek().size()>2&&peek()[0]=='b'&&(peek()[1]=='"'||peek()[1]=='\'')){
        auto t=take();
        emit(BYTES_LIT,literal(decodeEscapes(t.substr(2,t.size()-3))));
    }
    else if(peek()[0]=='"')textExpr(take());
    else if(peek()=="["||peek()=="{"){
        bool dict=take()=="{";string close=dict?"}":"]";int count=0;
        auto sep=dict?string::npos:delimiter(posi,"for");
        if(sep!=string::npos)comprehension(sep);
        else {
        if(!eat(close)){
            do{
                if(dict&&identifier(peek())&&ahead()==":")emit(STR,literal(take()));
                else expr();
                if(dict){need(":");expr();}
                ++count;
            }while(eat(",")&&peek()!=close);
            need(close);
        }
        emit(dict?DICT:LIST,count);}
    }else if(isdigit((unsigned char)peek()[0])){
        auto s=take();
        if(s.find('.')!=string::npos){
            s.erase(remove(s.begin(),s.end(),'_'),s.end());emit(REAL,literal(s));
        }else{
            try{emit(NUM,integerText(s));}
            catch(const exception &e){fail(e.what());}
        }
    }else{
        string id=name();int n=line;int k=findLocal(id);
        bool plainLocal=k>=0&&!isGlobalVar(id)&&!isNonlocalVar(id)&&!isCellVar(id);
        if(plainLocal&&peek()=="."&&(ahead()=="push"||ahead()=="pop")&&ahead(2)=="("){
            writable(k);need(".");bool push=take()=="push";need("(");
            if(push)expr();
            need(")");emit(push?PUSH_ITEM:POP_ITEM,k);
        }else if(k>=0||isGlobalVar(id)||isNonlocalVar(id)||decoratedNames.count(id)){
            if(k<0&&decoratedNames.count(id)&&!isGlobalVar(id))emit(GLOBAL_GET,literal(id));
            else
            if(plainLocal&&peek()=="["&&delimiter(posi+1,":")==string::npos){take();expr();need("]");emit(LOCAL_INDEX,k,n);}
            else emitVarGet(id,k);
        }else if(eat("(")){
            if((id=="bytes"||id=="list"||id=="next"||id=="type"||id=="isinstance")&&
               !funcs.count(id)){
                int count=arguments();
                if(id=="bytes"){
                    if(count>2)fail("bytesの引数が多すぎます",n);
                    emit(BYTES_CONV,count,n);
                }else if(id=="list"){
                    if(count!=1)fail("listの引数は1個です",n);
                    emit(GEN_LIST,0,n);
                }else if(id=="next"){
                    if(count<1||count>2)fail("nextの引数は1〜2個です",n);
                    emit(GEN_NEXT,count,n);
                }else if(id=="type"){
                    if(count!=1)fail("typeの引数は1個です",n);
                    emit(PROP,(I(literal("type"))<<10)|256,n);
                }else{
                    if(count!=2)fail("isinstanceの引数は2個です",n);
                    emit(IS_INSTANCE,0,n);
                }
            }else if(excTypes().count(id)&&!funcs.count(id)){
                int count=arguments();
                if(count>1)fail("例外の引数は0〜1個です",n);
                emit(MAKE_EXC,(I(literal(id))<<1)|count,n);
            }else{
            if(signatures.count(id)){
                // リテラル引数と注釈の静的照合
                vector<size_t> segStarts;int depth=0;
                if(peek()!=")")segStarts.push_back(posi);
                for(size_t at=posi;at<tokens.size();++at){
                    auto &w=tokens[at].s;
                    if(w=="("||w=="["||w=="{")++depth;
                    else if(w==")"||w=="]"||w=="}"){if(depth==0)break;--depth;}
                    else if(depth==0&&w==",")segStarts.push_back(at+1);
                }
                for(size_t si=0;si<segStarts.size();++si){
                    size_t at=segStarts[si];int paramIndex=int(si);
                    if(identifier(tokens[at].s)&&at+1<tokens.size()&&tokens[at+1].s=="="){
                        paramIndex=-1;
                        for(size_t pi=0;pi<signatures[id].size();++pi)
                            if(signatures[id][pi].key==tokens[at].s)paramIndex=int(pi);
                        at+=2;
                    }
                    if(paramIndex>=0&&paramIndex<int(signatures[id].size())&&
                       !signatures[id][paramIndex].type.empty())
                        staticTypeCheck(signatures[id][paramIndex].type,at,id+" の引数");
                }
            }
            int count=callArgs(id);
            if(id=="input"&&count==1){emit(PRINT);emit(INPUT);}
            else if((id=="write"&&count==1)||id=="debug"||id=="warn"||id=="error"||id=="printf"){
                if(count>255||(!count&&id=="printf"))fail("出力の引数の数が違います",n);
                emit(OUTPUT,(I(literal(id))<<10)|count,n);
            }else if(id=="hex"||id=="bin"||id=="oct"||id=="int"||id=="float"||id=="bool"){
                if(count<1||count>1+properties().at(id).second)fail("変換の引数の数が違います",n);
                emit(PROP,(I(literal(id))<<10)|256|(count-1),n);
            }
            else if(builtin.count(id)){
                auto [op,arity]=builtin[id];if(count!=arity)fail("引数の数が違います "+id,n);
                emit(op,op==HOST?literal((home/"tools/worker.py").string()):0,n);
            }else fixes.push_back({emit(CALL,0,n),id,count});
            }
        }else missing(id,n);
    }
    while(true){
        if(eat("(")){int count=arguments();emit(INVOKE,count);continue;}
        bool safe=peek()=="?."||peek()=="?[";
        if(!safe&&peek()!="["&&peek()!=".")break;
        string op=take();int skip=safe?emit(SAFE_SKIP):-1;
        if(op=="["||op=="?["||(safe&&eat("[")))indexExpr(safe);
        else{
            string key=take();if(!identifier(key))fail("フィールド名が必要です");
            if((key=="map"||key=="filter")&&eat("("))transformList(key=="filter");
            else if(properties().count(key)){
                int n=line;bool called=eat("(");int count=called?arguments():0;
                auto [lo,hi]=properties().at(key);
                if(called&&(count<lo||count>hi))fail("引数の数が違います "+key,n);
                if(!called&&lo>0){emit(STR,literal(key));emit(safe?SAFE_INDEX:INDEX);}
                else emit(PROP,(I(literal(key))<<10)|(called?256:0)|(safe?512:0)|count,n);
            }
            else{emit(STR,literal(key));emit(safe?SAFE_INDEX:INDEX);}
        }
        if(safe)patch(skip);
    }
    while(ops.count(peek())){
        auto [prec,op]=ops.at(peek());
        if(prec<minPrec||(peek()=="%"&&ahead()=="{"))break;
        take();int n=line;
        if(prec<=3){
            int target=emit(op,0,n);expr(prec+(op!=COALESCE));
            if(op!=COALESCE)emit(TRUTH);
            patch(target);
        }else{
            size_t before=code.size();expr(prec+1);
            if(before>0&&code.size()==before+1&&code.back().op==NUM&&code[before-1].op==NUM&&op>=ADD&&op<=MOD){
                I x=code[before-1].a,y=code.back().a;
                if((op!=DIV&&op!=MOD)||(y&&!(x==INT64_MIN&&y==-1))){
                    code.pop_back();code.back().a=compute(op,x,y,n);continue;
                }
            }
            emit(op,0,n);
        }
    }
    while(minPrec==1&&eat("|>")){
        string key=name();int n=line;need("(");
        if(key=="map"||key=="filter"){transformList(key=="filter");continue;}
        int count=arguments();
        if(properties().count(key)){
            auto [lo,hi]=properties().at(key);
            if(count<lo||count>hi)fail("引数の数が違います "+key,n);
            emit(PROP,(I(literal(key))<<10)|256|count,n);
        }else if(builtin.count(key)){
            auto [op,arity]=builtin.at(key);
            if(count+1!=arity||op==HOST)fail("パイプの引数が不正です "+key,n);
            emit(op,0,n);
        }else fixes.push_back({emit(CALL,0,n),key,count+1});
    }
}
void patternValue(){
    if(eat("null"))emit(NIL);
    else if(eat("true"))emit(BOOL,1);
    else if(eat("false"))emit(BOOL,0);
    else if(peek()[0]=='"')textExpr(take());
    else if(identifier(peek()))emit(GET,lookup(name()));
    else expr(8);
}
void matchBody(bool result){
    int subject=allocSlot();expr();emit(SET,subject);need("{");
    vector<int> ends;bool wildcard=false;
    while(!eat("}")){
        if(wildcard)fail("_ は最後の分岐に置いてください");
        bool caseForm=eat("case");
        int missed=-1;
        if(eat("_"))wildcard=true;
        else{
            vector<int> success;
            do{
                emit(GET,subject);patternValue();
                if(peek()==".."||peek()=="..="){
                    bool closed=take()=="..=";
                    emit(GE);int skip=emit(AND_JUMP);
                    emit(GET,subject);patternValue();emit(closed?LE:LT);emit(TRUTH);patch(skip);
                }else emit(IS_MATCH);
                if(peek()=="|")success.push_back(emit(OR_JUMP));
            }while(eat("|"));
            for(int j:success)patch(j);
            missed=emit(JZ);
        }
        if(caseForm&&eat("if")){
            expr();emit(TRUTH);
            int guardMiss=emit(JZ);
            block();
            ends.push_back(emit(JMP));
            patch(guardMiss);
            if(missed>=0)patch(missed);
            continue;
        }
        if(!caseForm)need("=>");
        if(result&&!caseForm)expr();
        else if(peek()=="{")block();
        else statement();
        ends.push_back(emit(JMP));
        if(missed>=0)patch(missed);
        eat(",");eat(";");
    }
    if(result&&!wildcard)emit(NIL);
    for(int j:ends)patch(j);
}
void loopBody(int start,int stop,int counter=-1,int last=-1,int delta=1){
    loops.push_back({protectedDepth,{},{},int(cleanups.size())});
    block();
    for(int j:loops.back().continues)patch(j);
    if(counter>=0){
        if(last>=0){
            emit(GET,counter);emit(GET,last);emit(NE);
            loops.back().exits.push_back(emit(JZ));
        }
        increment(counter,delta);
    }
    emit(JMP,start);patch(stop);
    for(int j:loops.back().exits)patch(j);
    loops.pop_back();
}
void forLoop(){
    string first=name(),second;
    if(eat(","))second=name();
    need("in");expr();scopes.emplace_back();
    if(peek()==".."||peek()=="..="){
        if(!second.empty())fail("範囲ループの変数は1個です");
        bool closed=take()=="..=";
        int counter=allocSlot(),end=allocSlot();
        emit(CHECK,0);emit(SET,counter);expr();emit(CHECK,0);emit(SET,end);
        declare(first);int item=lookup(first);constants.insert(item);
        if(isCellVar(first)){emit(NIL);emit(MAKE_CELL);emit(SET,item);}
        int start=code.size();
        emit(GET,counter);emit(GET,end);emit(closed?LE:LT);int stop=emit(JZ);
        emit(GET,counter);emit(isCellVar(first)?CELL_SET:SET,item);
        loopBody(start,stop,counter,closed?end:-1);
    }else{
        int source=allocSlot(),i=allocSlot();
        emit(TO_ITER);emit(SET,source);emit(NUM,0);emit(SET,i);
        declare(first);int item=lookup(first);constants.insert(item);
        if(isCellVar(first)){emit(NIL);emit(MAKE_CELL);emit(SET,item);}
        int start=code.size();
        emit(GET,i);emit(GET,source);emit(LENGTH);emit(LT);int stop=emit(JZ);
        string itemName=first;
        if(!second.empty()){
            emit(GET,i);emit(isCellVar(first)?CELL_SET:SET,item);
            declare(second);item=lookup(second);constants.insert(item);itemName=second;
            if(isCellVar(second)){emit(NIL);emit(MAKE_CELL);emit(SET,item);}
        }
        emit(GET,i);emit(LOCAL_INDEX,source);emit(isCellVar(itemName)?CELL_SET:SET,item);
        loopBody(start,stop,i);
    }
    scopes.pop_back();
}
void branch(bool chance){
    Guard guard;expr();
    if(chance){need("%");emit(CHANCE);}
    int skip=emit(JZ);block();
    if(eat("else")){
        int out=emit(JMP);patch(skip);
        if(eat("if"))branch(false);
        else if(eat("chance"))branch(true);
        else block();
        patch(out);
    }else patch(skip);
}
void assignment(){
    auto id=name();
    bool global=isGlobalVar(id),nonlocal=isNonlocalVar(id);
    int k=(global&&findLocal(id)<0)?-1:lookup(id);
    if(k>=0)writable(k);
    bool plain=!global&&!nonlocal&&!isCellVar(id);
    bool indexed=true;
    if(eat(".")){
        string key=take();if(!identifier(key))fail("フィールド名が必要です");
        emit(STR,literal(key));
    }else if(eat("[")){expr();need("]");}
    else indexed=false;
    int objSlot=k,keySlot=-1;
    if(indexed&&!plain){
        keySlot=allocSlot();emit(SET,keySlot);
        objSlot=allocSlot();emitVarGet(id,k);emit(SET,objSlot);
        emit(GET,keySlot);
    }
    auto op=take();
    if(op=="="){
        if(!indexed)staticTypeCheck(annotations.count(k)?annotations[k]:"",posi,id);
        expr();
    }else{
        static map<string,Op> compounds={{"+=",ADD},{"-=",SUB},{"*=",MUL},{"/=",DIV},{"%=",MOD},{"++",ADD},{"--",SUB}};
        if(!compounds.count(op))fail("代入演算子が必要です");
        if(indexed){emit(DUP);emit(LOCAL_INDEX,objSlot);}
        else emitVarGet(id,k);
        if(op=="++"||op=="--")emit(NUM,1);
        else expr();
        emit(compounds.at(op));
    }
    if(indexed){
        emit(STORE,objSlot);
        if(!plain){emit(GET,objSlot);emitVarSet(id,k);}
    }else{
        if(k>=0)checkSlot(k);
        emitVarSet(id,k);
    }
}
// return/break/continue で抜ける時に finally / with close を実行する
void emitCleanups(int fromDepth){
    for(int i=int(cleanups.size())-1;i>=fromDepth;--i){
        Cleanup c=cleanups[i];
        if(c.kind<=2)emit(UNPROTECT);
        if(c.kind==0||c.kind==3){
            cleanups.erase(cleanups.begin()+i);
            size_t saved=posi;posi=c.finStart;block();posi=saved;
            cleanups.insert(cleanups.begin()+i,c);
        }else if(c.kind==1){
            for(int j=int(c.withItems.size())-1;j>=0;--j){
                emit(GET,c.withItems[j]);emit(WITH_CLOSE);emit(DISCARD);
            }
        }
    }
}
// try / except / finally / catch
void tryStatement(){
    size_t finallyStart=string::npos,finallyEnd=string::npos;
    {
        size_t i=posi;
        auto skipBlock=[&](){
            while(i<tokens.size()&&tokens[i].s!="{")++i;
            int depth=0;
            while(i<tokens.size()){
                if(tokens[i].s=="{")++depth;
                else if(tokens[i].s=="}"&&--depth==0){++i;break;}
                ++i;
            }
        };
        skipBlock();
        while(i<tokens.size()&&(tokens[i].s=="except"||tokens[i].s=="catch"))skipBlock();
        if(i<tokens.size()&&tokens[i].s=="finally"){
            finallyStart=i+1;
            skipBlock();
            finallyEnd=i;
        }
    }
    auto parseFinally=[&](){
        size_t saved=posi;posi=finallyStart;block();posi=saved;
    };
    int handler=emit(PROTECT);++protectedDepth;
    cleanups.push_back({finallyStart!=string::npos?0:2,finallyStart,finallyEnd,{}});
    block();
    --protectedDepth;emit(UNPROTECT);
    if(finallyStart!=string::npos)parseFinally();
    vector<int> endJumps{emit(JMP)};
    patch(handler);
    if(!cleanups.empty())cleanups.back().kind=finallyStart!=string::npos?3:4;
    vector<int> clauseEnds;
    bool anyClause=false,alwaysMatch=false;
    while(peek()=="except"||peek()=="catch"){
        anyClause=true;
        bool legacy=eat("catch");
        if(!legacy)need("except");
        vector<string> types;string bind;
        if(legacy){
            alwaysMatch=true;
            bool parens=eat("(");bind=name();if(parens)need(")");
        }else if(peek()!="{"){
            if(eat("(")){
                do{types.push_back(name());}while(eat(","));
                need(")");
            }else types.push_back(name());
            if(eat("as"))bind=name();
        }else alwaysMatch=true;
        int nextClause=-1;
        if(!types.empty()){
            string spec;
            for(auto& t:types){if(!spec.empty())spec+=",";spec+=t;}
            emit(EXC_MATCH,literal(spec));
            nextClause=emit(JZ);
        }
        scopes.emplace_back();
        if(bind.empty())bind="$exc";
        declare(bind);int slot=lookup(bind);
        if(legacy)emit(EXC_STR);
        emit(SET,slot);
        excSlots.push_back(slot);
        block();
        excSlots.pop_back();
        scopes.pop_back();
        clauseEnds.push_back(emit(JMP));
        if(nextClause>=0)patch(nextClause);
    }
    if(!anyClause&&finallyStart==string::npos)
        fail("tryにはexceptかfinally（catch）が必要です");
    if(!alwaysMatch){
        if(finallyStart!=string::npos)parseFinally();
        emit(RAISE);
    }
    for(int j:clauseEnds)patch(j);
    cleanups.pop_back();
    if(finallyStart!=string::npos){
        parseFinally();
        posi=finallyEnd;
    }
    for(int j:endJumps)patch(j);
}
// with expr as name: ... 終了時にclose/disposeを呼ぶ
void withStatement(){
    vector<int> items;
    scopes.emplace_back();
    do{
        expr();
        string bind="$with"+to_string(items.size());
        if(eat("as"))bind=name();
        declare(bind);int slot=lookup(bind);
        emit(SET,slot);items.push_back(slot);
    }while(eat(","));
    int handler=emit(PROTECT);++protectedDepth;
    cleanups.push_back({1,string::npos,string::npos,items});
    block();
    cleanups.pop_back();
    --protectedDepth;emit(UNPROTECT);
    for(int i=int(items.size())-1;i>=0;--i){
        emit(GET,items[i]);emit(WITH_CLOSE);emit(DISCARD);
    }
    int end=emit(JMP);patch(handler);
    int excSlot=allocSlot();emit(SET,excSlot);
    for(int i=int(items.size())-1;i>=0;--i){
        emit(GET,items[i]);emit(WITH_CLOSE);emit(DISCARD);
    }
    emit(GET,excSlot);emit(RAISE);patch(end);
    scopes.pop_back();
}
void defStatement(){
    vector<int> decs=parseDecorators();
    need("fn");string id=name();
    if(scopes.back().count(id))fail("変数の重複 "+id);
    declare(id);int slot=lookup(id);
    lambdaExpr(2);
    emit(SET,slot);emit(FN_SELF,slot);
    if(!decs.empty()){
        int orig=allocSlot();emit(GET,slot);emit(SET,orig);
        applyDecorators(decs,slot);
        emit(FN_SELF_FROM,orig|(slot<<9));
    }
}
void statement(){
    if(peek()=="global"||peek()=="nonlocal"){
        bool isGlobal=take()=="global";
        do{
            string id=name();
            if(isGlobal){
                globalNames.insert(id);
                if(inFn&&!fnGlobals.empty())fnGlobals.back().insert(id);
            }else{
                nonlocalNames.insert(id);
                if(!inFn)fail("nonlocal は関数内専用です");
                fnNonlocals.back().insert(id);
                int found=-1;
                for(int si=int(scopes.size())-2;si>=0;--si)
                    if(scopes[si].count(id)){found=scopes[si][id];break;}
                if(found<0)fail("nonlocal 対象がありません "+id);
                fnNonlocalBind.back()[id]=found;
                scopes.back()[id]=found;
            }
        }while(eat(","));
    }
    else if(peek()=="let"&&ahead(2)==","){take();multiAssign(true);}
    else if(identifier(peek())&&ahead()==",")multiAssign(false);
    else if(eat("try"))tryStatement();
    else if(eat("with"))withStatement();
    else if(peek()=="@"||peek()=="fn")defStatement();
    else if(eat("pass")){}
    else if(eat("assert")){
        expr();emit(NOTV);int skip=emit(JZ);
        if(eat(","))expr();else emit(STR,literal("assert"));
        emit(MAKE_EXC,(I(literal("AssertionError"))<<1)|1);emit(RAISE);patch(skip);
    }else if(eat("throw")||eat("raise")){
        if(peek()=="}"||peek()==";"||peek()=="else"||peek()=="except"||
           peek()=="finally"||peek()=="catch"||peek().empty()){
            if(excSlots.empty())fail("再送出できる例外がありません");
            emit(GET,excSlots.back());emit(RAISE);
        }else{expr();emit(RAISE);}
    }
    else if(peek()=="break"||peek()=="continue"){
        string which=take();
        if(loops.empty())fail(which+" はループ内専用です");
        emitCleanups(loops.back().cleanupDepth);
        auto &dest=which=="break"?loops.back().exits:loops.back().continues;
        dest.push_back(emit(JMP));
    }else if(peek()=="let"||peek()=="const"){
        bool immutable=take()=="const";
        string id=name();string annotation;
        if(eat(":"))annotation=typeSpec();
        need("=");
        bool rebind=!immutable&&scopes.back().count(id)&&peek()==id&&(ahead()=="."||ahead()=="?.");
        if(rebind)writable(lookup(id));
        if(!annotation.empty())staticTypeCheck(annotation,posi,id);
        expr();
        if(rebind)scopes.back()[id]=allocSlot();else declare(id);
        int k=lookup(id);
        if(immutable)constants.insert(k);
        if(!annotation.empty()){
            annotations[k]=annotation;
            if(annotation!="auto")emit(CHECK_SPEC,literal(annotation));
        }
        if(isGlobalVar(id)){emit(DUP);emit(GLOBAL_SET,literal(id));}
        if(isCellVar(id)&&!isNonlocalVar(id))emit(MAKE_CELL);
        emit(SET,k);
    }else if(eat("print")||eat("say")){
        need("(");bool first=true;
        if(!eat(")")){
            do{
                if(!first)emit(TXT,literal(" "));
                if(peek()[0]=='"'&&(ahead()==")"||ahead()==",")&&peek().find_first_of("{}\\")==string::npos){
                    auto t=take();emit(TXT,literal(t.substr(1,t.size()-2)));
                }else{expr();emit(PRINT);}
                first=false;
            }while(eat(",")&&peek()!=")");
            need(")");
        }
        emit(TXT,0);
    }else if(eat("if"))branch(false);
    else if(eat("chance"))branch(true);
    else if(eat("match"))matchBody(false);
    else if(eat("for"))forLoop();
    else if(eat("while")){
        int start=code.size();expr();int stop=emit(JZ);loopBody(start,stop);
    }else if(eat("repeat")){
        int k=allocSlot();expr();emit(SET,k);int start=code.size();
        emit(GET,k);emit(NUM,0);emit(GT);int stop=emit(JZ);loopBody(start,stop,k,-1,-1);
    }else if(eat("return")){
        if(!inFn)fail("return は関数内専用です");
        if(peek()=="}"||peek()==";"||peek()=="else"||peek()=="except"||
           peek()=="finally"||peek()=="catch"||peek().empty()){
            if(!returnSpec.empty())staticTypeCheck(returnSpec,posi,"戻り値");
            emit(NIL);
        }else{
            if(!returnSpec.empty())staticTypeCheck(returnSpec,posi,"戻り値");
            expr();
        }
        if(!returnSpec.empty())emit(CHECK_SPEC,literal(returnSpec));
        emitCleanups(fnCleanupBase.empty()?0:fnCleanupBase.back());
        emit(RET);
    }else if(peek()=="await"||peek()=="yield"||peek()=="lambda"||ahead()=="("||(ahead()=="."&&ahead(3)=="(")){
        expr();emit(DISCARD);
    }else if(identifier(peek())&&ahead()==":"&&findLocal(peek())<0&&
             [&]{size_t at=posi+2;int d=0;
                 while(at<tokens.size()){
                     auto &w=tokens[at].s;
                     if(w=="[")++d;else if(w=="]")--d;
                     else if(d==0&&(w=="="||w==";"||w=="}"||w.empty()))break;
                     ++at;
                 }
                 return at<tokens.size()&&tokens[at].s=="=";}()){
        string id=name();need(":");string annotation=typeSpec();need("=");
        staticTypeCheck(annotation,posi,id);
        expr();declare(id);int k=lookup(id);
        annotations[k]=annotation;
        if(annotation!="auto")emit(CHECK_SPEC,literal(annotation));
        if(isGlobalVar(id)){emit(DUP);emit(GLOBAL_SET,literal(id));}
        if(isCellVar(id)&&!isNonlocalVar(id))emit(MAKE_CELL);
        emit(SET,k);
    }else if(ahead()=="="&&findLocal(peek())<0&&!isNonlocalVar(peek())){
        string id=name();need("=");expr();declare(id);int k=lookup(id);
        if(isGlobalVar(id)){emit(DUP);emit(GLOBAL_SET,literal(id));}
        if(isCellVar(id))emit(MAKE_CELL);
        emit(SET,k);
    }else assignment();
    eat(";");
}
