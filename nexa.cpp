#ifdef __APPLE__
#include <mach-o/dyld.h>
#endif
#include <algorithm>
#include <iostream>
#include <fstream>
#include <iterator>
#include <filesystem>
#include <cstdint>
#include <string>
#include <vector>
#include <map>
#include <set>
#include <charconv>
#include <stdexcept>
#include <cctype>
#include <cstdlib>
#include <utility>
#include <iomanip>
#include <unistd.h>
#include <sys/wait.h>
using namespace std;
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC push_options
#pragma GCC optimize("O3")
#endif
#include "runtime.hpp"
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC pop_options
#endif
#include "convenience.hpp"
#include "tasks.hpp"
#include "embedded.hpp"
#include "identifiers.hpp"
struct Token {string s; int line;};
vector<Token> tokens;
size_t posi;
int line=1;
void fail(string msg,int n=0){
    throw runtime_error(to_string(n?n:line)+"行目: "+msg);
}

// Python式インデントブロックを波括弧へ変換する前処理。
// タブは8カラムとして数える。文字列・コメント・括弧内のコロンは対象外。
// 閉じ括弧は前の行末へ付けるので行番号は変わらない。
string indentTransform(const string& src){
    vector<string> lines;string cur;
    for(char c:src){if(c=='\n'){lines.push_back(cur);cur.clear();}else cur+=c;}
    lines.push_back(cur);
    auto indentOf=[](const string& t){
        int col=0;size_t i=0;
        while(i<t.size()&&(t[i]==' '||t[i]=='\t')){col+=t[i]=='\t'?8-(col%8):1;++i;}
        return pair<int,size_t>{col,i};
    };
    auto stripComment=[](const string& t){
        bool inS=false,inD=false;
        for(size_t i=0;i<t.size();++i){
            char c=t[i];
            if(c=='\\'&&(inS||inD)){++i;continue;}
            if(c=='\''&&!inD)inS=!inS;
            else if(c=='"'&&!inS)inD=!inD;
            else if(!inS&&!inD&&c=='#'&&!(i&&isalnum((unsigned char)t[i-1])))return t.substr(0,i);
            else if(!inS&&!inD&&c=='/'&&i+1<t.size()&&t[i+1]=='/')return t.substr(0,i);
        }
        return t;
    };
    // 括弧・波括弧の文脈を追い、行頭深度のコロン位置を返す。
    // 辞書リテラル内の行はインデント処理の対象外にする。
    int parenDepth=0;
    vector<char> braceCtx; // 'b'=ブロック 'd'=辞書
    auto scan=[&](const string& t,vector<size_t>& colons){
        bool inS=false,inD=false;
        int localParen=0,localBrace=0;
        string prevWord;char prevChar=0;
        for(size_t i=0;i<t.size();++i){
            char c=t[i];
            if(c=='\\'&&(inS||inD)){++i;continue;}
            if(c=='\''&&!inD){inS=!inS;prevChar=c;continue;}
            if(c=='"'&&!inS){inD=!inD;prevChar=c;continue;}
            if(inS||inD)continue;
            if(isalnum((unsigned char)c)||c=='_'){prevWord+=c;prevChar=c;continue;}
            if(c=='('||c=='['){++parenDepth;++localParen;}
            else if(c==')'||c==']'){--parenDepth;--localParen;}
            else if(c=='{'){
                bool dict=prevWord=="return"||
                    (prevChar&&string("=(:,[!&|+-*/%<>?").find(prevChar)!=string::npos&&
                     !(prevChar=='>'&&i>=2&&t[i-2]=='='));
                braceCtx.push_back(dict?'d':'b');++localBrace;
            }
            else if(c=='}'){if(!braceCtx.empty())braceCtx.pop_back();--localBrace;}
            else if(c==':'&&localParen==0&&localBrace==0)colons.push_back(i);
            if(c!=' '&&c!='\t'){prevChar=c;if(!isalnum((unsigned char)c))prevWord.clear();}
        }
    };
    static const set<string> headers={"def","fn","if","elif","else","for","while","try",
        "except","finally","class","with","async","match","case"};
    vector<string> out;
    vector<int> stack{0};
    bool pending=false;int pendingIndent=0;
    for(auto& raw:lines){
        string line=raw;
        if(!line.empty()&&line.back()=='\r')line.pop_back();
        string code=stripComment(line);
        auto [indent,bodyPos]=indentOf(code);
        string body=code.substr(bodyPos);
        bool blank=body.find_first_not_of(" \t")==string::npos;
        if(blank||parenDepth>0||(!braceCtx.empty()&&braceCtx.back()=='d')){
            vector<size_t> c;scan(code,c);
            out.push_back(line);continue;
        }
        // 継続節（else等）はブロックを閉じてから開く
        string first;
        {size_t i=0;while(i<body.size()&&(isalnum((unsigned char)body[i])||body[i]=='_'))first+=body[i++];}
        int closes=0;
        while(stack.size()>1&&indent<stack.back()){
            stack.pop_back();++closes;
            if(!braceCtx.empty()&&braceCtx.back()=='b')braceCtx.pop_back();
        }
        if(closes&&!out.empty()){
            for(int i=0;i<closes;++i)out.back()+=" }";
        }
        if(pending){
            if(indent<=pendingIndent)fail("インデントされたブロックが必要です");
            stack.push_back(indent);pending=false;
        }
        vector<size_t> colons;scan(code,colons);
        bool isHeader=headers.count(first)&&!colons.empty();
        if(isHeader){
            // ヘッダのコロンを選ぶ: 行末コロンなら最後、suite付きなら最初
            size_t trimmedEnd=code.find_last_not_of(" \t");
            bool endsColon=trimmedEnd!=string::npos&&code[trimmedEnd]==':'&&
                find(colons.begin(),colons.end(),trimmedEnd)!=colons.end();
            size_t colon=endsColon?colons.back():colons.front();
            // def/class は引数リストの後のコロン
            if(first=="def"||first=="fn"||first=="class"||first=="async"){
                size_t paren=code.find('(');
                if(paren!=string::npos){
                    int dd=0;size_t close=string::npos;
                    for(size_t i=paren;i<code.size();++i){
                        if(code[i]=='(')++dd;
                        else if(code[i]==')'&&--dd==0){close=i;break;}
                    }
                    if(close!=string::npos){
                        for(size_t c:colons)if(c>close){colon=c;break;}
                    }
                }
            }
            string head=line.substr(0,colon);
            string suite=colon+1<line.size()?line.substr(colon+1):"";
            // 旧形式 class Item : Base { ... } は変換しない
            if(first=="class"&&suite.find('{')!=string::npos){
                out.push_back(line);continue;
            }"";
            string suiteCode=stripComment(suite);
            if(first=="class"){
                // class X(Parent): -> class X: Parent {
                size_t paren=head.find('(');
                if(paren!=string::npos){
                    size_t close=head.rfind(')');
                    string namePart=head.substr(0,paren);
                    string parent=close>paren?head.substr(paren+1,close-paren-1):"";
                    auto a=parent.find_first_not_of(" \t"),b=parent.find_last_not_of(" \t");
                    parent=a==string::npos?"":parent.substr(a,b-a+1);
                    head=namePart+(parent.empty()?"":": "+parent);
                }
            }
            if(suiteCode.find_first_not_of(" \t")==string::npos){
                out.push_back(head+" {");
                braceCtx.push_back('b');
                pending=true;pendingIndent=indent;
            }else{
                out.push_back(head+" { "+suite+" }");
            }
            continue;
        }
        out.push_back(line);
    }
    if(pending)fail("インデントされたブロックが必要です");
    int closes=int(stack.size())-1;
    if(closes&&!out.empty())for(int i=0;i<closes;++i)out.back()+=" }";
    string result;
    for(size_t i=0;i<out.size();++i){if(i)result+='\n';result+=out[i];}
    return result;
}

void lex(string src){
    src=indentTransform(src);
    size_t i=0;
    while(i<src.size()){
        size_t b=i;
        unsigned char c=src[i++];
        if(isspace(c)){line+=c=='\n';continue;}
        if(c=='/' && src[i]=='/'){while(i<src.size() && src[i]!='\n') i++;continue;}
        if(c=='#'){while(i<src.size() && src[i]!='\n') i++;continue;}
        if(c==0xe3&&src.compare(b,3,"　")==0){i=b+3;continue;}
        if(c=='b'&&(src[i]=='"'||src[i]=='\'')){
            char quote=src[i++];
            while(i<src.size() && src[i]!=quote){
                if(src[i]=='\n'||!src[i]) fail("bytesリテラルが不正です");
                if(src[i]=='\\'){
                    i++;
                    if(i>=src.size()||string("nt\"\\'rx0").find(src[i])==string::npos) fail("未対応のエスケープ");
                    if(src[i]=='x'){
                        if(i+2>=src.size()||!isxdigit((unsigned char)src[i+1])||!isxdigit((unsigned char)src[i+2]))
                            fail("\\x の後には16進数2桁が必要です");
                        i+=2;
                    }
                }
                i++;
            }
            if(i==src.size()) fail("bytesリテラルを閉じてください");
            i++;
        }else if(auto w=letterWidth(src,b)){
            i=b+w;
            while(auto step=letterWidth(src,i,true))i+=step;
        }else if(isdigit(c)){
            if(c=='0'&&i<src.size()&&string("xXbBoO").find(src[i])!=string::npos){
                while(isalnum((unsigned char)src[i])||src[i]=='_')++i;
            }else{
                auto digits=[&](){
                    while(isdigit((unsigned char)src[i])||src[i]=='_'){
                        if(src[i]=='_'&&(!isdigit((unsigned char)src[i-1])||i+1>=src.size()||!isdigit((unsigned char)src[i+1])))
                            fail("数字の区切り位置が不正です");
                        ++i;
                    }
                };
                digits();
                if(src[i]=='.'&&i+1<src.size()&&isdigit((unsigned char)src[i+1])){
                    ++i;digits();
                }
            }
        }else if(c=='b'&&(src[i]=='"'||src[i]=='\'')){
            char quote=src[i++];
            while(i<src.size() && src[i]!=quote){
                if(src[i]=='\n'||!src[i]) fail("bytesリテラルが不正です");
                if(src[i]=='\\'){
                    i++;
                    if(i>=src.size()||string("nt\"\\'rx0").find(src[i])==string::npos) fail("未対応のエスケープ");
                    if(src[i]=='x'){
                        if(i+2>=src.size()||!isxdigit((unsigned char)src[i+1])||!isxdigit((unsigned char)src[i+2]))
                            fail("\\x の後には16進数2桁が必要です");
                        i+=2;
                    }
                }
                i++;
            }
            if(i==src.size()) fail("bytesリテラルを閉じてください");
            i++;
        }else if(c=='"'||c=='\''){
            char quote=c;
            while(i<src.size() && src[i]!=quote){
                if(src[i]=='\n'||!src[i]) fail("文字列が不正です");
                if(src[i]=='\\'){
                    i++;
                    if(i>=src.size()||string("nt\"\\'rx0").find(src[i])==string::npos) fail("未対応のエスケープ");
                    if(src[i]=='x'){
                        if(i+2>=src.size()||!isxdigit((unsigned char)src[i+1])||!isxdigit((unsigned char)src[i+2]))
                            fail("\\x の後には16進数2桁が必要です");
                        i+=2;
                    }
                }
                i++;
            }
            if(i==src.size()) fail("文字列を閉じてください");
            i++;
        }else{
            static const set<string> pairs={"==","!=","<=",">=","->","=>","++","--","+=","-=","*=","/=","%=","&&","||","??","?.","?[","..","|>"};
            if(pairs.count(src.substr(b,2))){
                ++i;
                if(c=='.'&&src[i]=='=')++i;
            }else if(string("+-*/%(){}[];,=:<>!.|@").find(c)==string::npos)fail("使用できない文字です");
        }
        string word=src.substr(b,i-b);
        if(word.size()>=2&&word[0]=='\''){
            string norm="\"";
            for(size_t k=1;k+1<word.size();++k){
                if(word[k]=='"'&&word[k-1]!='\\')norm+="\\\"";
                else norm+=word[k];
            }
            word=norm+"\"";
        }
        // Python表記のエイリアス
        if(word=="True")word="true";
        else if(word=="False")word="false";
        else if(word=="None")word="null";
        else if(word=="def")word="fn";
        else if(word=="and")word="&&";
        else if(word=="or")word="||";
        else if(word=="not")word="!";
        else if(word=="elif"){tokens.push_back({"else",line});word="if";}
        tokens.push_back({word,line});
    }
    // Python風import: import discord / import discord as d
    for(size_t k=0;k+1<tokens.size();k++){
        if(tokens[k].s=="import"&&letterWidth(tokens[k+1].s,0)){
            string pkg=tokens[k+1].s;
            static const map<string,string> pyAlias={{"re","regex"},{"os","env"},{"sys","system"},{"sqlite3","sqlite"},{"subprocess","process"},{"pathlib","path"},{"datetime","date"},{"urllib","url"}};
            string orig=pkg;
            if(pyAlias.count(pkg))pkg=pyAlias.at(pkg);
            bool hasAs=k+3<tokens.size()&&tokens[k+2].s=="as";
            string alias=hasAs?tokens[k+3].s:orig;
            vector<Token> repl={{"import",tokens[k].line},{"\"pkg:"+pkg+"\"",tokens[k].line},{"as",tokens[k].line},{alias,tokens[k].line}};
            tokens.erase(tokens.begin()+k,tokens.begin()+k+(hasAs?4:2));
            tokens.insert(tokens.begin()+k,repl.begin(),repl.end());
        }
    }
    tokens.push_back({"",line});
}
const string& peek(){line=tokens[posi].line;return tokens[posi].s;}
string take(){auto s=peek();if(s.empty())fail("予期しないファイル末尾");posi++;return s;}
bool eat(string s){if(peek()!=s)return false;take();return true;}
void need(string s){if(!eat(s))fail("「"+s+"」が必要です");}
string name(){
    auto s=take();
    static set<string> reserved={"fn","let","if","else","while","repeat","say","print","return","true","false","async","await","try","catch","throw","const","for","in","break","continue","chance","null","match","raise","except","finally","with","lambda","yield","pass","assert","as","global","nonlocal","case"};
    if(!letterWidth(s,0)||reserved.count(s))fail("識別子が必要です");
    return s;
}

#include "modules.hpp"
#include "classes.hpp"
bool dynamicMode=false;
map<string,pair<Op,int>> builtin={{"await_all",{WAIT_ALL,1}},{"done",{DONE,1}},{"worker_id",{WORKER,0}},{"sleep",{SLEEP_SEC,1}},{"random",{RAND_INT,2}},{"now",{TIME_NOW,0}},{"sleep_ms",{PAUSE_MS,1}},{"__host",{HOST,2}},{"array",{FILL,2}},{"len",{LENGTH,1}},{"input",{INPUT,0}},
    {"read",{READ,1}},{"write",{WRITE,2}},{"str",{CONVERT,1}}};

vector<Ins> code;
vector<string> strings;
int literal(string value){strings.push_back(move(value));return strings.size()-1;}
int emit(Op op,I a=0,int n=0){
    if(op>END&&(op!=CHECK||a!=0))dynamicMode=true;
    code.push_back({op,a,n?n:line});return int(code.size())-1;
}
void patch(int i){code[i].a=code.size();}
struct Func {int addr,argc;bool async=false;bool generator=false;};
bool taskMode=false;
map<string,Func> funcs;
struct Fix {int pc;string id;int argc;};
vector<Fix> fixes;
vector<map<string,int>> scopes(1);
int slots,depth;
bool inFn;
int allocSlot(){if(slots>=256)fail("変数が多すぎます");return slots++;}
string sourceFile;
[[noreturn,gnu::cold]] void missing(const string& id,int row){
    string best;int score=3;
    for(auto& scope:scopes)for(auto& pair:scope){
        auto& b=pair.first;
        if(id.size()>128||b.size()>128||b.empty()||b[0]=='$')continue;
        int d[3][129];
        for(int j=0;j<=int(b.size());++j)d[0][j]=j;
        for(int i=1;i<=int(id.size());++i){
            auto& cur=d[i%3];auto& prev=d[(i+2)%3];cur[0]=i;
            for(int j=1;j<=int(b.size());++j){
                cur[j]=min({prev[j]+1,cur[j-1]+1,prev[j-1]+(id[i-1]!=b[j-1])});
                if(i>1&&j>1&&id[i-1]==b[j-2]&&id[i-2]==b[j-1])cur[j]=min(cur[j],d[(i+1)%3][j-2]+1);
            }
        }
        int cost=d[id.size()%3][b.size()];
        if(cost<score){score=cost;best=b;}
    }
    string msg="未定義の変数 "+id;
    ifstream f(sourceFile);string t;
    for(int i=0;i<row&&getline(f,t);++i)if(i+1==row){
        auto k=t.find(id);if(k!=string::npos)msg+="\n"+sourceFile+"\n"+t+"\n"+string(k,' ')+"^";
    }
    if(!best.empty())msg+="\nもしかして「"+best+"」ですか？";
    fail(msg,row);abort();
}
int lookup(string id){
    for(auto it=scopes.rbegin();it!=scopes.rend();it++)
        if(it->count(id))return it->at(id);
    missing(id,line);
}
void declare(string id){
    if(scopes.back().count(id))fail("変数の重複 "+id);
    scopes.back()[id]=allocSlot();
}
struct Guard{
    Guard(){if(++depth>256)fail("入れ子が深すぎます");}
    ~Guard(){--depth;}
};
I compute(Op,I,I,int);
#include "syntax.hpp"
// A record constructor is a function returning a value-semantic dictionary.
void record(){
    string id=name();
    if(builtin.count(id)||funcs.count(id))fail("関数の重複 "+id);
    need("{");vector<string> fields;vector<string> types;
    if(!eat("}")){
        do{
            auto key=name();
            if(find(fields.begin(),fields.end(),key)!=fields.end())fail("フィールドの重複 "+key);
            fields.push_back(key);types.push_back(eat(":")?typeSpec():"");
            if(fields.size()>256)fail("フィールドが多すぎます");
        }while(eat(","));
        need("}");
    }
    int skip=emit(JMP),count=int(fields.size());
    funcs[id]={int(code.size()),count};
    for(int i=count-1;i>=0;--i){if(!types[i].empty())emit(CHECK_SPEC,literal(types[i]));emit(SET,i);}
    for(int i=0;i<count;++i){emit(STR,literal(fields[i]));emit(GET,i);}
    emit(DICT,count);emit(RET);patch(skip);eat(";");
}
void externalFunction(){
    auto token=take();
    if(token[0]!='"')fail("共有ライブラリのパスが必要です");
    string path=token.substr(1,token.size()-2);
    need("fn");string id=name();
    if(builtin.count(id)||funcs.count(id))fail("関数の重複 "+id);
    string symbol=id.substr(id.rfind('.')+1);
    need("(");vector<string> args;
    if(!eat(")")){
        do{args.push_back(take());}while(eat(","));
        need(")");
    }
    need("->");auto type=take();
    if(args.size()>4)fail("外部関数の引数上限");
    if((type!="i64"&&type!="f64")||any_of(args.begin(),args.end(),[&](auto &x){return x!=type;}))
        fail("外部関数は i64 または f64 に統一してください");
    int key=literal(path);literal(symbol);literal(to_string(args.size()));literal(type);
    int skip=emit(JMP);
    funcs[id]={int(code.size()),int(args.size())};
    emit(FOREIGN,key);emit(RET);patch(skip);eat(";");
}
#include "reach.hpp"
void parse(bool interactive=false){
    collectSignatures();strings.push_back("\n");
    for(size_t j=0;j+1<tokens.size();++j){
        if(tokens[j].s=="global"||tokens[j].s=="nonlocal"){
            auto& dest=tokens[j].s=="global"?globalNames:nonlocalNames;
            size_t at=j+1;
            while(at<tokens.size()&&identifier(tokens[at].s)){
                dest.insert(tokens[at].s);
                if(at+1<tokens.size()&&tokens[at+1].s==",")at+=2;
                else break;
            }
        }
    }
    while(!peek().empty()){
        if(eat("extern")){externalFunction();continue;}
        if(eat("struct")){record();continue;}
        vector<int> decs;
        if(peek()=="@")decs=parseDecorators();
        bool asyncFn=eat("async");
        if(asyncFn)need("fn");
        else if(!eat("fn")){statement();continue;}
        string id=name();if(builtin.count(id)||funcs.count(id))fail("関数の重複 "+id);
        int skip=emit(JMP),saved=slots;slots=0;inFn=true;
        auto savedTypes=move(annotations);annotations.clear();auto savedConst=move(constants);constants.clear();
        auto outer=move(scopes);scopes={{}};
        auto savedCleanups=move(cleanups);cleanups.clear();
        fnGlobals.emplace_back();fnNonlocals.emplace_back();fnNonlocalBind.emplace_back();
        fnCleanupBase.push_back(0);
        if(!decs.empty()){decoratedNames.insert(id);fnGlobals.back().insert(id);}
        vector<string> paramNames;
        need("(");
        if(!eat(")")){do{eat("*");string pname=name();paramNames.push_back(pname);declare(pname);if(eat(":"))annotations[slots-1]=typeSpec();if(eat("=")){eat("-");take();}}while(eat(","));need(")");}
        returnSpec=eat("->")?typeSpec():"";
        funcs[id]={int(code.size()),slots,asyncFn};
        for(int i=slots-1;i>=0;i--){checkSlot(i);emit(SET,i);}
        for(auto& pname:paramNames)if(nonlocalNames.count(pname)){
            int k=lookup(pname);emit(GET,k);emit(MAKE_CELL);emit(SET,k);
        }
        bool isGen=false;genFlags.push_back(&isGen);
        if(eat("=>")){expr();eat(";");}else{block();emit(NIL);}
        genFlags.pop_back();
        if(asyncFn&&isGen)fail("asyncとyieldは併用できません");
        funcs[id].generator=isGen;
        if(!returnSpec.empty())emit(CHECK_SPEC,literal(returnSpec));
        emit(RET);patch(skip);
        annotations=move(savedTypes);constants=move(savedConst);
        scopes=move(outer);slots=saved;inFn=false;returnSpec="";
        cleanups=move(savedCleanups);
        fnGlobals.pop_back();fnNonlocals.pop_back();fnNonlocalBind.pop_back();fnCleanupBase.pop_back();
        if(!decs.empty()){
            if(scopes.back().count(id))fail("変数の重複 "+id);
            declare(id);int slot=lookup(id);
            emitFuncClosure(id);emit(SET,slot);
            applyDecorators(decs,slot);
            emit(GET,slot);emit(GLOBAL_SET,literal(id));
        }
    }
    emit(END);
    for(auto f:fixes){
        auto &ins=code[f.pc];
        if(!funcs.count(f.id))fail("未定義の関数 "+f.id,ins.n);
        if(funcs[f.id].argc!=f.argc)fail("引数の数が違います "+f.id,ins.n);
        ins.a=funcs[f.id].addr;
        if(funcs[f.id].async){ins.op=LAUNCH;ins.a=(ins.a<<16)|f.argc;}
        else if(funcs[f.id].generator){ins.op=GEN_CALL;ins.a=(ins.a<<16)|f.argc;}
    }
    if(interactive)return;
    removeDead();
    for(auto ins:code)if(ins.op>=LAUNCH){taskMode=dynamicMode=true;break;}
}
// Fuse adjacent loads, arithmetic and optional store/branch within a basic block.
struct Fusion { Op op; int left; bool immediate; I right,target; int type,next; };
vector<Fusion> fused;
I compute(Op op,I x,I y,int n){
    if((op==DIV||op==MOD)&&(!y||(x==INT64_MIN&&y==-1)))fail("除算エラー",n);
    switch(op){
        case ADD:return I(uint64_t(x)+y);
        case SUB:return I(uint64_t(x)-y);
        case MUL:return I(uint64_t(x)*y);
        case DIV:return x/y;
        case MOD:return x%y;
        case EQ:return x==y;
        case NE:return x!=y;
        case LT:return x<y;
        case LE:return x<=y;
        case GT:return x>y;
        case GE:return x>=y;
        default:abort();
    }
}
void optimize(){
    vector<bool> label(code.size());
    for(auto [op,a,n]:code)if(op==JMP||op==JZ||op==CALL)label[a]=true;
    for(int i=0;i+3<int(code.size());++i){
        auto &x=code[i];auto y=code[i+1],op=code[i+2],end=code[i+3];
        if(x.op!=GET||(y.op!=GET&&y.op!=NUM)||op.op<ADD||op.op>GE||label[i+1]||label[i+2])continue;
        int type=label[i+3]?2:end.op==SET?0:end.op==JZ?1:2;
        int next=i+(type==2?3:4);
        fused.push_back({op.op,int(x.a),y.op==NUM,y.a,end.a,type,next});
        x={FAST,I(fused.size()-1),op.n};i=next-1;
    }
}

#include "simplify.hpp"
static I st[65536];
static int backpc[1025];
// Straight-line arithmetic and loops without calls use virtual registers.
// First lower the whole program. Fall back before execution on unsupported IR.
struct RegOp { Op op; int dst,x,y,n; };
#include "jit.hpp"
bool runRegisters(){
    vector<RegOp> body;
    vector<int> pc(code.size()),stack;
    body.reserve(code.size());stack.reserve(16);
    vector<I> values(512);
    auto pop=[&](){int k=stack.back();stack.pop_back();return k;};
    int temp=256;
    for(int i=0;i<int(code.size());++i){
        pc[i]=body.size();
        auto [op,a,n]=code[i];
        if(stack.size()>=65536)return false;
        if(op==GET){stack.push_back(a);continue;}
        if(op==NUM){stack.push_back(values.size());values.push_back(a);continue;}
        if(op>=ADD&&op<=GE){
            int y=pop(),x=pop();
            // Evaluate constant subexpressions unless doing so could raise
            // an error on a branch which is never taken.
            if(x>=512&&y>=512&&((op!=DIV&&op!=MOD)||
               (values[y]!=0&&!(values[x]==INT64_MIN&&values[y]==-1)))){
                I folded=compute(op,values[x],values[y],n);
                stack.push_back(values.size());values.push_back(folded);continue;
            }
            if(temp>=512)return false;
            int dst=temp++;
            if(code[i+1].op==SET){
                dst=code[++i].a;
            }else stack.push_back(dst);
            body.push_back({op,dst,x,y,n});
        }else if(op==SET||op==JZ||op==PRINT){
            body.push_back({op,int(a),pop(),0,n});
        }else if(op==JMP||op==END||op==TXT)body.push_back({op,int(a),0,0,n});
        else return false;
        if(stack.empty())temp=256;
    }
    for(auto &b:body)if(b.op==JMP||b.op==JZ)b.dst=pc[b.dst];
    vector<unsigned char> heat(body.size());
    auto *v=values.data();
    auto *base=body.data(),*ip=base;
    for(;;){
        auto [op,d,x,y,n]=*ip++;
        switch(op){
            case SET:v[d]=v[x];break;
            case JZ:if(!v[x])ip=base+d;break;
            case JMP:{
                int end=int(ip-base)-1;
                if(enableJit&&d<end&&heat[end]<128&&++heat[end]==128&&tryLoop(body,d,end,values))break;
                ip=base+d;break;
            }
            case PRINT:cout<<v[x];break;
            case TXT:cout<<strings[d];break;
            case END:return true;
            case ADD:v[d]=I(uint64_t(v[x])+v[y]);break;
            case SUB:v[d]=I(uint64_t(v[x])-v[y]);break;
            case MUL:v[d]=I(uint64_t(v[x])*v[y]);break;
            case DIV:case MOD:
                if(!v[y]||(v[x]==INT64_MIN&&v[y]==-1))fail("除算エラー",n);
                v[d]=op==DIV?v[x]/v[y]:v[x]%v[y];break;
            case LT:v[d]=v[x]<v[y];break;
            case LE:v[d]=v[x]<=v[y];break;
            case GT:v[d]=v[x]>v[y];break;
            case GE:v[d]=v[x]>=v[y];break;
            case EQ:v[d]=v[x]==v[y];break;
            case NE:v[d]=v[x]!=v[y];break;
            default:abort();
        }
    }
}

void run(){
    if(funcs.empty()&&runRegisters())return;
    int width=1;
    for(auto &op:code)if(op.op==GET||op.op==SET)width=max(width,int(op.a)+1);
    vector<I> locals(width);
    I *frame=locals.data();
    optimize();
    int pc=0,d=0,p=0;
    for(;;){
        auto [op,a,n]=code[pc++];
        if((op==NUM||op==GET)&&p>=65536)fail("スタック上限",n);
        switch(op){
            case FAST:{
                if(p>65534)fail("スタック上限",n);
                const auto &f=fused[a];auto *v=frame;
                I x=v[f.left],y=f.immediate?f.right:v[f.right];
                I result=compute(f.op,x,y,n);
                if(f.type==0)v[f.target]=result;
                else if(f.type==1){if(!result){pc=f.target;break;}}
                else st[p++]=result;
                pc=f.next;break;
            }
            case NUM:st[p++]=a;break;
            case GET:st[p++]=frame[a];break;
            case SET:frame[a]=st[--p];break;
            case JZ:if(!st[--p])pc=a;break;
            case JMP:pc=a;break;
            case CALL:if(d==1024)fail("呼び出し上限",n);backpc[++d]=pc;
                if(int(locals.size())<(d+1)*width)locals.resize((d+1)*width);
                frame=locals.data()+d*width;pc=a;break;
            case RET:pc=backpc[d--];frame=locals.data()+d*width;break;
            case PRINT:cout<<st[--p];break;
            case TXT:cout<<strings[a];break;
            case END:return;
            default:{
                auto y=st[--p];auto &x=st[p-1];
                if((op==DIV||op==MOD)&&(!y||(x==INT64_MIN&&y==-1)))fail("除算エラー",n);
                switch(op){
                    case ADD:x=I(uint64_t(x)+y);break;
                    case SUB:x=I(uint64_t(x)-y);break;
                    case MUL:x=I(uint64_t(x)*y);break;
                    case DIV:x/=y;break;
                    case MOD:x%=y;break;
                    case EQ:x=x==y;break;
                    case NE:x=x!=y;break;
                    case LT:x=x<y;break;
                    case LE:x=x<=y;break;
                    case GT:x=x>y;break;
                    case GE:x=x>=y;break;
                    default:abort();
                }
            }
        }
    }
}
// Lower instructions to C labels. Only return addresses need dynamic dispatch.
void generate(ostream &o){
    o<<R"(#include <stdio.h>
#include <stdint.h>
typedef int64_t I;
static I v[1025][256],s[65536];
static int r[1025];
int main(void){
int d=0,p=0;
)";
    const char *sign[]={"+","-","*","/","%","==","!=","<","<=",">",">="};
    vector<int> returns;
    for(size_t i=0;i<code.size();i++){
        auto [op,a,n]=code[i];
        o<<"L"<<i<<": ";
        if(op==NUM||op==GET)o<<"if(p>=65536){fprintf(stderr,\""<<n<<"行目: スタック上限\\n\");return 1;}";
        switch(op){
            case NUM:o<<"s[p++]="<<a<<"LL;";break;
            case GET:o<<"s[p++]=v[d]["<<a<<"];";break;
            case SET:o<<"v[d]["<<a<<"]=s[--p];";break;
            case JZ:o<<"if(!s[--p])goto L"<<a<<";";break;
            case JMP:o<<"goto L"<<a<<";";break;
            case CALL:
                o<<"if(d==1024){fprintf(stderr,\""<<n<<"行目: 呼び出し上限\\n\");return 1;}r[++d]="<<i+1<<";goto L"<<a<<";";
                returns.push_back(i+1);break;
            case RET:o<<"goto ret;";break;
            case PRINT:o<<"printf(\"%lld\",(long long)s[--p]);";break;
            case TXT:
                o<<"fputs(\"";
                for(unsigned char c:strings[a])o<<"\\x"<<hex<<int(c)<<dec;
                o<<"\",stdout);";break;
            case END:o<<"return 0;";break;
            default:
                if(op==DIV||op==MOD)o<<"if(!s[p-1]||(s[p-2]==INT64_MIN&&s[p-1]==-1)){fprintf(stderr,\""<<n<<"行目: 除算エラー\\n\");return 1;}";
                o<<"--p;s[p-1]=(I)("<<(op<=MUL?"(uint64_t)":"")<<"s[p-1]"<<sign[op-ADD]<<"s[p]);";
        }
        o<<"\n";
    }
    o<<"ret:switch(r[d--]){";
    for(int i:returns)o<<"case "<<i<<":goto L"<<i<<";";
    o<<"default:return 1;}}\n";
}
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC push_options
#pragma GCC optimize("O3")
#endif
void runDynamic(){
    Runtime r;
    vector<size_t> ret;
    size_t pc=0;
    try{
        for(;;){
            auto [op,a,n]=code[pc++];r.line=n;
            // A repeat counter stays an integer. Skip the intermediate stack values
            // only after checking the runtime type and the complete instruction shape.
            if(op==GET&&pc+2<code.size()&&code[pc].op==NUM&&r.local(a).is<I>()){
                auto rhs=code[pc].a;auto calc=code[pc+1].op;auto end=code[pc+2];
                I x=r.local(a).as<I>();
                if(calc==GT&&end.op==JZ){pc=x>rhs?pc+3:size_t(end.a);continue;}
                if((calc==SUB||calc==ADD)&&end.op==SET&&end.a==a){
                    r.local(a)=I(calc==SUB?uint64_t(x)-rhs:uint64_t(x)+rhs);
                    pc+=3;continue;
                }
            }
            // Literal append can reuse a unique string buffer. No statement
            // boundary exists inside this four-instruction expression.
            if(op==GET&&pc+2<code.size()&&(code[pc].op==STR||code[pc].op==GET)&&code[pc+1].op==ADD&&
               code[pc+2].op==SET&&code[pc+2].a==a&&r.local(a).is<string>()){
                auto rhs=code[pc].a;
                if(code[pc].op==STR){r.local(a).edit<string>()+=strings[rhs];pc+=3;continue;}
                if(r.local(rhs).is<string>()){
                    auto &dst=r.local(a).edit<string>();
                    dst+=r.local(rhs).as<string>();pc+=3;continue;
                }
            }
            switch(op){
                case END:return;
                case JZ:if(!r.pop().truth())pc=a;break;
                case JMP:pc=a;break;
                case CALL:r.enter(n);ret.push_back(pc);pc=a;break;
                case RET:r.leave();pc=ret.back();ret.pop_back();break;
                default:r.step(op,a,n,strings);
            }
        }
    }catch(exception &e){fail(e.what(),r.line);}
}
#if defined(__GNUC__) && !defined(__clang__)
#pragma GCC pop_options
#endif
void generateDynamic(ostream &o){
    o<<embedded;if(taskMode)o<<taskSource;
    o<<"\nint main(){Runtime r;vector<int> ret;vector<string> pool={";
    for(auto &s:strings){
        o<<"\"";
        for(unsigned char c:s)o<<"\\x"<<hex<<int(c)<<dec;
        o<<"\",";
    }
    o<<"};try{\n";
    vector<int> returns;
    for(size_t i=0;i<code.size();++i){
        auto [op,a,n]=code[i];
        o<<"L"<<i<<": ";
        switch(op){
            case TRUTH:o<<"r.s.emplace_back(r.pop().truth());";break;
            case PROP:o<<"{r.line="<<n<<";List args("<<(a&255)<<");for(size_t k=args.size();k;)args[--k]=r.pop();auto val=r.pop();r.s.push_back(property(val,pool["<<(a>>10)<<"],args,"<<bool(a&256)<<","<<bool(a&512)<<"));}";break;
            case JZ:o<<"r.line="<<n<<";if(!r.pop().truth())goto L"<<a<<";";break;
            case JMP:o<<"goto L"<<a<<";";break;
            case CALL:o<<"r.enter("<<n<<");ret.push_back("<<i+1<<");goto L"<<a<<";";returns.push_back(i+1);break;
            case RET:o<<"r.leave();goto resume;";break;
            case END:o<<"return 0;";break;
            default:o<<"r.step(Op("<<int(op)<<"),"<<a<<"LL,"<<n<<",pool);";
        }
        o<<"\n";
    }
    o<<"resume:switch(ret.back()){";
    for(int i:returns)o<<"case "<<i<<":ret.pop_back();goto L"<<i<<";";
    o<<R"(default:return 1;}}catch(exception &e){cerr<<r.line<<"行目: "<<e.what()<<"\n";return 1;}})";
}

void generateTasks(ostream &o){
    o<<embedded<<taskSource<<"\nint main(){const vector<string> pool={";
    for(auto &s:strings){
        o<<"\"";
        for(unsigned char c:s)o<<"\\x"<<hex<<int(c)<<dec;
        o<<"\",";
    }
    o<<"};const vector<Ins> ops={";
    for(auto [op,a,n]:code)o<<"{Op("<<int(op)<<"),"<<a<<"LL,"<<n<<"},\n";
    o<<R"(};try{TaskProgram(ops,pool).execute();}catch(const exception &e){cerr<<e.what()<<"\n";return 1;}})";
}
bool cacheBuild=true,smallBuild=false;
[[gnu::cold]] void build(fs::path out){
    auto dir=fs::absolute(out).parent_path();
    string tmp=(dir/".nexa-XXXXXX").string();
    if(!mkdtemp(tmp.data()))throw runtime_error("出力先に書き込めません");
    struct Cleanup {string path;~Cleanup(){error_code ec;fs::remove_all(path,ec);}} cleanup{tmp};
    string src=tmp+"/main.c",bin=tmp+"/app";
    ofstream file(src);if(taskMode&&any_of(code.begin(),code.end(),[](Ins ins){return ins.op>=LAUNCH&&ins.op!=PROP&&ins.op!=TRUTH;}))generateTasks(file);else if(dynamicMode)generateDynamic(file);else generate(file);file.close();
    if(!file)throw runtime_error("C出力失敗");
    auto pid=fork();
    if(pid==0){
        auto helper=home/"tools/build_cache.py";
        if(cacheBuild&&fs::is_regular_file(helper))
            execlp("python3","python3","-I",helper.c_str(),src.c_str(),bin.c_str(),dynamicMode?"cpp":"c",smallBuild?"size":"release",(char*)nullptr);
        if(dynamicMode)execlp("c++","c++","-x","c++","-std=c++17",smallBuild?"-Os":"-O3",src.c_str(),"-pthread","-ldl","-o",bin.c_str(),(char*)nullptr);
        else execlp("cc","cc","-std=c11",smallBuild?"-Os":"-O3",src.c_str(),"-o",bin.c_str(),(char*)nullptr);
        _exit(127);
    }
    int status;
    if(pid<0||waitpid(pid,&status,0)<0||status)throw runtime_error("ビルド失敗。cc を確認してください");
    fs::create_hard_link(bin,out);
}
#include "console.hpp"
int main(int argc,char** argv){
    try{
#ifdef __APPLE__
        uint32_t size=0;_NSGetExecutablePath(nullptr,&size);vector<char> pathbuf(size);
        if(_NSGetExecutablePath(pathbuf.data(),&size))throw runtime_error("実行パスを取得できません");
        home=fs::canonical(pathbuf.data()).parent_path();
#else
        home=fs::canonical("/proc/self/exe").parent_path();
#endif
        if(argc==2&&string(argv[1])=="repl")return console();
        if(argc>1&&string(argv[1])=="lsp"){
            auto script=(home/"tools/lsp.py").string();
            execlp("python3","python3","-I",script.c_str(),(char*)nullptr);
            throw runtime_error("LSPを起動できません（python3とtools/lsp.pyを確認）");
        }
        static const set<string> commands={"test","fmt","new","extras","init","install","add","remove","update","list","tree","verify","search","restore","--help","help"};
        if(argc>1&&commands.count(argv[1])){
            project=string(argv[1])=="init"?fs::current_path():rootFor(fs::current_path());
            return manager(vector<string>(argv+1,argv+argc));
        }
        bool native=argc>1&&string(argv[1])=="build";
        bool check=argc>1&&string(argv[1])=="check";
        int i=check||native||(argc>1&&string(argv[1])=="run")?2:1;
        if(argc==2&&string(argv[1])=="--version"){cout<<"NEXA 1.0.0-rc.1\n";return 0;}
        if(argc<=i&&i==1){cerr<<"nexa [run|check] file.nx | nexa build file.nx [-o app] [--release]\n";return 2;}
        string path=i>=2&&(i>=argc||argv[i][0]=='-')?"main.nx":argv[i++],out=fs::path(path).stem().string();
        while(i<argc){
            string a=argv[i++];
            if(native&&a=="--size"){smallBuild=true;continue;}
            if(native&&a=="--no-cache"){cacheBuild=false;continue;}
            if(a=="--frozen"){frozen=true;continue;}
            if(a=="--no-install"){noInstall=true;continue;}
            if(a=="-I"&&i<argc){libraryPaths.emplace_back(argv[i++]);continue;}
            if(!native&&a=="--no-jit"){enableJit=false;continue;}
            if(!native&&a=="--trace-jit"){traceJit=true;continue;}
            if(native&&a=="-o"&&i<argc)out=argv[i++];
            else if(!native||a!="--release")throw runtime_error("無効な引数 "+a);
        }
        libraryPaths.emplace_back(fs::absolute(path).parent_path()/"libs");
        project=rootFor(fs::absolute(path).parent_path());
        sourceFile=path;loadSource(path);
        if(any_of(tokens.begin(),tokens.end(),[](auto &t){return t.s=="class";}))lowerClasses();
        tokens.push_back({"",line});parse();
        if(check){
            if(!typeErrors.empty()){
                for(auto& e:typeErrors)cerr<<e<<"\n";
                return 1;
            }
            cout<<"OK\n";return 0;
        }
        vector<Token>().swap(tokens);vector<Fix>().swap(fixes);
        if(!dynamicMode){
            // Integer-only code satisfies every i64 check by construction.
            vector<int> dst(code.size());
            int k=0;
            for(size_t j=0;j<code.size();++j){
                dst[j]=k;
                if(code[j].op!=CHECK)code[k++]=code[j];
            }
            code.resize(k);
            for(auto& entry:funcs)entry.second.addr=dst.at(entry.second.addr);
            for(auto &ins:code)if(ins.op==JMP||ins.op==JZ||ins.op==CALL)ins.a=dst[ins.a];
        }
        if(!dynamicMode&&!funcs.empty())simplify();
        if(native)build(out);
        else if(taskMode)TaskProgram(code,strings).execute();
        else if(dynamicMode)runDynamic();
        else run();
    }catch(exception &e){cerr<<e.what()<<"\n";return 1;}
}
