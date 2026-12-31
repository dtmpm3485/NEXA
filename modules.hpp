#pragma once
namespace fs=filesystem;
#include "cli.hpp"
set<pair<string,string>> imported;
set<string> active;
map<string,string> namespaces;
const map<string,string> standard={
 {"std:math",R"(
fn min(a,b){if a<b{return a} return b}
fn max(a,b){if a>b{return a} return b}
fn clamp(x,lo,hi){return min(max(x,lo),hi)}
fn square(x){return x*x}
)"},
 {"std:array",R"(
fn sum(a){let i=0 let total=0 while i<len(a){total=total+a[i] i=i+1} return total}
fn contains(a,x){let i=0 while i<len(a){if a[i]==x{return true} i=i+1} return false}
)"}
};
vector<fs::path> libraryPaths;
set<string> verified;
bool manual(const string& id){
    for(auto &base:libraryPaths)
        if(fs::is_regular_file(base/id/"main.nx")||fs::is_regular_file(base/(id+".nx")))return true;
    return false;
}
void ensurePackages(const vector<Token>& items,const string& path){
    set<string> ids;
    for(size_t i=1;i<items.size();i++){
        auto &s=items[i].s;
        if(items[i-1].s!="import"||s.rfind("\"pkg:",0)!=0)continue;
        string id=s.substr(5,s.size()-6);
        if(!identifier(id))fail("パッケージ名が不正です "+id,items[i].line);
        if(!verified.count(id)&&!manual(id))ids.insert(id);
    }
    if(ids.empty())return;
    bool indirect=path.rfind((project/".nexa"/"packages").string()+"/",0)==0;
    vector<string> args={indirect?"indirect":"auto",noInstall?"verify":frozen?"frozen":"normal"};
    args.insert(args.end(),ids.begin(),ids.end());
    if(manager(args))throw runtime_error("パッケージが見つかりません、または依存関係が不正です "+*ids.begin());
    verified.insert(ids.begin(),ids.end());
}
string resolveModule(fs::path dir,string p){
    if(p.rfind("std:",0)==0){
        if(!standard.count(p))throw runtime_error("標準モジュールがありません "+p);
        return p;
    }
    if(p.rfind("pkg:",0)==0){
        string id=p.substr(4);
        if(!identifier(id))throw runtime_error("パッケージ名が不正です "+id);
        for(auto &base:libraryPaths){
            for(auto &candidate:{base/id/"main.nx",base/(id+".nx")}){
                if(fs::is_regular_file(candidate))return fs::canonical(candidate).string();
            }
        }
        auto path=project/".nexa"/"packages"/id/"main.nx";
        if(!verified.count(id)||!fs::is_regular_file(path))throw runtime_error("パッケージが見つかりません "+id);
        return fs::canonical(path).string();
    }
    return fs::weakly_canonical(dir/p).string();
}
// Aliased imports export functions. Qualify declarations and local calls,
// keeping nested import aliases private to their source file.
void loadSource(string path,int depth=0,string prefix=""){
    if(depth>64)fail("import が深すぎます");
    if(!depth)path=fs::weakly_canonical(path).string();
    if(active.count(path))throw runtime_error("循環 import "+path);
    if(!imported.emplace(path,prefix).second)return;
    active.insert(path);
    auto prev=move(tokens);tokens.clear();line=1;
    if(standard.count(path))lex(standard.at(path));
    else {
        ifstream f(path);
        if(!f)throw runtime_error("読み込み失敗 "+path);
        lex(string(istreambuf_iterator<char>(f),{}));
    }
    auto items=move(tokens);tokens=move(prev);items.pop_back();
    if(!depth&&none_of(items.begin(),items.end(),[](auto &t){return t.s=="import";})){
        tokens=move(items);active.erase(path);return;
    }
    for(size_t j=1;j<items.size();++j){
        if(items[j-1].s!="import"||!identifier(items[j].s))continue;
        auto id=items[j].s;int row=items[j].line;
        items[j].s="\"pkg:"+id+"\"";
        if(j+1==items.size()||items[j+1].s!="as"){
            items.insert(items.begin()+j+1,{{"as",row},{id,row}});j+=2;
        }
    }
    ensurePackages(items,path);
    set<string> local,aliases;
    int level=0;
    for(size_t i=0;i+1<items.size();++i){
        auto &word=items[i].s;
        if(!level&&(word=="fn"||word=="struct"||word=="class"))local.insert(items[i+1].s);
        level+=(word=="{")-(word=="}");
    }
    int braces=0;
    auto at=[&](size_t i)->string{return i<items.size()?items[i].s:"";};
    for(size_t i=0;i<items.size();++i){
        auto &t=items[i];line=t.line;
        if(t.s=="extern"&&i+1<items.size()&&items[i+1].s[0]=='"'){
            auto &q=items[i+1].s;
            q="\""+fs::weakly_canonical(fs::path(path).parent_path()/q.substr(1,q.size()-2)).string()+"\"";
        }
        if(t.s=="import"){
            if(braces)fail("import はトップレベル専用です");
            if(++i>=items.size()||items[i].s[0]!='"')fail("import のパスが必要です");
            string p=items[i].s.substr(1,items[i].s.size()-2);
            string target=resolveModule(fs::path(path).parent_path(),p);
            string sub=prefix;
            if(at(i+1)=="as"){
                string alias=at(i+2);
                if(!identifier(alias))fail("別名が必要です");
                aliases.insert(alias);sub+=alias+".";
                if(namespaces.count(sub)&&namespaces[sub]!=target)fail("別名の重複 "+alias);
                namespaces[sub]=target;i+=2;
            }
            loadSource(target,depth+1,sub);
            if(at(i+1)==";")++i;
            continue;
        }
        if(t.s=="{")++braces;
        if(t.s=="}")--braces;
        if(aliases.count(t.s)&&at(i+1)=="."&&identifier(at(i+2))&&at(i+3)=="("){

            t.s=prefix+t.s+"."+at(i+2);i+=2;
        }else if(!prefix.empty()&&local.count(t.s)&&
                 (tokens.empty()||tokens.back().s!=".")&&(!braces||tokens.empty()||tokens.back().s!="fn")&&
                 (at(i+1)=="("||(!tokens.empty()&&(tokens.back().s=="struct"||tokens.back().s=="class"||tokens.back().s==":")))){
            t.s=prefix+t.s;
        }
        tokens.push_back(move(t));
    }
    active.erase(path);
}
