#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <commdlg.h>
#include <stdio.h>
#include <wchar.h>

/* Win32 desktop isolation. Explorer and other ordinary windows stay on the
   original desktop. This is NOT a security boundary or process allowlist. */
int WINAPI wWinMain(HINSTANCE inst,HINSTANCE prev,PWSTR args,int show){
    (void)inst;(void)prev;(void)args;(void)show;
    HDESK original=GetThreadDesktop(GetCurrentThreadId());
    if(!original){MessageBoxW(NULL,L"Não foi possível obter o desktop atual.",L"Focus Player",MB_ICONERROR);return 1;}

    WCHAR path[MAX_PATH],file[MAX_PATH]=L"";
    DWORD n=GetModuleFileNameW(NULL,path,MAX_PATH);
    if(!n||n>=MAX_PATH){MessageBoxW(NULL,L"Caminho do launcher muito longo.",L"Focus Player",MB_ICONERROR);return 1;}
    WCHAR *slash=wcsrchr(path,L'\\');if(!slash)return 1;
    *(slash+1)=0;
    if(wcslen(path)+wcslen(L"FocusPlayer.exe")>=MAX_PATH)return 1;
    wcscat(path,L"FocusPlayer.exe");
    DWORD attr=GetFileAttributesW(path);
    if(attr==INVALID_FILE_ATTRIBUTES||(attr&FILE_ATTRIBUTE_DIRECTORY)){
        MessageBoxW(NULL,L"FocusPlayer.exe deve estar na mesma pasta do FocusPlayer-Foco.exe.",L"Focus Player",MB_ICONERROR);return 1;
    }

    /* Choose the media on the ORIGINAL desktop, before entering the
       distraction-reduced desktop. No file browser is opened there. */
    OPENFILENAMEW picker={0};
    picker.lStructSize=sizeof(picker);picker.lpstrFile=file;picker.nMaxFile=MAX_PATH;
    picker.lpstrTitle=L"Escolha o vídeo antes de iniciar o ambiente de foco";
    picker.lpstrFilter=L"Vídeos\0*.mp4;*.mkv;*.avi;*.mov;*.webm;*.wmv;*.ts;*.m4v\0Todos os arquivos\0*.*\0";
    picker.Flags=OFN_FILEMUSTEXIST|OFN_PATHMUSTEXIST|OFN_NOCHANGEDIR;
    if(!GetOpenFileNameW(&picker))return 0;

    WCHAR desktop_name[72];
    swprintf(desktop_name,72,L"FocusPlayer_%lu_%llu",
             (unsigned long)GetCurrentProcessId(),(unsigned long long)GetTickCount64());
    HDESK isolated=CreateDesktopW(desktop_name,NULL,NULL,0,GENERIC_ALL,NULL);
    if(!isolated){
        MessageBoxW(NULL,L"Não foi possível criar desktop separado.",L"Focus Player",MB_ICONERROR);
        return 1;
    }
    WCHAR cmd[MAX_PATH*2+80];
    swprintf(cmd,sizeof(cmd)/sizeof(cmd[0]),L"\"%ls\" --focus-file \"%ls\"",path,file);

    STARTUPINFOW si={0};PROCESS_INFORMATION pi={0};
    si.cb=sizeof(si);si.lpDesktop=desktop_name;
    /*
     * A job object limits new child processes created by FocusPlayer.
     * It is not a system-wide application blocker: unrelated Windows
     * processes and shortcuts remain outside this job.
     */
    HANDLE job=CreateJobObjectW(NULL,NULL);
    if(!job){
        CloseDesktop(isolated);
        MessageBoxW(NULL,L"Não foi possível preparar o controle dos processos filhos. O modo dedicado não foi iniciado.",
            L"Focus Player",MB_ICONERROR);
        return 1;
    }
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION lim={0};
    lim.BasicLimitInformation.LimitFlags=
        JOB_OBJECT_LIMIT_ACTIVE_PROCESS|JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
    lim.BasicLimitInformation.ActiveProcessLimit=1;
    if(!SetInformationJobObject(job,JobObjectExtendedLimitInformation,&lim,sizeof(lim))){
        CloseHandle(job);CloseDesktop(isolated);
        MessageBoxW(NULL,L"Não foi possível configurar as restrições locais do player. Nenhuma sessão foi iniciada.",
            L"Focus Player",MB_ICONERROR);
        return 1;
    }
    BOOL launched=CreateProcessW(path,cmd,NULL,NULL,FALSE,CREATE_SUSPENDED,NULL,NULL,&si,&pi);
    if(!launched){
        CloseHandle(job);
        CloseDesktop(isolated);
        MessageBoxW(NULL,L"Não foi possível iniciar FocusPlayer.exe no desktop separado.",L"Focus Player",MB_ICONERROR);
        return 1;
    }
    if(!AssignProcessToJobObject(job,pi.hProcess)){
        /* Fail closed: do not claim even child-process confinement
           when Windows refused to assign the player to our Job Object. */
        TerminateProcess(pi.hProcess,1);
        WaitForSingleObject(pi.hProcess,5000);
        CloseHandle(pi.hThread);CloseHandle(pi.hProcess);
        CloseHandle(job);CloseDesktop(isolated);
        MessageBoxW(NULL,L"Não foi possível vincular o player à restrição de processos filhos. O modo dedicado foi cancelado.",
            L"Focus Player",MB_ICONERROR);
        return 1;
    }
    if(ResumeThread(pi.hThread)==(DWORD)-1){
        TerminateProcess(pi.hProcess,1);
        WaitForSingleObject(pi.hProcess,5000);
        CloseHandle(pi.hThread);CloseHandle(pi.hProcess);
        if(job)CloseHandle(job);
        CloseDesktop(isolated);
        MessageBoxW(NULL,L"Falha ao iniciar o processo do reprodutor.",L"Focus Player",MB_ICONERROR);
        return 1;
    }
    CloseHandle(pi.hThread);
    if(!SwitchDesktop(isolated)){
        TerminateProcess(pi.hProcess,1);WaitForSingleObject(pi.hProcess,5000);
        CloseHandle(pi.hProcess);if(job)CloseHandle(job);CloseDesktop(isolated);
        MessageBoxW(NULL,L"Não foi possível entrar no desktop separado.",L"Focus Player",MB_ICONERROR);
        return 1;
    }
    WaitForSingleObject(pi.hProcess,INFINITE);
    if(!SwitchDesktop(original)){
        /* In case of failure, Ctrl+Alt+Del / sign out remains available. */
        MessageBoxW(NULL,L"Falha ao restaurar desktop. Use Ctrl+Alt+Del e saia da sessão.",L"Focus Player",MB_ICONERROR);
    }
    CloseHandle(pi.hProcess);if(job)CloseHandle(job);CloseDesktop(isolated);
    return 0;
}
