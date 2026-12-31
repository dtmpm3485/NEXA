#pragma once
map<int,int> annotations;
set<int> constants;
int returnKind=-1,protectedDepth=0;
struct Loop {
    int guards;
    vector<int> exits,continues;
};
vector<Loop> loops;
int typeId(){
    static map<string,int> kinds={{"i64",0},{"f64",1},{"bool",2},{"string",3},{"array",4},{"dict",5}};
    string type=take();
    if(!kinds.count(type))fail("未定義の型 "+type);
    return kinds[type];
}
const string& ahead(size_t offset=1){return tokens[min(posi+offset,tokens.size()-1)].s;}
int findLocal(const string& id){
    for(auto it=scopes.rbegin();it!=scopes.rend();++it)if(it->count(id))return it->at(id);
    return -1;
}
void writable(int k){if(constants.count(k))fail("const は変更できません");}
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
void checkSlot(int k){if(annotations.count(k)){if(annotations[k]<0)emit(INFER_CHECK,k);else emit(CHECK,annotations[k]);}}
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
// Keep lexical slot indices inside the closure. Capture only referenced outer values.
void lambdaExpr(){
    int skip=emit(JMP),entry=code.size(),base=slots,oldReturn=returnKind,oldDepth=protectedDepth;
    bool saved=inFn;
    auto previousLoops=move(loops);loops.clear();protectedDepth=0;
    auto oldTypes=annotations;auto oldConstants=constants;
    inFn=true;returnKind=-1;scopes.emplace_back();
    if(eat("(")){
        if(!eat(")")){
            do{declare(name());if(eat(":"))annotations[slots-1]=typeId();}while(eat(","));
            need(")");
        }
    }else declare(name());
    need("=>");int arity=slots-base;
    for(int k=slots-1;k>=base;--k){checkSlot(k);emit(SET,k);}
    if(peek()=="{"){block();emit(NIL);}else expr();
    emit(RET);patch(skip);
    set<int> captured;
    for(int i=entry;i<int(code.size());++i){
        auto [op,a,n]=code[i];
        if(a<base&&(op==GET||op==SET||op==LOCAL_INDEX||op==STORE||op==PUSH_ITEM||op==POP_ITEM))captured.insert(int(a));
    }
    for(int k:captured){emit(NUM,k);emit(GET,k);}
    emit(MAKE_FN,(I(entry)<<18)|(I(arity)<<9)|I(captured.size()));
    scopes.pop_back();slots=base;annotations=move(oldTypes);constants=move(oldConstants);
    loops=move(previousLoops);inFn=saved;returnKind=oldReturn;protectedDepth=oldDepth;
}
void textExpr(string s){
    bool first=true;string buf;
    auto join=[&](){if(!first)emit(ADD);first=false;};
    auto flush=[&](){if(!buf.empty()){emit(STR,literal(buf));join();buf.clear();}};
    for(size_t i=1;i+1<s.size();++i){
        if(s[i]=='\\'){char c=s[++i];buf+=c=='n'?'\n':c=='t'?'\t':c;}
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
    if(startsLambda())lambdaExpr();
    else if(eat("match"))matchBody(true);
    else if(eat("await")){expr(8);emit(WAIT_ONE);}
    else if(eat("!")){expr(8);emit(NOTV);}
    else if(eat("(")){expr();need(")");}
    else if(eat("-")){emit(NUM,0);expr(8);emit(SUB);}
    else if(eat("true"))emit(BOOL,1);
    else if(eat("false"))emit(BOOL,0);
    else if(eat("null"))emit(NIL);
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
        if(k>=0&&peek()=="."&&(ahead()=="push"||ahead()=="pop")&&ahead(2)=="("){
            writable(k);need(".");bool push=take()=="push";need("(");
            if(push)expr();
            need(")");emit(push?PUSH_ITEM:POP_ITEM,k);
        }else if(k>=0){
            if(peek()=="["&&delimiter(posi+1,":")==string::npos){take();expr();need("]");emit(LOCAL_INDEX,k,n);}
            else emit(GET,k,n);
        }else if(eat("(")){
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
        need("=>");
        if(result)expr();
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
    loops.push_back({protectedDepth,{},{}});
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
        int start=code.size();
        emit(GET,counter);emit(GET,end);emit(closed?LE:LT);int stop=emit(JZ);
        emit(GET,counter);emit(SET,item);
        loopBody(start,stop,counter,closed?end:-1);
    }else{
        int source=allocSlot(),i=allocSlot();
        emit(TO_ITER);emit(SET,source);emit(NUM,0);emit(SET,i);
        declare(first);int item=lookup(first);constants.insert(item);
        int start=code.size();
        emit(GET,i);emit(GET,source);emit(LENGTH);emit(LT);int stop=emit(JZ);
        if(!second.empty()){
            emit(GET,i);emit(SET,item);
            declare(second);item=lookup(second);constants.insert(item);
        }
        emit(GET,i);emit(LOCAL_INDEX,source);emit(SET,item);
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
    auto id=name();int k=lookup(id);writable(k);
    bool indexed=true;
    if(eat(".")){
        string key=take();if(!identifier(key))fail("フィールド名が必要です");
        emit(STR,literal(key));
    }else if(eat("[")){expr();need("]");}
    else indexed=false;
    auto op=take();
    if(op=="=")expr();
    else{
        static map<string,Op> compounds={{"+=",ADD},{"-=",SUB},{"*=",MUL},{"/=",DIV},{"%=",MOD},{"++",ADD},{"--",SUB}};
        if(!compounds.count(op))fail("代入演算子が必要です");
        if(indexed){emit(DUP);emit(LOCAL_INDEX,k);}
        else emit(GET,k);
        if(op=="++"||op=="--")emit(NUM,1);
        else expr();
        emit(compounds.at(op));
    }
    if(indexed)emit(STORE,k);
    else{checkSlot(k);emit(SET,k);}
}
void statement(){
    if(peek()=="let"&&ahead(2)==","){take();multiAssign(true);}
    else if(identifier(peek())&&ahead()==",")multiAssign(false);
    else if(eat("try")){
        int handler=emit(PROTECT);++protectedDepth;block();--protectedDepth;emit(UNPROTECT);
        int end=emit(JMP);patch(handler);
        need("catch");bool parens=eat("(");string id=name();if(parens)need(")");
        scopes.emplace_back();declare(id);emit(SET,lookup(id));block();scopes.pop_back();patch(end);
    }else if(eat("throw")){expr();emit(RAISE);}
    else if(peek()=="break"||peek()=="continue"){
        string which=take();
        if(loops.empty())fail(which+" はループ内専用です");
        for(int j=loops.back().guards;j<protectedDepth;++j)emit(UNPROTECT);
        auto &dest=which=="break"?loops.back().exits:loops.back().continues;
        dest.push_back(emit(JMP));
    }else if(peek()=="let"||peek()=="const"){
        bool immutable=take()=="const";
        string id=name();int annotation=-1;
        if(eat(":"))annotation=eat("auto")?-2:typeId();
        need("=");
        bool rebind=!immutable&&scopes.back().count(id)&&peek()==id&&(ahead()=="."||ahead()=="?.");
        if(rebind)writable(lookup(id));
        expr();
        if(rebind)scopes.back()[id]=allocSlot();else declare(id);
        int k=lookup(id);
        if(immutable)constants.insert(k);
        if(annotation==-2)annotations[k]=-2;
        if(annotation>=0){annotations[k]=annotation;emit(CHECK,annotation);}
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
        expr();if(returnKind>=0)emit(CHECK,returnKind);emit(RET);
    }else if(peek()=="await"||ahead()=="("||(ahead()=="."&&ahead(3)=="(")){
        expr();emit(DISCARD);
    }else if(ahead()=="="&&findLocal(peek())<0){
        string id=name();need("=");expr();declare(id);emit(SET,lookup(id));
    }else assignment();
    eat(";");
}
