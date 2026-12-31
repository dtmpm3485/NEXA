#define _DEFAULT_SOURCE
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>
#include <time.h>
#include <stdio.h>
static double now(void){
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC,&ts);
    return ts.tv_sec*1000.0+ts.tv_nsec/1e6;
}
int main(int argc,char **argv){
    if(argc<2)return 2;
    double start=now();
    pid_t p=fork();
    if(p<0)return 2;
    if(p==0){execv(argv[1],argv+1);_exit(127);}
    int status;
    struct rusage usage;
    if(wait4(p,&status,0,&usage)<0||!WIFEXITED(status)||WEXITSTATUS(status))return 1;
    fprintf(stderr,"%.6f %ld\n",now()-start,usage.ru_maxrss);
    return 0;
}
