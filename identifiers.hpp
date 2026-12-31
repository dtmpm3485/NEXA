#pragma once
// NEXA accepts ASCII identifiers plus common Japanese three-byte UTF-8 letters.
// Reject malformed sequences and punctuation rather than consuming arbitrary bytes.
size_t letterWidth(const string& s,size_t i,bool allowDigit=false){
    if(i>=s.size())return 0;
    unsigned char a=s[i];
    if(a<128)return (a=='_'||isalpha(a)||(allowDigit&&isdigit(a)))?1:0;
    if(a<0xe3||a>0xe9||i+2>=s.size())return 0;
    unsigned char b=s[i+1],c=s[i+2];
    if((b&0xc0)!=0x80||(c&0xc0)!=0x80)return 0;
    int u=((a&15)<<12)|((b&63)<<6)|(c&63);
    bool jp=(u>=0x3041&&u<=0x3096)||(u>=0x30a1&&u<=0x30fa)||
        (u>=0x3400&&u<=0x4dbf)||(u>=0x4e00&&u<=0x9fff)||
        u==0x30fc||u==0x3005||u==0x3007||(u>=0x309d&&u<=0x309f)||
        (u>=0x30fd&&u<=0x30ff);
    return jp?3:0;
}
bool identifier(const string& s){
    if(s.empty())return false;
    for(size_t i=0;i<s.size();){
        size_t w=letterWidth(s,i,i!=0);
        if(!w)return false;
        i+=w;
    }
    return true;
}
