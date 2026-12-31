// Replace functions of the form fn f(a,b){return a OP b} with one operation.
// If other functions remain, keep their original control flow intact.
void simplify(){
    map<int,Ins> simple;
    for(int i=0;i+6<int(code.size());++i){
        if(code[i].op!=JMP||code[i].a!=i+7)continue;
        auto *f=&code[i+1];
        if(f[0].op==SET&&f[0].a==1&&f[1].op==SET&&f[1].a==0&&
           f[2].op==GET&&f[2].a==0&&f[3].op==GET&&f[3].a==1&&
           f[4].op>=ADD&&f[4].op<=GE&&f[5].op==RET)
            simple[i+1]=f[4];
    }
    if(simple.empty())return;
    if(simple.size()!=funcs.size()){
        for(auto& ins:code)if(ins.op==CALL&&simple.count(ins.a))ins=simple.at(ins.a);
        removeDead();return;
    }
    vector<int> dest(code.size());
    vector<Ins> out;out.reserve(code.size());
    for(int i=0;i<int(code.size());++i){
        dest[i]=out.size();
        if(simple.count(i+1)){i+=6;continue;}
        auto ins=code[i];
        if(ins.op==CALL)ins=simple.at(ins.a);
        out.push_back(ins);
    }
    for(auto &ins:out)if(ins.op==JZ||ins.op==JMP)ins.a=dest[ins.a];
    code.swap(out);funcs.clear();
}
