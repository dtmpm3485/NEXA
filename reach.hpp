// Edges with packed operands keep the closure arity/capture or task argument bits.
int edgeBits(Op op){
    switch(op){
        case MAKE_FN:return 18;
        case LAUNCH:case GEN_CALL:return 16;
        case JMP:case JZ:case PROTECT:case SAFE_SKIP:case AND_JUMP:case OR_JUMP:
        case COALESCE:case CALL:return 0;
        default:return -1;
    }
}
void removeDead(){
    if(funcs.empty())return;
    vector<int> dest(code.size(),-1),pending{0};
    while(!pending.empty()){
        int pc=pending.back();pending.pop_back();
        while(dest.at(pc)<0){
            dest[pc]=0;
            auto ins=code[pc++];int shift=edgeBits(ins.op);
            if(shift>=0)pending.push_back(ins.a>>shift);
            if(ins.op==RET||ins.op==END||ins.op==JMP)break;
        }
    }
    int size=0;
    for(int i=0;i<int(code.size());++i)if(dest[i]>=0){
        dest[i]=size;code[size++]=code[i];
    }
    code.resize(size);
    for(auto it=funcs.begin();it!=funcs.end();){
        int addr=dest.at(it->second.addr);
        if(addr<0)it=funcs.erase(it);
        else{it->second.addr=addr;++it;}
    }
    dynamicMode=false;
    for(auto& ins:code){
        int shift=edgeBits(ins.op);
        if(shift>=0)ins.a=(I(dest.at(ins.a>>shift))<<shift)|(ins.a&((I(1)<<shift)-1));
        if(ins.op>END&&(ins.op!=CHECK||ins.a!=0))dynamicMode=true;
    }
}
