#define _WIN32_WINNT 0x0A00
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

/* Dedicated Win32 desktop: separates the player from Explorer and other
   ordinary windows without modifying the user's shell or registry.
   Secure attention (Ctrl+Alt+Del) and Windows recovery remain available. */
int WINAPI wWinMain(HINSTANCE inst,HINSTANCE prev,PWSTR args,int show){
    (void)inst;(void)prev;(void)args;(void)show;
    HDESK original=GetThreadDesktop(GetCurrentThreadId());
    if(!original){MessageBoxW(NULL,L"Nao foi possivel obter o desktop atual.",L"Focus Player",MB_ICONERROR);return 1;}
    WCHAR path[MAX_PATH],cmd[MAX_PATH+8];
    DWORD n=GetModuleFileNameW(NULL,path,MAX_PATH);
    if(!n||n>=MAX_PATH){MessageBoxW(NULL,L"Caminho do launcher muito longo.",L"Focus Player",MB_ICONERROR);return 1;}
    WCHAR *slash=wcsrchr(path,L'\\');
    if(!slash)return 1;
    *(slash+1)=0;
    if(wcslen(path)+wcslen(L"FocusPlayer.exe")>=MAX_PATH)return 1;
    wcscat(path,L"FocusPlayer.exe");
    DWORD attr=GetFileAttributesW(path);
    if(attr==INVALID_FILE_ATTRIBUTES||(attr&FILE_ATTRIBUTE_DIRECTORY)){
        MessageBoxW(NULL,L"FocusPlayer.exe deve estar na mesma pasta do FocusPlayer-Foco.exe.",L"Focus Player",MB_ICONERROR);return 1;
    }
    HDESK isolated=CreateDesktopW(L"FocusPlayerSession",NULL,NULL,0,GENERIC_ALL,NULL);
    if(!isolated){
        MessageBoxW(NULL,L"Nao foi possivel criar desktop isolado. Verifique se ja existe uma sessao.",L"Focus Player",MB_ICONERROR);
        return 1;
    }
    STARTUPINFOW si={0};PROCESS_INFORMATION pi={0};
    si.cb=sizeof(si);
    si.lpDesktop=L"FocusPlayerSession";
    swprintf(cmd,sizeof(cmd)/sizeof(cmd[0]),L"\"%ls\"",path);
    BOOL launched=CreateProcessW(path,cmd,NULL,NULL,FALSE,0,NULL,NULL,&si,&pi);
    if(!launched){
        CloseDesktop(isolated);
        MessageBoxW(NULL,L"Nao foi possivel iniciar FocusPlayer.exe no desktop isolado.",L"Focus Player",MB_ICONERROR);
        return 1;
    }
    CloseHandle(pi.hThread);
    if(!SwitchDesktop(isolated)){
        TerminateProcess(pi.hProcess,1);
        WaitForSingleObject(pi.hProcess,5000);
        CloseHandle(pi.hProcess);CloseDesktop(isolated);
        MessageBoxW(NULL,L"Nao foi possivel entrar no desktop isolado.",L"Focus Player",MB_ICONERROR);
        return 1;
    }
    /* Only the player is started in this desktop. The parent launcher remains
       on the original desktop and can restore it when the player exits. */
    WaitForSingleObject(pi.hProcess,INFINITE);
    SwitchDesktop(original);
    CloseHandle(pi.hProcess);
    CloseDesktop(isolated);
    return 0;
}
