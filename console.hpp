#pragma once
// Parse one input unit at a time. Earlier instructions remain addressable by closures.
int console(){
    string input;List state;
    while(true){
        if(isatty(STDIN_FILENO))cout<<"nx> "<<flush;
        if(!getline(cin,input)||input==":quit"||input==":q")return 0;
        if(input.empty())continue;
        auto before=code.size(),poolSize=strings.size();
        auto savedScopes=scopes;auto savedTypes=annotations;auto savedConst=constants;
        auto savedFunctions=funcs;auto savedSignature=signatures;int oldSlots=slots;
        try{
            tokens.clear();posi=0;line=1;fixes.clear();lex(input);
            if(peek().empty())continue;
            static const set<string> statements={"let","const","fn","async","print","say","if","chance","while","repeat","for","try","throw","struct","match","extern"};
            bool statementMode=statements.count(peek());
            for(auto& t:tokens)if(t.s=="="||t.s=="++"||t.s=="--"||t.s=="+="||t.s=="-="||t.s=="*="||t.s=="/="||t.s=="%=")statementMode=true;
            if(!statementMode){tokens.clear();lex("print("+input+")");}
            parse(true);
            TaskProgram(code,strings).execute(before,{},0,&state);
        }catch(const exception &e){
            code.resize(before);strings.resize(poolSize);slots=oldSlots;
            funcs=move(savedFunctions);scopes=move(savedScopes);annotations=move(savedTypes);
            constants=move(savedConst);signatures=move(savedSignature);
            loops.clear();protectedDepth=depth=0;returnSpec="";inFn=false;
            cerr<<e.what()<<"\n";
        }
    }
}
