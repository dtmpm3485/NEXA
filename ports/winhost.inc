struct Host {
    inline static HANDLE input=nullptr,output=nullptr,child=nullptr;
    inline static map<I,Closure> callbacks;
    inline static I nextCallback=1;
    inline static thread_local function<Value(const Closure&,List)> onCallback;
    static recursive_mutex& channelLock(){static recursive_mutex m;return m;}
    ~Host(){}
    void start(const string& path){
        if(child)return;
        SECURITY_ATTRIBUTES sa{sizeof(SECURITY_ATTRIBUTES),nullptr,TRUE};
        HANDLE readPipe=nullptr,writePipe=nullptr;
        if(!CreatePipe(&readPipe,&input,&sa,0))throw runtime_error("pipe creation failed");
        if(!CreatePipe(&output,&writePipe,&sa,0)){CloseHandle(readPipe);throw runtime_error("pipe creation failed");}
        STARTUPINFOW info{};info.cb=sizeof(info);info.dwFlags=STARTF_USESTDHANDLES;
        info.hStdInput=readPipe;info.hStdOutput=writePipe;
        info.hStdError=GetStdHandle(STD_ERROR_HANDLE);
        PROCESS_INFORMATION process{};
        auto cmd=L"python.exe -I \""+filesystem::u8path(path).wstring()+L"\" pipes";
        bool ok=SetHandleInformation(input,HANDLE_FLAG_INHERIT,0)&&SetHandleInformation(output,HANDLE_FLAG_INHERIT,0)&&
            CreateProcessW(nullptr,cmd.data(),nullptr,nullptr,TRUE,0,nullptr,nullptr,&info,&process);
        CloseHandle(readPipe);CloseHandle(writePipe);
        if(!ok)throw runtime_error("Python 3 startup failed");
        child=process.hProcess;CloseHandle(process.hThread);
    }
