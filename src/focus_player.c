#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <commdlg.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <wchar.h>
#include <shlobj.h>
#include <dwmapi.h>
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
static HWND pause_btn,minus_btn,reset_btn,plus_btn,exit_btn;
static const float speeds[]={0.25f,0.50f,0.75f,1.0f,1.25f,1.5f,1.75f,2.0f,2.5f,3.0f,4.0f};
static int speed_idx=3,needs_speed=0,focus_dedicated=0;
static WCHAR focus_file[MAX_PATH];
enum { ID_PAUSE=101,ID_SLOWER=102,ID_RATE=103,ID_FASTER=104,ID_EXIT=105 };
static int mode,paused,interruptions,lost_focus;
static int64_t limit,watched,maxpos,waited;
static ULONGLONG last;
static WCHAR current_file[MAX_PATH];
static ULONGLONG session_start;
static HBRUSH setup_brush,card_brush,field_brush;
static HWND duration_label,level_label,note_label;
static int ui_dpi=96;
static int dp(int value){return MulDiv(value,ui_dpi,96);}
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
        DWORD speed=(DWORD)speed_idx;RegSetValueExW(k,L"RateIndex",0,REG_DWORD,(const BYTE*)&speed,sizeof(speed));
        WCHAR mins[32];GetWindowTextW(edit,mins,32);
        RegSetValueExW(k,L"Minutes",0,REG_SZ,(const BYTE*)mins,((DWORD)wcslen(mins)+1)*sizeof(WCHAR));
        RegCloseKey(k);
    }
}
static void load_settings(void){
    HKEY k;DWORD type,cb,value=1,speed=3;WCHAR mins[32]=L"25";
    if(RegOpenKeyExW(HKEY_CURRENT_USER,L"Software\\FocusPlayer",0,KEY_QUERY_VALUE,&k)==ERROR_SUCCESS){
        cb=sizeof(value);RegQueryValueExW(k,L"Mode",NULL,&type,(BYTE*)&value,&cb);
        cb=sizeof(mins);RegQueryValueExW(k,L"Minutes",NULL,&type,(BYTE*)mins,&cb);
        cb=sizeof(speed);RegQueryValueExW(k,L"RateIndex",NULL,&type,(BYTE*)&speed,&cb);
        mins[31]=0;RegCloseKey(k);
    }
    if(value>3)value=1;
    if(speed<sizeof(speeds)/sizeof(speeds[0]))speed_idx=(int)speed;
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
    if(screen){DestroyWindow(screen);screen=NULL;video_window=NULL;
        pause_btn=minus_btn=reset_btn=plus_btn=exit_btn=NULL;}
    if(!focus_dedicated)ShowWindow(setup,SW_SHOW);
    WCHAR summary[512];
    swprintf(summary,512,L"%ls\n\nTempo assistido: %lld min %02lld s\nInterrupções: %d",msg,(long long)(watched/60000),(long long)((watched/1000)%60),interruptions);
    MessageBoxW(setup,summary,L"Focus Player",MB_OK|MB_ICONINFORMATION);
    if(focus_dedicated)DestroyWindow(setup);
}
static void refresh_speed(void){
    if(reset_btn){WCHAR t[32];swprintf(t,32,L"%.2fx",speeds[speed_idx]);SetWindowTextW(reset_btn,t);}
}
static void change_speed(int direction){
    if(!mp)return;
    int target=speed_idx+direction;
    if(target<0||target>=(int)(sizeof(speeds)/sizeof(speeds[0])))return;
    if(v_media_player_set_rate(mp,speeds[target])!=0){
        MessageBoxW(screen,L"Esta mídia não permite alterar a velocidade.",L"Velocidade",MB_OK|MB_ICONWARNING);return;
    }
    speed_idx=target;needs_speed=0;refresh_speed();save_settings();InvalidateRect(screen,NULL,FALSE);
}
static LRESULT draw_button(const DRAWITEMSTRUCT *d){
    RECT r=d->rcItem;HDC dc=d->hDC;COLORREF c;
    if(d->CtlID==1||d->CtlID==ID_PAUSE)c=RGB(20,150,142);
    else if(d->CtlID==ID_EXIT)c=RGB(98,52,69);
    else c=RGB(34,49,70);
    if(d->itemState&ODS_SELECTED)c=RGB(40,105,114);
    HBRUSH b=CreateSolidBrush(c);HPEN pen=CreatePen(PS_SOLID,1,RGB(66,92,118));
    HGDIOBJ ob=SelectObject(dc,b),op=SelectObject(dc,pen);
    RoundRect(dc,r.left,r.top,r.right,r.bottom,12,12);
    SelectObject(dc,ob);SelectObject(dc,op);DeleteObject(b);DeleteObject(pen);
    WCHAR label[120];GetWindowTextW(d->hwndItem,label,120);
    SetTextColor(dc,RGB(248,251,255));SetBkMode(dc,TRANSPARENT);
    HFONT font=(HFONT)SelectObject(dc,setup_font);
    DrawTextW(dc,label,-1,&r,DT_SINGLELINE|DT_VCENTER|DT_CENTER);
    SelectObject(dc,font);return TRUE;
}
static void tick(void){
    if(!mp)return;
    ULONGLONG now=GetTickCount64();int64_t dt=(int64_t)(now-last);last=now;
    if(dt>1000)dt=1000;
    int state=v_media_player_get_state(mp);
    if(state==PLAYING){
        if(needs_speed && v_media_player_set_rate(mp,speeds[speed_idx])==0)needs_speed=0;
        watched+=dt;int64_t t=v_media_player_get_time(mp);
        if(t>maxpos)maxpos=t;
    }else if(state!=ENDED&&state!=FAILED&&!paused)waited+=dt;
    if(state==ENDED){finish(L"Vídeo concluído.");return;}
    if(state==FAILED||waited>30000){finish(L"Erro na reprodução ou tempo de espera excedido.");return;}
    if(limit&&watched>=limit){finish(L"Sessão de foco concluída.");return;}
    InvalidateRect(screen,NULL,FALSE);
}
static void key(WPARAM v){
    int64_t t=v_media_player_get_time(mp);
    if(v==VK_SPACE){
        int should_pause=v_media_player_get_state(mp)==PLAYING;
        if(should_pause&&mode>=2){
            if(MessageBoxW(screen,mode==3?L"Modo intenso: deseja interromper o foco e pausar?":L"Deseja pausar a sessão?",L"Confirmar pausa",MB_YESNO|MB_ICONQUESTION)!=IDYES)return;
        }
        if(should_pause)interruptions++;
        paused=should_pause;v_media_player_set_pause(mp,should_pause);
        if(pause_btn)SetWindowTextW(pause_btn,should_pause?L"RETOMAR":L"PAUSAR");
    }
    if(v==VK_LEFT)v_media_player_set_time(mp,t>10000?t-10000:0);
    if(v==VK_RIGHT)v_media_player_set_time(mp,mode==0?t+10000:(t+10000<maxpos?t+10000:maxpos));
    if(v==VK_UP)v_audio_set_volume(mp,v_audio_get_volume(mp)+5);
    if(v==VK_DOWN)v_audio_set_volume(mp,v_audio_get_volume(mp)-5);
    if(v==VK_OEM_PLUS||v==VK_ADD||v==VK_OEM_6)change_speed(1);
    if(v==VK_OEM_MINUS||v==VK_SUBTRACT||v==VK_OEM_4)change_speed(-1);
}
static LRESULT CALLBACK screen_proc(HWND h,UINT m,WPARAM w,LPARAM l){
    if(m==WM_TIMER){tick();return 0;}
    if(m==WM_DRAWITEM)return draw_button((const DRAWITEMSTRUCT*)l);
    if(m==WM_COMMAND&&mp&&HIWORD(w)==BN_CLICKED){
        switch(LOWORD(w)){
            case ID_PAUSE:key(VK_SPACE);break;
            case ID_SLOWER:change_speed(-1);break;
            case ID_RATE:
                if(v_media_player_set_rate(mp,1.0f)==0){speed_idx=3;needs_speed=0;refresh_speed();save_settings();}
                break;
            case ID_FASTER:change_speed(1);break;
            case ID_EXIT:
                if(MessageBoxW(h,L"Encerrar esta sessão de concentração?",L"Focus Player",MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2)==IDYES)
                    finish(L"Sessão encerrada pelo usuário.");
                break;
        }return 0;
    }
    if(m==WM_ACTIVATEAPP){
        if(!w&&mp){if(!lost_focus){interruptions++;lost_focus=1;}}
        else if(w&&lost_focus){lost_focus=0;if(mode==3)MessageBoxW(h,L"Você retornou ao Focus Player. Continue sua sessão!",L"Retomar foco",MB_OK|MB_ICONINFORMATION);}
        return 0;
    }
    if(m==WM_SIZE&&video_window){
        RECT r;GetClientRect(h,&r);
        MoveWindow(video_window,0,0,r.right,r.bottom>112?r.bottom-112:r.bottom,TRUE);
        if(pause_btn){
            int y=r.bottom-55;
            MoveWindow(pause_btn,20,y,108,37,TRUE);MoveWindow(minus_btn,140,y,48,37,TRUE);
            MoveWindow(reset_btn,195,y,78,37,TRUE);MoveWindow(plus_btn,280,y,48,37,TRUE);
            MoveWindow(exit_btn,r.right-170,y,150,37,TRUE);
        }
        return 0;
    }
    if(m==WM_KEYDOWN&&mp){if(w==VK_ESCAPE){if(MessageBoxW(h,L"Encerrar sessão de foco?",L"Focus Player",MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2)==IDYES)finish(L"Sessão encerrada pelo usuário.");}else key(w);return 0;}
    if(m==WM_CLOSE){if(mp&&MessageBoxW(h,L"Encerrar sessão de foco?",L"Focus Player",MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2)==IDYES)finish(L"Sessão encerrada pelo usuário.");return 0;}
    if(m==WM_PAINT){
        PAINTSTRUCT p;HDC dc=BeginPaint(h,&p);WCHAR s[256];RECT rc;
        GetClientRect(h,&rc);RECT bar={0,rc.bottom-112,rc.right,rc.bottom};
        HBRUSH panel=CreateSolidBrush(RGB(15,23,42));FillRect(dc,&bar,panel);DeleteObject(panel);
        RECT track={20,rc.bottom-109,rc.right-20,rc.bottom-104};
        HBRUSH trackbrush=CreateSolidBrush(RGB(55,65,81));FillRect(dc,&track,trackbrush);DeleteObject(trackbrush);
        if(limit>0){RECT progress=track;int pct=(int)(watched*100/limit);if(pct>100)pct=100;
            progress.right=progress.left+MulDiv(progress.right-progress.left,pct,100);
            HBRUSH accent=CreateSolidBrush(RGB(45,212,191));FillRect(dc,&progress,accent);DeleteObject(accent);}
        bar.top+=12;bar.bottom=rc.bottom-57;
        SetBkMode(dc,TRANSPARENT);SetTextColor(dc,RGB(230,230,230));
        int64_t left=limit&&watched<limit?(limit-watched)/1000:0;
        swprintf(s,256,L"%ls  |  %02lld:%02lld restantes  |  Interrupções: %d  |  Velocidade %.2fx",
            mode==0?L"Normal":mode==1?L"Leve":mode==2?L"Moderado":L"Intenso",
            (long long)(left/60),(long long)(left%60),interruptions,speeds[speed_idx]);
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
    if(focus_dedicated){wcsncpy(file,focus_file,MAX_PATH-1);file[MAX_PATH-1]=0;}
    else {
        OPENFILENAMEW o={0};o.lStructSize=sizeof(o);o.hwndOwner=setup;o.lpstrFile=file;o.nMaxFile=MAX_PATH;
        o.lpstrFilter=L"Vídeos\0*.mp4;*.mkv;*.avi;*.mov;*.webm;*.wmv;*.ts;*.m4v\0Todos\0*.*\0";o.Flags=OFN_FILEMUSTEXIST|OFN_NOCHANGEDIR;
        if(!GetOpenFileNameW(&o))return;
    }
    wcsncpy(current_file,file,MAX_PATH-1);current_file[MAX_PATH-1]=0;
    mode=(int)SendMessageW(modebox,CB_GETCURSEL,0,0);
    if(mode<0||mode>3)mode=1;
    save_settings();
    if(!WideCharToMultiByte(CP_UTF8,0,file,-1,utf8,sizeof(utf8),NULL,NULL))return;
    void *media=v_media_new_path(vlc,utf8);if(!media)return;
    mp=v_media_player_new_from_media(media);v_media_release(media);if(!mp)return;
    limit=mode==0?0:minutes*60000LL;watched=maxpos=waited=0;interruptions=paused=lost_focus=0;
    needs_speed=1;pause_btn=minus_btn=reset_btn=plus_btn=exit_btn=NULL;
    int vx=GetSystemMetrics(SM_XVIRTUALSCREEN),vy=GetSystemMetrics(SM_YVIRTUALSCREEN);
    int vw=GetSystemMetrics(SM_CXVIRTUALSCREEN),vh=GetSystemMetrics(SM_CYVIRTUALSCREEN);
    screen=CreateWindowExW(0,L"FocusScreen",L"Focus Player - Esc para sair",(mode==3?WS_POPUP:WS_OVERLAPPEDWINDOW)|WS_VISIBLE|WS_CLIPCHILDREN,
        vx,vy,vw,vh,NULL,NULL,NULL,NULL);
    if(!screen){v_media_player_release(mp);mp=NULL;return;}
    video_window=CreateWindowExW(0,L"STATIC",L"",WS_CHILD|WS_VISIBLE|WS_DISABLED|SS_BLACKRECT,
        0,0,vw,vh-112,screen,NULL,NULL,NULL);
    pause_btn=CreateWindowExW(0,L"BUTTON",L"PAUSAR",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,20,vh-55,108,37,screen,(HMENU)(INT_PTR)ID_PAUSE,NULL,NULL);
    minus_btn=CreateWindowExW(0,L"BUTTON",L"-",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,140,vh-55,48,37,screen,(HMENU)(INT_PTR)ID_SLOWER,NULL,NULL);
    reset_btn=CreateWindowExW(0,L"BUTTON",L"1.00x",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,195,vh-55,78,37,screen,(HMENU)(INT_PTR)ID_RATE,NULL,NULL);
    plus_btn=CreateWindowExW(0,L"BUTTON",L"+",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,280,vh-55,48,37,screen,(HMENU)(INT_PTR)ID_FASTER,NULL,NULL);
    exit_btn=CreateWindowExW(0,L"BUTTON",L"ENCERRAR",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,vw-170,vh-55,150,37,screen,(HMENU)(INT_PTR)ID_EXIT,NULL,NULL);
    refresh_speed();SendMessageW(screen,WM_SIZE,0,0);
    ShowWindow(setup,SW_HIDE);SetFocus(screen);
    v_media_player_set_hwnd(mp,video_window);
    v_video_set_key_input(mp,0);v_video_set_mouse_input(mp,0);
    if(v_media_player_play(mp)!=0){finish(L"Não foi possível iniciar a reprodução.");return;}
    SetThreadExecutionState(ES_CONTINUOUS|ES_SYSTEM_REQUIRED|ES_DISPLAY_REQUIRED);
    last=GetTickCount64();session_start=last;SetTimer(screen,1,250,NULL);
}
static LRESULT CALLBACK setup_proc(HWND h,UINT m,WPARAM w,LPARAM l){
    if(m==WM_COMMAND&&LOWORD(w)==1){start();return 0;}
    if(m==WM_DRAWITEM)return draw_button((const DRAWITEMSTRUCT*)l);
    if(m==WM_CTLCOLORSTATIC){
        HWND control=(HWND)l;
        HDC dc=(HDC)w;
        SetTextColor(dc,control==note_label?RGB(150,170,191):RGB(233,241,250));
        if(control==duration_label||control==level_label){
            SetBkColor(dc,RGB(22,34,53));return (LRESULT)card_brush;
        }
        SetBkColor(dc,RGB(15,23,42));return (LRESULT)setup_brush;
    }
    if(m==WM_CTLCOLOREDIT||m==WM_CTLCOLORLISTBOX){
        HDC dc=(HDC)w;SetTextColor(dc,RGB(243,248,255));
        SetBkColor(dc,RGB(30,46,70));return (LRESULT)field_brush;
    }
    if(m==WM_PAINT){
        PAINTSTRUCT paint;HDC dc=BeginPaint(h,&paint);
        RECT client;GetClientRect(h,&client);FillRect(dc,&client,setup_brush);
        HPEN edge=CreatePen(PS_SOLID,1,RGB(40,65,86));
        HGDIOBJ oldp=SelectObject(dc,edge),oldb=SelectObject(dc,card_brush);
        RoundRect(dc,dp(20),dp(125),dp(612),dp(228),dp(20),dp(20));
        SelectObject(dc,oldb);SelectObject(dc,oldp);DeleteObject(edge);
        HBRUSH line=CreateSolidBrush(RGB(45,212,191));
        RECT accent={dp(32),dp(117),dp(145),dp(121)};FillRect(dc,&accent,line);DeleteObject(line);
        HICON logo=LoadIconW(GetModuleHandleW(NULL),MAKEINTRESOURCEW(1));
        if(logo)DrawIconEx(dc,dp(30),dp(35),logo,dp(58),dp(58),0,NULL,DI_NORMAL);
        EndPaint(h,&paint);return 0;
    }
    if(m==WM_ERASEBKGND){RECT rc;GetClientRect(h,&rc);FillRect((HDC)w,&rc,setup_brush);return 1;}
    if(m==WM_DESTROY){if(setup_font)DeleteObject(setup_font);
        if(title_font)DeleteObject(title_font);
        if(setup_brush)DeleteObject(setup_brush);
        if(card_brush)DeleteObject(card_brush);if(field_brush)DeleteObject(field_brush);
        PostQuitMessage(0);return 0;}
    return DefWindowProcW(h,m,w,l);
}
int WINAPI wWinMain(HINSTANCE i,HINSTANCE p,PWSTR cmd,int show){
    (void)p;(void)cmd;(void)show;
    SetProcessDPIAware();
    int argc=0;LPWSTR *argv=CommandLineToArgvW(GetCommandLineW(),&argc);
    if(argv){
        if(argc==3&&wcscmp(argv[1],L"--focus-file")==0){
            DWORD a=GetFileAttributesW(argv[2]);
            if(a==INVALID_FILE_ATTRIBUTES||(a&FILE_ATTRIBUTE_DIRECTORY)||wcslen(argv[2])>=MAX_PATH){
                MessageBoxW(NULL,L"Vídeo selecionado não encontrado.",L"Focus Player",MB_ICONERROR);
                LocalFree(argv);return 2;
            }
            wcscpy(focus_file,argv[2]);focus_dedicated=1;
        }
        LocalFree(argv);
    }
    if(!load_vlc()){MessageBoxW(NULL,L"libVLC 3.x x64 não encontrada. Instale o VLC 3.x ou coloque o runtime libVLC junto ao executável.",L"Focus Player",MB_ICONERROR);return 1;}
    setup_brush=CreateSolidBrush(RGB(15,23,42));
    card_brush=CreateSolidBrush(RGB(22,34,53));
    field_brush=CreateSolidBrush(RGB(30,46,70));
    WNDCLASSW c={0};c.lpfnWndProc=setup_proc;c.hInstance=i;c.lpszClassName=L"FocusSetup";
    c.hCursor=LoadCursorW(NULL,IDC_ARROW);c.hIcon=LoadIconW(i,MAKEINTRESOURCEW(1));c.hbrBackground=setup_brush;RegisterClassW(&c);
    c.lpfnWndProc=screen_proc;c.lpszClassName=L"FocusScreen";c.hbrBackground=(HBRUSH)GetStockObject(BLACK_BRUSH);RegisterClassW(&c);
    HDC dc=GetDC(NULL);int d=GetDeviceCaps(dc,LOGPIXELSX);ReleaseDC(NULL,dc);ui_dpi=d;
#define S(v) MulDiv(v,d,96)
    setup_font=CreateFontW(-S(16),0,0,0,FW_NORMAL,FALSE,FALSE,FALSE,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI");
    title_font=CreateFontW(-S(30),0,0,0,FW_BOLD,FALSE,FALSE,FALSE,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI");
    int ww=S(640),hh=S(445);
    setup=CreateWindowExW(0,L"FocusSetup",L"Focus Player - Concentração",WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU|WS_VISIBLE,
        (GetSystemMetrics(SM_CXSCREEN)-ww)/2,(GetSystemMetrics(SM_CYSCREEN)-hh)/2,ww,hh,NULL,NULL,i,NULL);
    HWND title=CreateWindowExW(0,L"STATIC",L"Focus Player",WS_CHILD|WS_VISIBLE,S(108),S(24),S(480),S(50),setup,NULL,i,NULL);
    HWND subtitle=CreateWindowExW(0,L"STATIC",L"Um vídeo por vez. Concentração sem distrações.",WS_CHILD|WS_VISIBLE,S(110),S(82),S(470),S(29),setup,NULL,i,NULL);
    duration_label=CreateWindowExW(0,L"STATIC",L"DURAÇÃO (MINUTOS)",WS_CHILD|WS_VISIBLE,S(32),S(140),S(195),S(24),setup,NULL,i,NULL);
    edit=CreateWindowExW(WS_EX_CLIENTEDGE,L"EDIT",L"25",WS_CHILD|WS_VISIBLE|ES_NUMBER,S(32),S(170),S(175),S(38),setup,NULL,i,NULL);
    level_label=CreateWindowExW(0,L"STATIC",L"NÍVEL DE CONCENTRAÇÃO",WS_CHILD|WS_VISIBLE,S(230),S(140),S(370),S(24),setup,NULL,i,NULL);
    modebox=CreateWindowExW(0,L"COMBOBOX",L"",WS_CHILD|WS_VISIBLE|CBS_DROPDOWNLIST|WS_VSCROLL,S(230),S(170),S(360),S(160),setup,NULL,i,NULL);
    SendMessageW(modebox,CB_ADDSTRING,0,(LPARAM)L"Normal - reprodução livre");
    SendMessageW(modebox,CB_ADDSTRING,0,(LPARAM)L"Leve - cronômetro");
    SendMessageW(modebox,CB_ADDSTRING,0,(LPARAM)L"Moderado - confirmar pausas");
    SendMessageW(modebox,CB_ADDSTRING,0,(LPARAM)L"Intenso - tela cheia e lembretes");
    HWND button=CreateWindowExW(0,L"BUTTON",focus_dedicated?L"INICIAR SESSÃO":L"ESCOLHER VÍDEO E INICIAR",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,S(32),S(247),S(558),S(52),setup,(HMENU)1,i,NULL);
    note_label=CreateWindowExW(0,L"STATIC",focus_dedicated?
        L"Modo dedicado: vídeo já selecionado.\\nEsc: sair com confirmação.":
        L"0 minutos = até o fim do vídeo. Esc = sair com confirmação.\\nSem bloqueio absoluto de aplicativos.",WS_CHILD|WS_VISIBLE,S(32),S(331),S(560),S(55),setup,NULL,i,NULL);
    HWND controls[]={title,subtitle,duration_label,edit,level_label,modebox,button,note_label};
    for(int k=0;k<8;k++)SendMessageW(controls[k],WM_SETFONT,(WPARAM)(k==0?title_font:setup_font),TRUE);
    BOOL dark=TRUE;
    DwmSetWindowAttribute(setup,20,&dark,sizeof(dark));
    load_settings();
    if(focus_dedicated){
        /* The isolated desktop always runs a focus configuration. */
        SendMessageW(modebox,CB_SETCURSEL,3,0);
        EnableWindow(modebox,FALSE);
    }
    MSG m;while(GetMessageW(&m,NULL,0,0)>0){TranslateMessage(&m);DispatchMessageW(&m);}
    return 0;
}
