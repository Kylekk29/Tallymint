/* Tallymint Windows launcher. Opens the configured hosted HTTPS app. */
typedef unsigned short W;
typedef unsigned long long U;
extern unsigned int GetModuleFileNameW(void *, W *, unsigned int);
extern unsigned int GetPrivateProfileStringW(const W *,const W *,const W *,W *,unsigned int,const W *);
extern void ExitProcess(unsigned int);
extern U ShellExecuteW(void *,const W *,const W *,const W *,const W *,int);
extern int MessageBoxW(void *,const W *,const W *,unsigned int);
static W path[32768]={0},url[2048]={0};
void start(void) {
    unsigned int n=GetModuleFileNameW(0,path,32768),j=0;
    const W *ini=L"Tallymint.ini",*section=L"Tallymint",*key=L"Server",*empty=L"";
    if(!n || n>=32750) goto fail;
    while(n && path[n-1]!='\\') --n;
    if(!n) goto fail;
    do {path[n+j]=ini[j];} while(ini[j++]);
    if(!GetPrivateProfileStringW(section,key,empty,url,2048,path)) goto fail;
    if(url[0]!='h'||url[1]!='t'||url[2]!='t'||url[3]!='p'||url[4]!='s'||url[5]!=':'||url[6]!='/'||url[7]!='/') goto fail;
    if(ShellExecuteW(0,L"open",url,0,0,1)>32) ExitProcess(0);
fail:
    MessageBoxW(0,L"Create Tallymint.ini next to Tallymint.exe and set [Tallymint] Server=https://your-domain.",L"Tallymint Cloud",48);
    ExitProcess(1);
}
