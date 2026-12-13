/* Tallymint launcher for x64 Windows. Open the sibling HTML file in the default browser. */
typedef unsigned short W;
typedef unsigned long long U;
extern unsigned int GetModuleFileNameW(void *, W *, unsigned int);
extern unsigned int GetFileAttributesW(const W *);
extern void ExitProcess(unsigned int);
extern U ShellExecuteW(void *,const W *,const W *,const W *,const W *,int);
extern int MessageBoxW(void *,const W *,const W *,unsigned int);
static W path[32768]={0};
void start(void) {
    unsigned int n=GetModuleFileNameW(0,path,32768), j=0;
    const W *name=L"Tallymint.html";
    if(!n || n>=32750) goto fail;
    while(n && path[n-1]!='\\') --n;
    if(!n) goto fail;
    do {path[n+j]=name[j];} while(name[j++]);
    if(GetFileAttributesW(path)==0xffffffff) goto fail;
    if(ShellExecuteW(0,L"open",path,0,0,1)>32) ExitProcess(0);
fail:
    MessageBoxW(0,L"Keep Tallymint.html next to Tallymint.exe. You can also open the HTML file in your browser.",L"Tallymint",48);
    ExitProcess(1);
}
