#pragma once
bool enableJit=true,traceJit=false;
#if defined(__x86_64__) && defined(__linux__) && !defined(__ILP32__)
#include <sys/mman.h>
// Linux SysV ABI: rdi points at the fixed-size register file. Compile only
// single-exit integer loops without calls or side effects outside the file.
bool tryLoop(const vector<RegOp>& body,int start,int end,vector<I>& values){
    if(end-start>128||values.size()>1000000)return false;
    using Byte=unsigned char;
    vector<Byte> bytes;
    bytes.reserve(24*(end-start)+16);
    auto emitBytes=[&](initializer_list<Byte> b){bytes.insert(bytes.end(),b);};
    auto word=[&](uint32_t x){for(int i=0;i<4;++i)bytes.push_back(Byte(x>>(8*i)));};
    auto load=[&](int x){emitBytes({0x48,0x8b,0x87});word(8*x);};
    auto store=[&](int d){emitBytes({0x48,0x89,0x87});word(8*d);};
    emitBytes({0xf3,0x0f,0x1e,0xfa}); // endbr64
    bool exitSeen=false;int last=-1;
    for(int i=start;i<end;++i){
        auto [op,d,x,y,n]=body[i];
        if(size_t(x)>=values.size()||size_t(y)>=values.size())return false;
        if(x!=last)load(x);
        if(op==JZ){
            if(exitSeen||d!=end+1)return false;
            emitBytes({0x48,0x85,0xc0,0x75,0x01,0xc3});
            exitSeen=true;last=x;continue;
        }
        if(d<0||d>=512)return false;
        if((op==ADD||op==SUB)&&y>=512&&values[y]>=-128&&values[y]<=127){
            emitBytes({0x48,0x83,Byte(op==ADD?0xc0:0xe8),Byte(values[y])});
            store(d);last=d;continue;
        }
        last=d;
        switch(op){
            case SET:break;
            case ADD:emitBytes({0x48,0x03,0x87});word(8*y);break;
            case SUB:emitBytes({0x48,0x2b,0x87});word(8*y);break;
            case MUL:emitBytes({0x48,0x0f,0xaf,0x87});word(8*y);break;
            case MOD:case DIV:
                if(y<512||values[y]==0||values[y]==-1)return false;
                emitBytes({0x48,0x99,0x48,0xf7,0xbf});word(8*y);
                if(op==MOD)emitBytes({0x48,0x89,0xd0});
                break;
            case EQ:case NE:case LT:case LE:case GT:case GE:{
                static constexpr Byte condition[]={0x94,0x95,0x9c,0x9e,0x9f,0x9d};
                emitBytes({0x48,0x3b,0x87});word(8*y);
                emitBytes({0x0f,condition[op-EQ],0xc0,0x48,0x0f,0xb6,0xc0});
                break;
            }
            default:return false;
        }
        store(d);
    }
    if(!exitSeen)return false;
    bytes.push_back(0xe9);word(uint32_t(-int(bytes.size()+4)));
    void *page=mmap(nullptr,bytes.size(),PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    if(page==MAP_FAILED)return false;
    copy(bytes.begin(),bytes.end(),static_cast<Byte*>(page));
    if(mprotect(page,bytes.size(),PROT_READ|PROT_EXEC)!=0){munmap(page,bytes.size());return false;}
    if(traceJit)cerr<<"JIT loop "<<start<<".."<<end<<" ("<<bytes.size()<<" bytes)\n";
    reinterpret_cast<void(*)(I*)>(page)(values.data());
    munmap(page,bytes.size());
    return true;
}
#else
bool tryLoop(const vector<RegOp>&,int,int,vector<I>&){return false;}
#endif
