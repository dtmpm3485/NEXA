#pragma once
// Find a separator at the current nesting depth without crossing a block.
size_t delimiter(size_t at,const string &wanted){
    int depth=0;
    for(size_t i=at;i<tokens.size();++i){
        const auto &w=tokens[i].s;
        if(!depth){
            if(w==wanted)return i;
            if(w.empty()||w==";"||w==","||w=="{"||w=="else"||w=="="||w=="=>")break;
        }
        if(w=="("||w=="["||w=="?["||w=="{")++depth;
        if((w==")"||w=="]"||w=="}")&&--depth<0)break;
    }
    return string::npos;
}
struct Param {string key;string fallback;bool rest;string type;};
map<string,vector<Param>> signatures;
void collectSignatures(){
    size_t old=posi;int row=line;
    for(size_t j=0;j+3<tokens.size();++j){
        if(tokens[j].s!="fn"||tokens[j+2].s!="(")continue;
        posi=j+3;
        vector<Param> params;bool optional=false;
        while(!eat(")")){
            if(params.size()>=256)fail("引数が多すぎます");
            bool rest=eat("*");string key=take();
            string ptype;
            if(eat(":")){
                int d=0;
                while(true){
                    string w=take();ptype+=w;
                    if(w=="[")++d;
                    else if(w=="]")--d;
                    if(d==0&&(peek()==","||peek()==")"||peek()=="="))break;
                }
            }
            string val;
            if(eat("=")){
                bool minus=eat("-");val=take();
                if(rest||(!isdigit((unsigned char)val[0])&&(minus|| (val[0]!='"'&&val!="true"&&val!="false"&&val!="null"))))
                    fail("既定値は定数を指定してください");
                if(minus)val="-"+val;
                optional=true;
            }else if(optional&&!rest)fail("必須引数を先に指定してください");
            params.push_back({key,val,rest,ptype});
            if(rest||!eat(",")){need(")");break;}
        }
        signatures[tokens[j+1].s]=move(params);
    }
    posi=old;line=row;
}
void defaultValue(string val){
    if(val[0]=='"'){
        string text;
        for(size_t i=1;i+1<val.size();++i){
            if(val[i]!='\\')text+=val[i];
            else{char c=val[++i];text+=c=='n'?'\n':c=='t'?'\t':c;}
        }
        emit(STR,literal(move(text)));
    }
    else if(val=="null")emit(NIL);
    else if(val=="true"||val=="false")emit(BOOL,val=="true");
    else if(val.find('.')!=string::npos){val.erase(remove(val.begin(),val.end(),'_'),val.end());emit(REAL,literal(val));}
    else emit(NUM,integerText(val));
}
int callArgs(const string& id){
    auto it=signatures.find(id);
    if(it==signatures.end()||it->second.empty())return arguments();
    const auto &params=it->second;
    bool rest=params.back().rest,named=false;
    int fixed=int(params.size())-rest,extra=0,next=0;
    vector<int> local(fixed,-1);
    if(!eat(")")){
        do{
            int index=next++;
            if(identifier(peek())&&ahead()=="="){
                named=true;string key=take();need("=");
                index=0;while(index<fixed&&params[index].key!=key)++index;
                if(index==fixed)fail("不明な引数 "+key);
            }else if(named)fail("位置引数を先に指定してください");
            if(index>=fixed&&!rest)fail("引数の数が違います "+id);
            if(index<fixed&&local[index]!=-1)fail("引数の重複");
            expr();
            if(index>=fixed)++extra;
            else if(named){local[index]=allocSlot();emit(SET,local[index]);}
            else local[index]=-2;
        }while(eat(",")&&peek()!=")");
        need(")");
    }
    for(int i=0;i<fixed;++i){
        if(local[i]>=0)emit(GET,local[i]);
        else if(local[i]==-1){
            if(params[i].fallback.empty())fail("引数の数が違います "+id);
            defaultValue(params[i].fallback);
        }
    }
    if(rest)emit(LIST,extra);
    return params.size();
}
void indexExpr(bool safe){
    if(delimiter(posi,":")==string::npos){expr();need("]");emit(safe?SAFE_INDEX:INDEX);return;}
    if(peek()==":")emit(NIL);else expr();
    need(":");
    if(peek()=="]"||peek()==":")emit(NIL);else expr();
    if(eat(":")&&peek()!="]")expr();else emit(NUM,1);
    need("]");emit(PROP,(I(literal("slice"))<<10)|256|3);
}
void comprehension(size_t sep){
    size_t body=posi;posi=sep+1;
    string key=name();need("in");
    int source=allocSlot(),end=allocSlot(),idx=allocSlot(),out=allocSlot();
    expr();emit(SET,source);
    bool range=peek()==".."||peek()=="..=";
    bool closed=false;
    if(range){closed=take()=="..=";expr();emit(SET,end);emit(GET,source);}
    else{emit(GET,source);emit(LENGTH);emit(SET,end);emit(NUM,0);}
    emit(SET,idx);emit(LIST,0);emit(SET,out);
    scopes.emplace_back();declare(key);int item=lookup(key);constants.insert(item);
    int start=code.size();
    emit(GET,idx);emit(GET,end);emit(closed?LE:LT);int stop=emit(JZ);
    emit(GET,idx);if(!range)emit(LOCAL_INDEX,source);emit(SET,item);
    int skip=-1;if(eat("if")){expr();skip=emit(JZ);}
    need("]");size_t after=posi;
    posi=body;expr();if(posi!=sep)fail("内包表記の式が不正です");
    posi=after;emit(PUSH_ITEM,out);emit(DISCARD);
    if(skip>=0)patch(skip);
    int done=-1;
    if(closed){emit(GET,idx);emit(GET,end);emit(NE);done=emit(JZ);}
    increment(idx);emit(JMP,start);patch(stop);if(done>=0)patch(done);
    emit(GET,out);scopes.pop_back();
}
void multiAssign(bool fresh){
    vector<string> names;set<string> used;
    do{auto id=name();if(!used.insert(id).second)fail("代入先の重複");names.push_back(id);}while(eat(","));
    need("=");
    for(size_t i=0;i<names.size();++i){if(i)need(",");expr();}
    if(peek()==",")fail("代入する値が多すぎます");
    for(auto it=names.rbegin();it!=names.rend();++it){
        bool existed=findLocal(*it)>=0;
        if(fresh||!existed)declare(*it);
        int k=lookup(*it);writable(k);checkSlot(k);
        if(isCellVar(*it)&&!isNonlocalVar(*it)&&!isGlobalVar(*it)&&!existed){emit(MAKE_CELL);emit(SET,k);}
        else emitVarSet(*it,k);
    }
}
