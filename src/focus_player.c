#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <commdlg.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <wchar.h>
#include <shlobj.h>
#define VLC_API(X) \
 X(const char*,get_version,(void)) \
 X(void*,new,(int,const char* const*)) \
 X(void*,media_new_path,(void*,const char*)) \
 X(void,media_release,(void*)) \
 X(void*,media_player_new_from_media,(void*)) \
 X(void,media_player_set_hwnd,(void*,void*)) \
 X(int,media_player_play,(void*)) \
 X(void,media_player_set_pause,(void*,int)) \
 X(void,media_player_stop,(void*)) \
 X(void,media_player_release,(void*)) \
 X(int,media_player_get_state,(void*)) \
 X(int64_t,media_player_get_time,(void*)) \
 X(void,media_player_set_time,(void*,int64_t)) \
 X(float,media_player_get_rate,(void*)) \
 X(int,media_player_set_rate,(void*,float)) \
 X(int,audio_get_volume,(void*)) \
 X(int,audio_set_volume,(void*,int)) \
 X(void,video_set_key_input,(void*,unsigned)) \
 X(void,video_set_mouse_input,(void*,unsigned))
#define DECL(r,n,a) static r (*v_##n) a;
VLC_API(DECL)
enum { PLAYING=3, ENDED=6, FAILED=7 };
static HMODULE vlc_dll;
static void *vlc, *mp;
static HWND setup,edit,screen,modebox,video_window;
static int mode,paused,interruptions,lost_focus;
static int64_t limit,watched,maxpos,waited;
static ULONGLONG last;
static WCHAR current_file[MAX_PATH];
static ULONGLONG session_start;
static HBRUSH setup_brush;
static HFONT setup_font, title_font;
static int load_vlc(void) {
    WCHAR dir[MAX_PATH],dll[MAX_PATH]; DWORD n=sizeof(dir);
    HMODULE h=0;
    if(GetModuleFileNameW(NULL,dir,MAX_PATH)) {
        WCHAR *slash=wcsrchr(dir,L'\\');
        if(slash) { *(slash+1)=0; swprintf(dll,MAX_PATH,L"%lslibvlc.dll",dir); h=LoadLibraryExW(dll,NULL,LOAD_WITH_ALTERED_SEARCH_PATH); }
    }
    if(!h) {
        n=sizeof(dir);
        if(RegGetValueW(HKEY_LOCAL_MACHINE,L"SOFTWARE\\VideoLAN\\VLC",L"InstallDir",RRF_RT_REG_SZ,NULL,dir,&n)!=ERROR_SUCCESS)
            ExpandEnvironmentStringsW(L"%ProgramW6432%\\VideoLAN\\VLC",dir,MAX_PATH);
        swprintf(dll,MAX_PATH,L"%ls\\libvlc.dll",dir);
        h=LoadLibraryExW(dll,NULL,LOAD_WITH_ALTERED_SEARCH_PATH);
    }
    if(!h)return 0;
    vlc_dll=h;
#define LOAD(r,n,a) if(!(v_##n=(void*)GetProcAddress(h,"libvlc_" #n)))return 0;
    VLC_API(LOAD)
    if(v_get_version()[0]!='3')return 0;
    const char *args[]={"--no-video-title-show"};
    vlc=v_new(1,args); return vlc!=NULL;
}
static void save_settings(void) {
    HKEY k;
    if(RegCreateKeyExW(HKEY_CURRENT_USER,L"Software\\FocusPlayer",0,NULL,0,KEY_SET_VALUE,NULL,&k,NULL)==ERROR_SUCCESS){
        DWORD v=(DWORD)SendMessageW(modebox,CB_GETCURSEL,0,0);
        RegSetValueExW(k,L"Mode",0,REG_DWORD,(const BYTE*)&v,sizeof(v));
        WCHAR mins[32];GetWindowTextW(edit,mins,32);
        RegSetValueExW(k,L"Minutes",0,REG_SZ,(const BYTE*)mins,((DWORD)wcslen(mins)+1)*sizeof(WCHAR));
        RegCloseKey(k);
    }
}
static void load_settings(void){
    HKEY k;DWORD type,cb,value=1;WCHAR mins[32]=L"25";
    if(RegOpenKeyExW(HKEY_CURRENT_USER,L"Software\\FocusPlayer",0,KEY_QUERY_VALUE,&k)==ERROR_SUCCESS){
        cb=sizeof(value);RegQueryValueExW(k,L"Mode",NULL,&type,(BYTE*)&value,&cb);
        cb=sizeof(mins);RegQueryValueExW(k,L"Minutes",NULL,&type,(BYTE*)mins,&cb);
        mins[31]=0;RegCloseKey(k);
    }
    if(value>3)value=1;
    SendMessageW(modebox,CB_SETCURSEL,value,0);SetWindowTextW(edit,mins);
}
static void record_session(const WCHAR *result){
    WCHAR dir[MAX_PATH],path[MAX_PATH];
    if(SHGetFolderPathW(NULL,CSIDL_LOCAL_APPDATA|CSIDL_FLAG_CREATE,NULL,SHGFP_TYPE_CURRENT,dir)!=S_OK)return;
    if(wcslen(dir)>MAX_PATH-40)return;
    swprintf(path,MAX_PATH,L"%ls\\FocusPlayer",dir);
    CreateDirectoryW(path,NULL);
    wcscat(path,L"\\sessions.tsv");
    FILE *f=_wfopen(path,L"a, ccs=UTF-8");
    if(!f)return;
    SYSTEMTIME t;GetLocalTime(&t);
    fwprintf(f,L"%04u-%02u-%02u %02u:%02u:%02u\t%d\t%lld\t%d\t%ls\t%ls\n",
        t.wYear,t.wMonth,t.wDay,t.wHour,t.wMinute,t.wSecond,
        mode,(long long)(watched/1000),interruptions,result,current_file);
    fclose(f);
}
static void finish(const WCHAR *msg){
    record_session(msg);
    if(screen)KillTimer(screen,1);
    SetThreadExecutionState(ES_CONTINUOUS);
    if(mp){v_media_player_stop(mp);v_media_player_release(mp);mp=NULL;}
    if(screen){DestroyWindow(screen);screen=NULL;video_window=NULL;}
    ShowWindow(setup,SW_SHOW);
    WCHAR summary[512];
    swprintf(summary,512,L"%ls\n\nTempo assistido: %lld min %02lld s\nInterrupções: %d",msg,(long long)(watched/60000),(long long)((watched/1000)%60),interruptions);
    MessageBoxW(setup,summary,L"Focus Player",MB_OK|MB_ICONINFORMATION);
}
static void tick(void){
    if(!mp)return;
    ULONGLONG now=GetTickCount64();int64_t dt=(int64_t)(now-last);last=now;
    if(dt>1000)dt=1000;
    int state=v_media_player_get_state(mp);
    if(state==PLAYING){
        watched+=dt;int64_t t=v_media_player_get_time(mp);
        if(t>maxpos)maxpos=t;
    }else if(state!=ENDED&&state!=FAILED&&!paused)waited+=dt;
    if(state==ENDED){finish(L"Vídeo concluído.");return;}
    if(state==FAILED||waited>30000){finish(L"Erro na reprodução ou tempo de espera excedido.");return;}
    if(limit&&watched>=limit){finish(L"Sessão de foco concluída.");return;}
    InvalidateRect(screen,NULL,FALSE);
}
static void key(WPARAM v){
    int64_t t=v_media_player_get_time(mp);float r=v_media_player_get_rate(mp);
    if(v==VK_SPACE){
        int should_pause=v_media_player_get_state(mp)==PLAYING;
        if(should_pause&&mode>=2){
            if(MessageBoxW(screen,mode==3?L"Modo intenso: deseja interromper o foco e pausar?":L"Deseja pausar a sessão?",L"Confirmar pausa",MB_YESNO|MB_ICONQUESTION)!=IDYES)return;
        }
        if(should_pause)interruptions++;
        paused=should_pause;v_media_player_set_pause(mp,should_pause);
    }
    if(v==VK_LEFT)v_media_player_set_time(mp,t>10000?t-10000:0);
    if(v==VK_RIGHT)v_media_player_set_time(mp,mode==0?t+10000:(t+10000<maxpos?t+10000:maxpos));
    if(v==VK_UP)v_audio_set_volume(mp,v_audio_get_volume(mp)+5);
    if(v==VK_DOWN)v_audio_set_volume(mp,v_audio_get_volume(mp)-5);
    if((v==VK_OEM_PLUS||v==VK_ADD)&&r<2)v_media_player_set_rate(mp,r+.25f);
    if((v==VK_OEM_MINUS||v==VK_SUBTRACT)&&r>.5f)v_media_player_set_rate(mp,r-.25f);
}
static LRESULT CALLBACK screen_proc(HWND h,UINT m,WPARAM w,LPARAM l){
    if(m==WM_TIMER){tick();return 0;}
    if(m==WM_ACTIVATEAPP){
        if(!w&&mp){if(!lost_focus){interruptions++;lost_focus=1;}}
        else if(w&&lost_focus){lost_focus=0;if(mode==3)MessageBoxW(h,L"Você retornou ao Focus Player. Continue sua sessão!",L"Retomar foco",MB_OK|MB_ICONINFORMATION);}
        return 0;
    }
    if(m==WM_SIZE&&video_window){
        RECT r;GetClientRect(h,&r);
        MoveWindow(video_window,0,0,r.right,r.bottom>70?r.bottom-70:r.bottom,TRUE);
        return 0;
    }
    if(m==WM_KEYDOWN&&mp){if(w==VK_ESCAPE){if(MessageBoxW(h,L"Encerrar sessão de foco?",L"Focus Player",MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2)==IDYES)finish(L"Sessão encerrada pelo usuário.");}else key(w);return 0;}
    if(m==WM_CLOSE){if(mp&&MessageBoxW(h,L"Encerrar sessão de foco?",L"Focus Player",MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2)==IDYES)finish(L"Sessão encerrada pelo usuário.");return 0;}
    if(m==WM_PAINT){
        PAINTSTRUCT p;HDC dc=BeginPaint(h,&p);WCHAR s[256];RECT rc;
        GetClientRect(h,&rc);RECT bar={0,rc.bottom-70,rc.right,rc.bottom};
        HBRUSH panel=CreateSolidBrush(RGB(15,23,42));FillRect(dc,&bar,panel);DeleteObject(panel);
        RECT track={20,rc.bottom-70,rc.right-20,rc.bottom-65};
        HBRUSH trackbrush=CreateSolidBrush(RGB(55,65,81));FillRect(dc,&track,trackbrush);DeleteObject(trackbrush);
        if(limit>0){RECT progress=track;int pct=(int)(watched*100/limit);if(pct>100)pct=100;
            progress.right=progress.left+MulDiv(progress.right-progress.left,pct,100);
            HBRUSH accent=CreateSolidBrush(RGB(45,212,191));FillRect(dc,&progress,accent);DeleteObject(accent);}
        bar.top+=8;
        SetBkMode(dc,TRANSPARENT);SetTextColor(dc,RGB(230,230,230));
        int64_t left=limit&&watched<limit?(limit-watched)/1000:0;
        swprintf(s,256,L"%ls | %02lld:%02lld restantes | Interrupções: %d | Espaço: pausa | Esc: sair",
            mode==0?L"Normal":mode==1?L"Leve":mode==2?L"Moderado":L"Intenso",
            (long long)(left/60),(long long)(left%60),interruptions);
        DrawTextW(dc,s,-1,&bar,DT_CENTER|DT_VCENTER|DT_SINGLELINE);
        EndPaint(h,&p);return 0;
    }
    return DefWindowProcW(h,m,w,l);
}
static void start(void){
    WCHAR num[16],file[MAX_PATH]=L"";char utf8[MAX_PATH*4];
    GetWindowTextW(edit,num,16);
    if(!num[0]){MessageBoxW(setup,L"Informe a duração.",L"Focus Player",MB_OK);return;}
    for(const WCHAR *p=num;*p;p++)if(*p<L'0'||*p>L'9'){MessageBoxW(setup,L"Use somente números.",L"Focus Player",MB_OK);return;}
    int minutes=_wtoi(num);
    if(minutes<0||minutes>240){MessageBoxW(setup,L"Use de 0 a 240 minutos.",L"Focus Player",MB_OK);return;}
    OPENFILENAMEW o={0};o.lStructSize=sizeof(o);o.hwndOwner=setup;o.lpstrFile=file;o.nMaxFile=MAX_PATH;
    o.lpstrFilter=L"Vídeos\0*.mp4;*.mkv;*.avi;*.mov;*.webm;*.wmv;*.ts;*.m4v\0Todos\0*.*\0";o.Flags=OFN_FILEMUSTEXIST;
    if(!GetOpenFileNameW(&o))return;
    wcsncpy(current_file,file,MAX_PATH-1);current_file[MAX_PATH-1]=0;
    mode=(int)SendMessageW(modebox,CB_GETCURSEL,0,0);
    if(mode<0||mode>3)mode=1;
    save_settings();
    if(!WideCharToMultiByte(CP_UTF8,0,file,-1,utf8,sizeof(utf8),NULL,NULL))return;
    void *media=v_media_new_path(vlc,utf8);if(!media)return;
    mp=v_media_player_new_from_media(media);v_media_release(media);if(!mp)return;
    limit=mode==0?0:minutes*60000LL;watched=maxpos=waited=0;interruptions=paused=lost_focus=0;
    int vx=GetSystemMetrics(SM_XVIRTUALSCREEN),vy=GetSystemMetrics(SM_YVIRTUALSCREEN);
    int vw=GetSystemMetrics(SM_CXVIRTUALSCREEN),vh=GetSystemMetrics(SM_CYVIRTUALSCREEN);
    screen=CreateWindowExW(0,L"FocusScreen",L"Focus Player - Esc para sair",(mode==3?WS_POPUP:WS_OVERLAPPEDWINDOW)|WS_VISIBLE|WS_CLIPCHILDREN,
        vx,vy,vw,vh,NULL,NULL,NULL,NULL);
    if(!screen){v_media_player_release(mp);mp=NULL;return;}
    video_window=CreateWindowExW(0,L"STATIC",L"",WS_CHILD|WS_VISIBLE|WS_DISABLED|SS_BLACKRECT,
        0,0,vw,vh-70,screen,NULL,NULL,NULL);
    ShowWindow(setup,SW_HIDE);SetFocus(screen);
    v_media_player_set_hwnd(mp,video_window);
    v_video_set_key_input(mp,0);v_video_set_mouse_input(mp,0);
    if(v_media_player_play(mp)!=0){finish(L"Não foi possível iniciar a reprodução.");return;}
    last=GetTickCount64();session_start=last;SetTimer(screen,1,250,NULL);
}
static LRESULT CALLBACK setup_proc(HWND h,UINT m,WPARAM w,LPARAM l){
    if(m==WM_COMMAND&&LOWORD(w)==1){start();return 0;}
    if(m==WM_CTLCOLORSTATIC){SetTextColor((HDC)w,RGB(226,232,240));SetBkColor((HDC)w,RGB(15,23,42));return (LRESULT)setup_brush;}
    if(m==WM_ERASEBKGND){RECT rc;GetClientRect(h,&rc);FillRect((HDC)w,&rc,setup_brush);return 1;}
    if(m==WM_DESTROY){PostQuitMessage(0);return 0;}
    return DefWindowProcW(h,m,w,l);
}
int WINAPI wWinMain(HINSTANCE i,HINSTANCE p,PWSTR cmd,int show){
    (void)p;(void)cmd;(void)show;
    SetProcessDPIAware();
    if(!load_vlc()){MessageBoxW(NULL,L"libVLC 3.x x64 não encontrada. Instale o VLC 3.x ou coloque o runtime libVLC junto ao executável.",L"Focus Player",MB_ICONERROR);return 1;}
    setup_brush=CreateSolidBrush(RGB(15,23,42));
    WNDCLASSW c={0};c.lpfnWndProc=setup_proc;c.hInstance=i;c.lpszClassName=L"FocusSetup";
    c.hCursor=LoadCursorW(NULL,IDC_ARROW);c.hbrBackground=setup_brush;RegisterClassW(&c);
    c.lpfnWndProc=screen_proc;c.lpszClassName=L"FocusScreen";c.hbrBackground=(HBRUSH)GetStockObject(BLACK_BRUSH);RegisterClassW(&c);
    HDC dc=GetDC(NULL);int d=GetDeviceCaps(dc,LOGPIXELSX);ReleaseDC(NULL,dc);
#define S(v) MulDiv(v,d,96)
    setup_font=CreateFontW(-S(16),0,0,0,FW_NORMAL,FALSE,FALSE,FALSE,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI");
    title_font=CreateFontW(-S(30),0,0,0,FW_BOLD,FALSE,FALSE,FALSE,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI");
    int ww=S(640),hh=S(445);
    setup=CreateWindowExW(0,L"FocusSetup",L"Focus Player - Concentração",WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU|WS_VISIBLE,
        (GetSystemMetrics(SM_CXSCREEN)-ww)/2,(GetSystemMetrics(SM_CYSCREEN)-hh)/2,ww,hh,NULL,NULL,i,NULL);
    HWND title=CreateWindowExW(0,L"STATIC",L"Focus Player",WS_CHILD|WS_VISIBLE,S(30),S(24),S(550),S(50),setup,NULL,i,NULL);
    HWND subtitle=CreateWindowExW(0,L"STATIC",L"Um vídeo por vez. Concentração sem distrações.",WS_CHILD|WS_VISIBLE,S(32),S(83),S(560),S(28),setup,NULL,i,NULL);
    HWND minlabel=CreateWindowExW(0,L"STATIC",L"DURAÇÃO (MINUTOS)",WS_CHILD|WS_VISIBLE,S(32),S(140),S(195),S(24),setup,NULL,i,NULL);
    edit=CreateWindowExW(WS_EX_CLIENTEDGE,L"EDIT",L"25",WS_CHILD|WS_VISIBLE|ES_NUMBER,S(32),S(170),S(175),S(38),setup,NULL,i,NULL);
    HWND modelabel=CreateWindowExW(0,L"STATIC",L"NÍVEL DE CONCENTRAÇÃO",WS_CHILD|WS_VISIBLE,S(230),S(140),S(370),S(24),setup,NULL,i,NULL);
    modebox=CreateWindowExW(0,L"COMBOBOX",L"",WS_CHILD|WS_VISIBLE|CBS_DROPDOWNLIST|WS_VSCROLL,S(230),S(170),S(360),S(160),setup,NULL,i,NULL);
    SendMessageW(modebox,CB_ADDSTRING,0,(LPARAM)L"Normal - reprodução livre");
    SendMessageW(modebox,CB_ADDSTRING,0,(LPARAM)L"Leve - cronômetro");
    SendMessageW(modebox,CB_ADDSTRING,0,(LPARAM)L"Moderado - confirmar pausas");
    SendMessageW(modebox,CB_ADDSTRING,0,(LPARAM)L"Intenso - tela cheia e lembretes");
    HWND button=CreateWindowExW(0,L"BUTTON",L"ESCOLHER VÍDEO E INICIAR",WS_CHILD|WS_VISIBLE|BS_PUSHBUTTON,S(32),S(247),S(558),S(52),setup,(HMENU)1,i,NULL);
    HWND note=CreateWindowExW(0,L"STATIC",L"0 minutos = até o fim do vídeo. Esc = sair com confirmação.\\nNo Windows Home, outros aplicativos não são bloqueados.",WS_CHILD|WS_VISIBLE,S(32),S(331),S(560),S(55),setup,NULL,i,NULL);
    HWND controls[]={title,subtitle,minlabel,edit,modelabel,modebox,button,note};
    for(int k=0;k<8;k++)SendMessageW(controls[k],WM_SETFONT,(WPARAM)(k==0?title_font:setup_font),TRUE);
    load_settings();
    MSG m;while(GetMessageW(&m,NULL,0,0)>0){TranslateMessage(&m);DispatchMessageW(&m);}
    return 0;
}
