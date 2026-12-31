#pragma once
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
