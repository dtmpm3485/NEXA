#pragma once
fs::path home,project;
bool frozen=false,noInstall=false;
int manager(const vector<string>& args){
    vector<string> cmd={"python3","-I",(home/"tools/npmgr.py").string(),project.string()};
    cmd.insert(cmd.end(),args.begin(),args.end());
    vector<char*> argv;
    for(auto& a:cmd)argv.push_back(a.data());
    argv.push_back(nullptr);
    pid_t p=fork();if(p<0)throw runtime_error("fork failed");
    if(!p){execvp(argv[0],argv.data());_exit(127);}
    int result;
    while(waitpid(p,&result,0)<0)if(errno!=EINTR)return 1;
    return WIFEXITED(result)?WEXITSTATUS(result):1;
}
fs::path rootFor(fs::path dir){
    for(auto p=dir;;p=p.parent_path()){
        if(fs::is_regular_file(p/"nexa.json"))return p;
        if(p==p.root_path())return dir;
    }
}
