#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <commdlg.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <wchar.h>
#include <shlobj.h>
#include <shellapi.h>
#include <dwmapi.h>
#include <commctrl.h>
#include <uxtheme.h>
#include <math.h>
#include "focus_exit_confirmation.h"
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
 X(int,audio_get_track,(void*)) \
 X(void*,audio_get_track_description,(void*)) \
 X(int,audio_set_track,(void*,int)) \
 X(int,video_get_spu,(void*)) \
 X(void*,video_get_spu_description,(void*)) \
 X(int,video_set_spu,(void*,int)) \
 X(int64_t,video_get_spu_delay,(void*)) \
 X(int,video_set_spu_delay,(void*,int64_t)) \
 X(void,video_set_aspect_ratio,(void*,const char*)) \
 X(int,video_set_subtitle_file,(void*,const char*)) \
 X(void,track_description_list_release,(void*)) \
 X(int,media_player_get_state,(void*)) \
 X(int64_t,media_player_get_time,(void*)) \
 X(int64_t,media_player_get_length,(void*)) \
 X(int,media_player_is_seekable,(void*)) \
 X(int,media_player_get_chapter_count,(void*)) \
 X(int,media_player_get_chapter,(void*)) \
 X(void,media_player_set_chapter,(void*,int)) \
 X(int,video_take_snapshot,(void*,unsigned,const char*,unsigned,unsigned)) \
 X(void,media_player_set_time,(void*,int64_t)) \
 X(float,media_player_get_rate,(void*)) \
 X(int,media_player_set_rate,(void*,float)) \
 X(int,audio_get_volume,(void*)) \
 X(int,audio_get_mute,(void*)) \
 X(void,audio_set_mute,(void*,int)) \
 X(int,audio_set_volume,(void*,int)) \
 X(void,video_set_key_input,(void*,unsigned)) \
 X(void,video_set_mouse_input,(void*,unsigned))
#define DECL(r,n,a) static r (*v_##n) a;
VLC_API(DECL)
enum { PLAYING=3, ENDED=6, FAILED=7 };
static HMODULE vlc_dll;
static void *vlc, *mp;
static HWND setup,edit,screen,modebox,video_window;
static HWND pause_btn,minus_btn,reset_btn,plus_btn,exit_btn,speed_slider;
static HWND timeline_slider,timeline_label,volume_slider,mute_btn,audio_btn,subtitle_btn,options_btn;
static HWND hovered_button;
static int rate_pct=100,slider_sync=0,timeline_sync=0,timeline_drag=0;
static int64_t media_length=0;
static int window_fullscreen=0;
static DWORD window_style;
static WINDOWPLACEMENT window_placement={sizeof(WINDOWPLACEMENT)};
static HWND rewind_btn,vol_down_btn,vol_up_btn;
static const float speeds[]={0.25f,0.50f,0.75f,1.0f,1.25f,1.5f,1.75f,2.0f,2.5f,3.0f,4.0f};
static int speed_idx=3,needs_speed=0,focus_dedicated=0;
static WCHAR focus_file[MAX_PATH];
enum { ID_PAUSE=101,ID_SLOWER=102,ID_RATE=103,ID_FASTER=104,ID_EXIT=105,
       ID_REWIND=106,ID_VOL_DOWN=107,ID_VOL_UP=108,ID_RATE_SLIDER=109,
       ID_TIMELINE=110,ID_VOLUME=111,ID_MUTE=112,ID_AUDIO=113,ID_SUBS=114,ID_OPTIONS=115 };
static int mode,paused,interruptions,lost_focus,overlay_mode;
static int64_t limit,watched,maxpos,waited;
static ULONGLONG last;
static WCHAR current_file[MAX_PATH];
static ULONGLONG session_start;
static HBRUSH setup_brush,card_brush,field_brush;
static HWND duration_label,level_label,note_label;
static HWND mode_cards[4], quick_buttons[4];
static HFONT detail_font,subhead_font;
static const int quick_values[4]={15,25,45,60};
static const wchar_t *mode_titles[4]={L"Normal",L"Leve",L"Moderado",L"Intenso"};
static const wchar_t *mode_details[4]={
    L"Reprodução livre",L"Tempo acompanhado",L"Pausa com confirmação",L"Sempre no topo até o fim"
};
enum { ID_MODE_BASE=310,ID_QUICK_BASE=320 };
static int mode_selection(void){
    int v=(int)SendMessageW(modebox,CB_GETCURSEL,0,0);
    return v>=0&&v<=3?v:1;
}
static void refresh_mode_cards(void){
    for(int k=0;k<4;k++)if(mode_cards[k])InvalidateRect(mode_cards[k],NULL,TRUE);
}
static void refresh_quick_buttons(void){
    for(int k=0;k<4;k++)if(quick_buttons[k])InvalidateRect(quick_buttons[k],NULL,TRUE);
}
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
        DWORD rate=(DWORD)rate_pct;RegSetValueExW(k,L"RatePercent",0,REG_DWORD,(const BYTE*)&rate,sizeof(rate));
        WCHAR mins[32];GetWindowTextW(edit,mins,32);
        RegSetValueExW(k,L"Minutes",0,REG_SZ,(const BYTE*)mins,((DWORD)wcslen(mins)+1)*sizeof(WCHAR));
        RegCloseKey(k);
    }
}
static void load_settings(void){
    HKEY k;DWORD type,cb,value=1,speed=3,rate=0;WCHAR mins[32]=L"25";
    if(RegOpenKeyExW(HKEY_CURRENT_USER,L"Software\\FocusPlayer",0,KEY_QUERY_VALUE,&k)==ERROR_SUCCESS){
        cb=sizeof(value);RegQueryValueExW(k,L"Mode",NULL,&type,(BYTE*)&value,&cb);
        cb=sizeof(mins);RegQueryValueExW(k,L"Minutes",NULL,&type,(BYTE*)mins,&cb);
        cb=sizeof(speed);RegQueryValueExW(k,L"RateIndex",NULL,&type,(BYTE*)&speed,&cb);
        cb=sizeof(rate);if(RegQueryValueExW(k,L"RatePercent",NULL,&type,(BYTE*)&rate,&cb)!=ERROR_SUCCESS ||
                            type!=REG_DWORD||cb!=sizeof(rate))rate=0;
        mins[31]=0;RegCloseKey(k);
    }
    if(value>3)value=1;
    if(speed<sizeof(speeds)/sizeof(speeds[0]))speed_idx=(int)speed;
    rate_pct=(int)(speeds[speed_idx]*100.0f+0.5f);
    if(rate>=25&&rate<=400)rate_pct=(int)rate;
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
    focus_cancel_exit_dialog();
    record_session(msg);
    if(screen)KillTimer(screen,1);
    SetThreadExecutionState(ES_CONTINUOUS);
    if(mp){v_media_player_stop(mp);v_media_player_release(mp);mp=NULL;}
    if(screen){
        if(overlay_mode){
            /* Remove the always-on-top status before destroying the window. */
            SetWindowPos(screen,HWND_NOTOPMOST,0,0,0,0,
                         SWP_NOMOVE|SWP_NOSIZE|SWP_NOACTIVATE);
        }
        DestroyWindow(screen);screen=NULL;video_window=NULL;
        pause_btn=minus_btn=reset_btn=plus_btn=exit_btn=NULL;
        rewind_btn=vol_down_btn=vol_up_btn=speed_slider=NULL;
        timeline_slider=timeline_label=volume_slider=mute_btn=audio_btn=subtitle_btn=options_btn=NULL;
        hovered_button=NULL;}
    overlay_mode=0;
    if(!focus_dedicated)ShowWindow(setup,SW_SHOW);
    WCHAR summary[512];
    swprintf(summary,512,L"%ls\n\nTempo assistido: %lld min %02lld s\nInterrupções: %d",msg,(long long)(watched/60000),(long long)((watched/1000)%60),interruptions);
    MessageBoxW(setup,summary,L"Focus Player",MB_OK|MB_ICONINFORMATION);
    if(focus_dedicated)DestroyWindow(setup);
}
static int speed_from_slider(int position){
    if(position<0)position=0;if(position>100)position=100;
    int pct=(int)(100.0f*powf(4.0f,((float)position-50.0f)/50.0f)+0.5f);
    return pct<25?25:pct>400?400:pct;
}
static int slider_from_speed(int pct){
    if(pct<=25)return 0;if(pct>=400)return 100;
    int pos=(int)(50.0f+50.0f*logf((float)pct/100.0f)/logf(4.0f)+0.5f);
    return pos<0?0:pos>100?100:pos;
}
static void refresh_speed(void){
    if(reset_btn){
        WCHAR text[40];
        swprintf(text,40,L"%.2fx  \\x25BE",(float)rate_pct/100.0f);
        SetWindowTextW(reset_btn,text);
    }
    if(speed_slider&&!slider_sync){
        slider_sync=1;
        SendMessageW(speed_slider,TBM_SETPOS,TRUE,slider_from_speed(rate_pct));
        slider_sync=0;
    }
}
static void set_rate_percent(int percent,int from_slider){
    if(!mp)return;
    if(percent<25)percent=25;if(percent>400)percent=400;
    if(percent==rate_pct)return;
    if(v_media_player_set_rate(mp,(float)percent/100.0f)!=0){
        if(!from_slider)MessageBoxW(screen,L"A mídia atual não permite alterar a velocidade.",
                                     L"Velocidade",MB_OK|MB_ICONWARNING);
        refresh_speed();return;
    }
    rate_pct=percent;needs_speed=0;
    if(from_slider){
        slider_sync=1;refresh_speed();slider_sync=0;
    }else refresh_speed();
    save_settings();InvalidateRect(screen,NULL,FALSE);
}
static void change_speed(int direction){
    int step=(GetKeyState(VK_SHIFT)&0x8000)?25:10;
    set_rate_percent(rate_pct+direction*step,0);
}
static void show_speed_menu(void){
    if(!reset_btn||!mp)return;
    HMENU menu=CreatePopupMenu();if(!menu)return;
    AppendMenuW(menu,MF_STRING,601,L"Mais devagar (0,10x)");
    AppendMenuW(menu,MF_STRING,602,L"Mais rápido (0,10x)");
    AppendMenuW(menu,MF_STRING,603,L"Normal  1,00x");
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    for(int i=0;i<(int)(sizeof(speeds)/sizeof(speeds[0]));i++){
        int pct=(int)(speeds[i]*100.0f+0.5f);
        WCHAR label[32];swprintf(label,32,L"%.2fx",speeds[i]);
        AppendMenuW(menu,MF_STRING|(pct==rate_pct?MF_CHECKED:0),620+i,label);
    }
    RECT rect;GetWindowRect(reset_btn,&rect);
    int picked=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_LEFTALIGN|TPM_TOPALIGN,
                              rect.left,rect.bottom,0,screen,NULL);
    DestroyMenu(menu);
    if(picked==601)change_speed(-1);
    else if(picked==602)change_speed(1);
    else if(picked==603)set_rate_percent(100,0);
    else if(picked>=620&&picked<620+(int)(sizeof(speeds)/sizeof(speeds[0])))
        set_rate_percent((int)(speeds[picked-620]*100.0f+0.5f),0);
}
static COLORREF tone(COLORREF color,int d){
    int r=(int)GetRValue(color)+d,g=(int)GetGValue(color)+d,b=(int)GetBValue(color)+d;
    if(r<0)r=0;if(g<0)g=0;if(b<0)b=0;
    if(r>255)r=255;if(g>255)g=255;if(b>255)b=255;
    return RGB(r,g,b);
}
static void paint_pill(HDC dc,RECT rect,COLORREF top,COLORREF bottom,
                       COLORREF outline,int radius){
    HRGN clip=CreateRoundRectRgn(rect.left,rect.top,rect.right,rect.bottom,radius,radius);
    if(clip){
        int saved=SaveDC(dc);
        SelectClipRgn(dc,clip);
        TRIVERTEX vertices[2]={{0}};
        vertices[0].x=rect.left;vertices[0].y=rect.top;
        vertices[0].Red=(USHORT)(GetRValue(top)<<8);
        vertices[0].Green=(USHORT)(GetGValue(top)<<8);
        vertices[0].Blue=(USHORT)(GetBValue(top)<<8);
        vertices[1].x=rect.right;vertices[1].y=rect.bottom;
        vertices[1].Red=(USHORT)(GetRValue(bottom)<<8);
        vertices[1].Green=(USHORT)(GetGValue(bottom)<<8);
        vertices[1].Blue=(USHORT)(GetBValue(bottom)<<8);
        GRADIENT_RECT gradient={0,1};
        if(!GradientFill(dc,vertices,2,&gradient,1,GRADIENT_FILL_RECT_V)){
            HBRUSH fallback=CreateSolidBrush(top);
            FillRect(dc,&rect,fallback);DeleteObject(fallback);
        }
        RestoreDC(dc,saved);
        DeleteObject(clip);
    }
    HPEN pen=CreatePen(PS_SOLID,1,outline);
    HGDIOBJ oldpen=SelectObject(dc,pen);
    HGDIOBJ oldbrush=SelectObject(dc,GetStockObject(NULL_BRUSH));
    RoundRect(dc,rect.left,rect.top,rect.right,rect.bottom,radius,radius);
    SelectObject(dc,oldbrush);SelectObject(dc,oldpen);DeleteObject(pen);
}
static LRESULT CALLBACK focus_button_subclass(HWND h,UINT m,WPARAM w,LPARAM l,
                                              UINT_PTR id,DWORD_PTR value){
    (void)value;
    if(m==WM_SETCURSOR&&IsWindowEnabled(h)){
        SetCursor(LoadCursorW(NULL,IDC_HAND));
        return TRUE;
    }
    if(m==WM_MOUSEMOVE && hovered_button!=h){
        HWND previous=hovered_button;
        hovered_button=h;
        TRACKMOUSEEVENT event={sizeof(event),TME_LEAVE,h,0};
        TrackMouseEvent(&event);
        if(previous&&IsWindow(previous))InvalidateRect(previous,NULL,FALSE);
        InvalidateRect(h,NULL,FALSE);
    }else if(m==WM_MOUSELEAVE){
        if(hovered_button==h)hovered_button=NULL;
        InvalidateRect(h,NULL,FALSE);
    }else if(m==WM_NCDESTROY){
        if(hovered_button==h)hovered_button=NULL;
        RemoveWindowSubclass(h,focus_button_subclass,id);
    }
    return DefSubclassProc(h,m,w,l);
}
static void style_button(HWND h){
    if(h)SetWindowSubclass(h,focus_button_subclass,1,0);
}
static LRESULT draw_mode_card(const DRAWITEMSTRUCT *d){
    HDC dc=d->hDC;RECT r=d->rcItem;
    int item=(int)d->CtlID-ID_MODE_BASE;
    if(item<0||item>3)return FALSE;
    BOOL selected=mode_selection()==item;
    COLORREF fill=selected?RGB(22,68,80):RGB(29,42,62);
    COLORREF border=selected?RGB(47,214,193):RGB(51,68,92);
    if(d->itemState&ODS_SELECTED)fill=RGB(37,83,94);
    if(hovered_button==d->hwndItem){fill=tone(fill,17);border=tone(border,25);}
    if(d->itemState&ODS_DISABLED){fill=RGB(35,41,55);border=RGB(49,60,73);}
    RECT face={r.left+2,r.top+2,r.right-2,r.bottom-2};
    paint_pill(dc,face,tone(fill,8),tone(fill,-9),border,18);
    RECT title={r.left+19,r.top+19,r.right-30,r.top+50};
    SetBkMode(dc,TRANSPARENT);SetTextColor(dc,RGB(244,251,255));
    HGDIOBJ font=SelectObject(dc,setup_font);
    DrawTextW(dc,mode_titles[item],-1,&title,DT_SINGLELINE|DT_VCENTER);
    SelectObject(dc,detail_font);
    SetTextColor(dc,RGB(170,189,209));
    RECT detail={r.left+19,r.top+54,r.right-10,r.bottom-12};
    DrawTextW(dc,mode_details[item],-1,&detail,DT_SINGLELINE|DT_VCENTER);
    SelectObject(dc,font);
    HBRUSH mark=CreateSolidBrush(selected?RGB(47,214,193):RGB(68,82,99));
    RECT marker={r.right-29,r.top+24,r.right-17,r.top+36};
    FillRect(dc,&marker,mark);DeleteObject(mark);
    if(d->itemState&ODS_FOCUS){RECT focus=r;InflateRect(&focus,-7,-7);DrawFocusRect(dc,&focus);}
    return TRUE;
}
static LRESULT draw_button(const DRAWITEMSTRUCT *d){
    if((int)d->CtlID>=ID_MODE_BASE&&(int)d->CtlID<ID_MODE_BASE+4)
        return draw_mode_card(d);
    RECT r=d->rcItem;HDC dc=d->hDC;
    BOOL disabled=(d->itemState&ODS_DISABLED)!=0||!IsWindowEnabled(d->hwndItem);
    BOOL hovered=(hovered_button==d->hwndItem);
    COLORREF c;
    if(d->CtlID==1||d->CtlID==ID_PAUSE)c=RGB(18,158,148);
    else if(d->CtlID==ID_EXIT)c=RGB(117,57,77);
    else c=RGB(37,54,79);
    if(d->CtlID>=ID_QUICK_BASE&&d->CtlID<ID_QUICK_BASE+4){
        WCHAR value[16];GetWindowTextW(edit,value,16);
        if(_wtoi(value)==quick_values[d->CtlID-ID_QUICK_BASE])c=RGB(28,113,114);
    }
    if(disabled)c=RGB(43,53,69);
    else if(d->itemState&ODS_SELECTED)c=tone(c,-27);
    else if(hovered)c=tone(c,24);
    RECT face={r.left+1,r.top+1,r.right-1,r.bottom-1};
    COLORREF edge=disabled?RGB(59,69,82):(hovered?RGB(82,217,197):RGB(73,94,119));
    paint_pill(dc,face,tone(c,13),tone(c,-13),edge,15);
    WCHAR label[120];GetWindowTextW(d->hwndItem,label,120);
    SetTextColor(dc,disabled?RGB(145,157,169):RGB(249,253,255));
    SetBkMode(dc,TRANSPARENT);
    HFONT previous=(HFONT)SelectObject(dc,setup_font);
    DrawTextW(dc,label,-1,&r,DT_SINGLELINE|DT_VCENTER|DT_CENTER);
    SelectObject(dc,previous);
    if(d->itemState&ODS_FOCUS){
        RECT focus=r;InflateRect(&focus,-6,-6);DrawFocusRect(dc,&focus);
    }
    return TRUE;
}
typedef struct fp_track_description{
    int i_id;
    char *psz_name;
    struct fp_track_description *p_next;
} fp_track_description;
static void load_external_subtitles(void){
    if(!mp||focus_dedicated||mode==3)return;  /* no file browser while focused */
    WCHAR path[MAX_PATH]=L"";
    OPENFILENAMEW pick={0};
    pick.lStructSize=sizeof(pick);pick.hwndOwner=screen;
    pick.lpstrTitle=L"Selecionar arquivo de legendas";
    pick.lpstrFile=path;pick.nMaxFile=MAX_PATH;
    pick.lpstrFilter=L"Legendas (*.srt;*.ass;*.ssa;*.sub;*.vtt)\0*.srt;*.ass;*.ssa;*.sub;*.vtt\0Todos os arquivos\0*.*\0";
    pick.Flags=OFN_FILEMUSTEXIST|OFN_PATHMUSTEXIST|OFN_NOCHANGEDIR;
    if(!GetOpenFileNameW(&pick))return;
    char utf8[MAX_PATH*4]={0};
    if(!WideCharToMultiByte(CP_UTF8,0,path,-1,utf8,sizeof(utf8),NULL,NULL))return;
    if(!v_video_set_subtitle_file(mp,utf8))
        MessageBoxW(screen,L"Não foi possível carregar as legendas externas.",
                    L"Focus Player",MB_ICONWARNING);
}
static void choose_media_track(int subtitle){
    if(!mp)return;
    fp_track_description *list=(fp_track_description*)
        (subtitle?v_video_get_spu_description(mp):v_audio_get_track_description(mp));
    HMENU menu=CreatePopupMenu();
    if(!menu){if(list)v_track_description_list_release(list);return;}
    enum { ID_TRACK_FIRST=1200,ID_TRACK_EXTERNAL=1270 };
    int ids[64],count=0;
    int selected=subtitle?v_video_get_spu(mp):v_audio_get_track(mp);
    if(subtitle){
        AppendMenuW(menu,MF_STRING|(selected==-1?MF_CHECKED:0),
                    ID_TRACK_FIRST,L"Sem legendas");
        ids[count++]=-1;
    }
    for(fp_track_description *t=list;t&&count<64;t=t->p_next){
        if(subtitle&&t->i_id==-1)continue;
        WCHAR title[192]={0};
        if(t->psz_name)
            MultiByteToWideChar(CP_UTF8,0,t->psz_name,-1,title,191);
        if(!title[0])swprintf(title,192,L"Faixa %d",t->i_id);
        AppendMenuW(menu,MF_STRING|(selected==t->i_id?MF_CHECKED:0),
                    ID_TRACK_FIRST+count,title);
        ids[count++]=t->i_id;
    }
    if(!count)AppendMenuW(menu,MF_STRING|MF_GRAYED,1290,L"Nenhuma faixa disponível");
    if(subtitle&&!focus_dedicated&&mode!=3){
        AppendMenuW(menu,MF_SEPARATOR,0,NULL);
        AppendMenuW(menu,MF_STRING,ID_TRACK_EXTERNAL,L"Abrir arquivo de legendas...");
    }
    if(subtitle){
        AppendMenuW(menu,MF_SEPARATOR,0,NULL);
        AppendMenuW(menu,MF_STRING,1271,L"Legenda 0,1 s mais tarde");
        AppendMenuW(menu,MF_STRING,1272,L"Legenda 0,1 s mais cedo");
        AppendMenuW(menu,MF_STRING,1273,L"Sincronização normal (0 s)");
    }
    HWND source=subtitle?subtitle_btn:audio_btn;
    RECT rect={0};if(source)GetWindowRect(source,&rect);
    int choice=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_RIGHTALIGN|TPM_TOPALIGN,
            rect.right,rect.bottom,0,screen,NULL);
    DestroyMenu(menu);
    if(list)v_track_description_list_release(list);
    if(choice>=ID_TRACK_FIRST&&choice<ID_TRACK_FIRST+count){
        int id=ids[choice-ID_TRACK_FIRST];
        int ok=subtitle?v_video_set_spu(mp,id):v_audio_set_track(mp,id);
        if(ok!=0)MessageBoxW(screen,L"Não foi possível selecionar esta faixa.",
                             L"Focus Player",MB_ICONWARNING);
    }else if(choice==ID_TRACK_EXTERNAL)load_external_subtitles();
    else if(subtitle&&choice>=1271&&choice<=1273){
        int64_t delay=(choice==1273)?0:v_video_get_spu_delay(mp);
        if(choice==1271)delay+=100000;
        if(choice==1272)delay-=100000;
        if(v_video_set_spu_delay(mp,delay)!=0)
            MessageBoxW(screen,L"Esta mídia não permite alterar o atraso das legendas.",
                        L"Legendas",MB_ICONWARNING);
    }
}
static void toggle_fullscreen(void){
    if(!screen||overlay_mode)return;
    if(!window_fullscreen){
        window_placement.length=sizeof(window_placement);
        if(!GetWindowPlacement(screen,&window_placement))return;
        window_style=(DWORD)GetWindowLongPtrW(screen,GWL_STYLE);
        SetWindowLongPtrW(screen,GWL_STYLE,(window_style&~WS_OVERLAPPEDWINDOW)|WS_POPUP);
        SetWindowPos(screen,NULL,
            GetSystemMetrics(SM_XVIRTUALSCREEN),GetSystemMetrics(SM_YVIRTUALSCREEN),
            GetSystemMetrics(SM_CXVIRTUALSCREEN),GetSystemMetrics(SM_CYVIRTUALSCREEN),
            SWP_NOZORDER|SWP_FRAMECHANGED|SWP_NOACTIVATE);
        window_fullscreen=1;
    }else{
        SetWindowLongPtrW(screen,GWL_STYLE,window_style);
        SetWindowPlacement(screen,&window_placement);
        SetWindowPos(screen,NULL,0,0,0,0,
                     SWP_NOMOVE|SWP_NOSIZE|SWP_NOZORDER|SWP_FRAMECHANGED|SWP_NOACTIVATE);
        window_fullscreen=0;
    }
}
static void take_video_snapshot(void){
    if(!mp)return;
    WCHAR folder[MAX_PATH],path[MAX_PATH];
    if(SHGetFolderPathW(NULL,CSIDL_MYPICTURES|CSIDL_FLAG_CREATE,NULL,SHGFP_TYPE_CURRENT,folder)!=S_OK)
        return;
    if(wcslen(folder)>MAX_PATH-90)return;
    swprintf(path,MAX_PATH,L"%ls\\FocusPlayer",folder);
    if(!CreateDirectoryW(path,NULL)&&GetLastError()!=ERROR_ALREADY_EXISTS)return;
    SYSTEMTIME now;GetLocalTime(&now);
    WCHAR target[MAX_PATH];
    swprintf(target,MAX_PATH,L"%ls\\Captura-%04u%02u%02u-%02u%02u%02u-%llu.png",
        path,now.wYear,now.wMonth,now.wDay,now.wHour,now.wMinute,now.wSecond,
        (unsigned long long)(GetTickCount64()%100000));
    char utf8[MAX_PATH*4]={0};
    if(!WideCharToMultiByte(CP_UTF8,0,target,-1,utf8,sizeof(utf8),NULL,NULL))return;
    if(v_video_take_snapshot(mp,0,utf8,0,0)==0)
        MessageBoxW(screen,L"Imagem capturada na pasta Imagens\\FocusPlayer.",
                    L"Captura de quadro",MB_OK|MB_ICONINFORMATION);
    else
        MessageBoxW(screen,L"Não foi possível capturar um quadro deste vídeo.",
                    L"Captura de quadro",MB_OK|MB_ICONWARNING);
}
static void move_chapter(int delta){
    if(!mp)return;
    int count=v_media_player_get_chapter_count(mp);
    int current=v_media_player_get_chapter(mp);
    if(count<=0||current<0)return;
    if(mode!=0&&delta>0)return; /* no skipping forward in focus modes */
    int next=current+delta;
    if(next>=0&&next<count)v_media_player_set_chapter(mp,next);
}
static void show_options_menu(void){
    if(!mp||!options_btn)return;
    HMENU menu=CreatePopupMenu();if(!menu)return;
    AppendMenuW(menu,MF_STRING|(overlay_mode?MF_GRAYED:0),1301,
                window_fullscreen?L"Sair da tela cheia  (F11)":L"Tela cheia  (F11)");
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    AppendMenuW(menu,MF_STRING,1302,L"Salvar quadro como imagem  (F12)");
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    HMENU ratio=CreatePopupMenu();
    if(ratio){
        AppendMenuW(ratio,MF_STRING,1310,L"Original / automático");
        AppendMenuW(ratio,MF_STRING,1311,L"16:9");
        AppendMenuW(ratio,MF_STRING,1312,L"4:3");
        AppendMenuW(ratio,MF_STRING,1313,L"21:9");
        AppendMenuW(menu,MF_POPUP,(UINT_PTR)ratio,L"Proporção de vídeo");
    }
    int chapters=v_media_player_get_chapter_count(mp);
    if(chapters>1){
        AppendMenuW(menu,MF_SEPARATOR,0,NULL);
        AppendMenuW(menu,MF_STRING,1303,L"Capítulo anterior  (Page Up)");
        AppendMenuW(menu,MF_STRING|(mode!=0?MF_GRAYED:0),1304,
                    L"Próximo capítulo  (Page Down)");
    }
    RECT rect;GetWindowRect(options_btn,&rect);
    int choice=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_RIGHTALIGN|TPM_TOPALIGN,
                              rect.right,rect.bottom,0,screen,NULL);
    DestroyMenu(menu);
    switch(choice){
        case 1301:toggle_fullscreen();break;
        case 1302:take_video_snapshot();break;
        case 1303:move_chapter(-1);break;
        case 1304:move_chapter(1);break;
        case 1310:v_video_set_aspect_ratio(mp,NULL);break;
        case 1311:v_video_set_aspect_ratio(mp,"16:9");break;
        case 1312:v_video_set_aspect_ratio(mp,"4:3");break;
        case 1313:v_video_set_aspect_ratio(mp,"21:9");break;
    }
}
static void update_timeline_label(int64_t elapsed,int64_t total){
    if(!timeline_label)return;
    if(elapsed<0)elapsed=0;if(total<0)total=0;
    int64_t es=elapsed/1000,ts=total/1000;
    WCHAR txt[80];
    if(ts>=3600){
        swprintf(txt,80,L"%02lld:%02lld:%02lld / %02lld:%02lld:%02lld",
            (long long)(es/3600),(long long)((es/60)%60),(long long)(es%60),
            (long long)(ts/3600),(long long)((ts/60)%60),(long long)(ts%60));
    }else{
        swprintf(txt,80,L"%02lld:%02lld / %02lld:%02lld",
            (long long)(es/60),(long long)(es%60),
            (long long)(ts/60),(long long)(ts%60));
    }
    WCHAR old[80];GetWindowTextW(timeline_label,old,80);
    if(wcscmp(old,txt)!=0)SetWindowTextW(timeline_label,txt);
}
static void update_playback_controls(void){
    if(!mp)return;
    media_length=v_media_player_get_length(mp);
    if(media_length<0)media_length=0;
    int64_t now=v_media_player_get_time(mp);if(now<0)now=0;
    update_timeline_label(now,media_length);
    if(timeline_slider&&!timeline_drag){
        int pos=(media_length>0)?(int)(now*10000/media_length):0;
        if(pos<0)pos=0;if(pos>10000)pos=10000;
        timeline_sync=1;
        SendMessageW(timeline_slider,TBM_SETPOS,TRUE,pos);
        timeline_sync=0;
    }
    if(timeline_slider)EnableWindow(timeline_slider,media_length>0&&v_media_player_is_seekable(mp));
    if(volume_slider){
        int vol=v_audio_get_volume(mp);
        if(vol>=0){
            int current=(int)SendMessageW(volume_slider,TBM_GETPOS,0,0);
            if(current!=vol){
                timeline_sync=1;
                SendMessageW(volume_slider,TBM_SETPOS,TRUE,vol);
                timeline_sync=0;
            }
        }
    }
    if(mute_btn)SetWindowTextW(mute_btn,v_audio_get_mute(mp)?L"MUDO":L"ÁUDIO");
}
static void seek_to_slider(void){
    if(!mp||!timeline_slider)return;
    int64_t len=v_media_player_get_length(mp);
    if(len<=0||!v_media_player_is_seekable(mp))return;
    int target=(int)SendMessageW(timeline_slider,TBM_GETPOS,0,0);
    if(target<0)target=0;if(target>10000)target=10000;
    int64_t target_ms=(int64_t)target*len/10000;
    /* In focus modes, user may review earlier content but not skip
       unwatched video; Normal permits unconstrained seeking. */
    if(mode!=0&&target_ms>maxpos)target_ms=maxpos;
    if(target_ms<0)target_ms=0;
    v_media_player_set_time(mp,target_ms);
    timeline_drag=0;
    update_playback_controls();
}
static void tick(void){
    if(!mp)return;
    ULONGLONG now=GetTickCount64();int64_t dt=(int64_t)(now-last);last=now;
    if(dt>1000)dt=1000;
    int state=v_media_player_get_state(mp);
    if(state==PLAYING){
        if(needs_speed && v_media_player_set_rate(mp,(float)rate_pct/100.0f)==0)needs_speed=0;
        watched+=dt;int64_t t=v_media_player_get_time(mp);
        if(t>maxpos)maxpos=t;
    }else if(state!=ENDED&&state!=FAILED&&!paused)waited+=dt;
    if(state==ENDED){finish(L"Vídeo concluído.");return;}
    if(state==FAILED||waited>30000){finish(L"Erro na reprodução ou tempo de espera excedido.");return;}
    /* The immersive overlay continues until the video ends. In Intenso,
       the configured minutes are a study milestone, not an early exit. */
    if(limit&&watched>=limit&&!overlay_mode){
        finish(L"Sessão de foco concluída.");return;
    }
    update_playback_controls();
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
    if(v==VK_UP){int volume=v_audio_get_volume(mp);if(volume>=0)v_audio_set_volume(mp,volume+5);}
    if(v==VK_DOWN){int volume=v_audio_get_volume(mp);if(volume>=0)v_audio_set_volume(mp,volume-5);}
    if(v==VK_OEM_PLUS){
        if(GetKeyState(VK_SHIFT)&0x8000)change_speed(1);
        else set_rate_percent(100,0); /* VLC: '=' restores 1x */
    }
    if(v==VK_ADD||v==VK_OEM_6)change_speed(1);
    if(v==VK_OEM_MINUS||v==VK_SUBTRACT||v==VK_OEM_4)change_speed(-1);
    if(v==VK_OEM_NEC_EQUAL)set_rate_percent(100,0);
    if(v==VK_PRIOR)move_chapter(-1);
    if(v==VK_NEXT)move_chapter(1);
    if(v==VK_F12)take_video_snapshot();
}
static LRESULT CALLBACK screen_proc(HWND h,UINT m,WPARAM w,LPARAM l){
    if(m==WM_TIMER){tick();return 0;}
    if(m==WM_DRAWITEM)return draw_button((const DRAWITEMSTRUCT*)l);
    if(m==WM_CTLCOLORSTATIC &&
       (l==(LPARAM)speed_slider||l==(LPARAM)timeline_slider||
        l==(LPARAM)volume_slider||l==(LPARAM)timeline_label)){
        SetTextColor((HDC)w,RGB(222,235,245));
        SetBkColor((HDC)w,RGB(15,23,42));
        return (LRESULT)setup_brush;
    }
    if(m==WM_NOTIFY&&(speed_slider||timeline_slider||volume_slider)){
        LPNMHDR notification=(LPNMHDR)l;
        if((notification->hwndFrom==speed_slider||
            notification->hwndFrom==timeline_slider||
            notification->hwndFrom==volume_slider)&&notification->code==NM_CUSTOMDRAW){
            LPNMCUSTOMDRAW draw=(LPNMCUSTOMDRAW)l;
            if(draw->dwDrawStage==CDDS_PREPAINT)return CDRF_NOTIFYITEMDRAW;
            if(draw->dwDrawStage==CDDS_ITEMPREPAINT&&draw->dwItemSpec==TBCD_CHANNEL){
                HDC dc=draw->hdc;RECT r=draw->rc;
                HBRUSH base=CreateSolidBrush(RGB(53,68,90));
                HPEN outline=CreatePen(PS_SOLID,1,RGB(76,95,117));
                HGDIOBJ oldb=SelectObject(dc,base),oldp=SelectObject(dc,outline);
                RoundRect(dc,r.left,r.top,r.right,r.bottom,8,8);
                SelectObject(dc,oldb);SelectObject(dc,oldp);
                DeleteObject(base);DeleteObject(outline);
                HWND bar=notification->hwndFrom;
                int pct=(int)SendMessageW(bar,TBM_GETPOS,0,0);
                int maximum=(int)SendMessageW(bar,TBM_GETRANGEMAX,0,0);
                if(maximum>0)pct=MulDiv(pct,100,maximum);else pct=0;
                RECT filled=r;
                filled.right=filled.left+MulDiv((r.right-r.left),pct,100);
                HBRUSH accent=CreateSolidBrush(RGB(45,212,191));
                FillRect(dc,&filled,accent);DeleteObject(accent);
                return CDRF_SKIPDEFAULT;
            }
            if(draw->dwDrawStage==CDDS_ITEMPREPAINT&&draw->dwItemSpec==TBCD_THUMB){
                HDC dc=draw->hdc;RECT r=draw->rc;
                HBRUSH brush=CreateSolidBrush(RGB(237,252,252));
                HPEN pen=CreatePen(PS_SOLID,2,RGB(21,164,154));
                HGDIOBJ oldb=SelectObject(dc,brush),oldp=SelectObject(dc,pen);
                Ellipse(dc,r.left+1,r.top+1,r.right-1,r.bottom-1);
                SelectObject(dc,oldb);SelectObject(dc,oldp);
                DeleteObject(brush);DeleteObject(pen);
                return CDRF_SKIPDEFAULT;
            }
        }
    }
    if(m==WM_HSCROLL){
        if(speed_slider&&(HWND)l==speed_slider){
            if(!slider_sync){
                int pos=(int)SendMessageW(speed_slider,TBM_GETPOS,0,0);
                set_rate_percent(speed_from_slider(pos),1);
            }
            return 0;
        }
        if(timeline_slider&&(HWND)l==timeline_slider){
            if(timeline_sync)return 0;
            int code=LOWORD(w);
            if(code==TB_THUMBTRACK){
                timeline_drag=1;
                if(media_length>0){
                    int pos=(int)SendMessageW(timeline_slider,TBM_GETPOS,0,0);
                    update_timeline_label((int64_t)pos*media_length/10000,media_length);
                }
            }else if(code==TB_ENDTRACK||code==TB_THUMBPOSITION||
                     code==TB_LINEDOWN||code==TB_LINEUP||
                     code==TB_PAGEDOWN||code==TB_PAGEUP){
                seek_to_slider();
            }
            return 0;
        }
        if(volume_slider&&(HWND)l==volume_slider){
            if(!timeline_sync){
                int value=(int)SendMessageW(volume_slider,TBM_GETPOS,0,0);
                v_audio_set_volume(mp,value);
                if(value>0&&v_audio_get_mute(mp))v_audio_set_mute(mp,0);
                if(mute_btn)SetWindowTextW(mute_btn,value==0?L"MUDO":L"ÁUDIO");
            }
            return 0;
        }
    }
    if(m==WM_COMMAND&&mp&&HIWORD(w)==BN_CLICKED){
        switch(LOWORD(w)){
            case ID_PAUSE:key(VK_SPACE);break;
            case ID_REWIND:key(VK_LEFT);break;
            case ID_VOL_DOWN:key(VK_DOWN);update_playback_controls();break;
            case ID_VOL_UP:key(VK_UP);update_playback_controls();break;
            case ID_AUDIO:choose_media_track(0);break;
            case ID_SUBS:choose_media_track(1);break;
            case ID_OPTIONS:show_options_menu();break;
            case ID_MUTE:
                v_audio_set_mute(mp,!v_audio_get_mute(mp));
                update_playback_controls();break;
            case ID_SLOWER:change_speed(-1);break;
            case ID_RATE:show_speed_menu();break;
            case ID_FASTER:change_speed(1);break;
            case ID_EXIT:
                if(focus_confirm_early_exit(h)&&mp){
                    interruptions++;
                    finish(L"Sessão encerrada antecipadamente após digitação da frase.");
                }
                break;
        }return 0;
    }
    if(m==WM_MOUSEWHEEL&&mp){
        key(GET_WHEEL_DELTA_WPARAM(w)>0?VK_UP:VK_DOWN);return 0;
    }
    if(m==WM_GETMINMAXINFO){
        MINMAXINFO *info=(MINMAXINFO*)l;
        info->ptMinTrackSize.x=1010;info->ptMinTrackSize.y=430;
        return 0;
    }
    if(m==WM_ACTIVATEAPP){
        if(!w&&mp){if(!lost_focus){interruptions++;lost_focus=1;}}
        else if(w&&lost_focus){lost_focus=0;
            if(mode==3)MessageBoxW(h,L"Você retornou ao Focus Player. Continue sua sessão!",
                                 L"Retomar foco",MB_OK|MB_ICONINFORMATION);
        }
        /* A TOPMOST window remains above ordinary windows while unfocused.
           Do not steal focus or interfere with Ctrl+Alt+Del/system dialogs. */
        return 0;
    }
    if(m==WM_DISPLAYCHANGE&&overlay_mode&&mp){
        /* Follow display resolution/monitor changes without touching
           the secure desktop or system-wide shell configuration. */
        int x=GetSystemMetrics(SM_XVIRTUALSCREEN);
        int y=GetSystemMetrics(SM_YVIRTUALSCREEN);
        int w=GetSystemMetrics(SM_CXVIRTUALSCREEN);
        int hgt=GetSystemMetrics(SM_CYVIRTUALSCREEN);
        SetWindowPos(h,HWND_TOPMOST,x,y,w,hgt,
                     SWP_NOACTIVATE|SWP_NOOWNERZORDER);
        return 0;
    }
    if(m==WM_SIZE&&video_window){
        RECT r;GetClientRect(h,&r);
        int bottom=r.bottom,right=r.right;
        MoveWindow(video_window,0,0,right,bottom>188?bottom-188:bottom,TRUE);
        if(pause_btn){
            int y=bottom-57;
            MoveWindow(rewind_btn,18,y,79,40,TRUE);
            MoveWindow(pause_btn,104,y,109,40,TRUE);
            MoveWindow(minus_btn,222,y,42,40,TRUE);
            MoveWindow(speed_slider,271,y+5,157,30,TRUE);
            MoveWindow(reset_btn,434,y,96,40,TRUE);
            MoveWindow(plus_btn,536,y,42,40,TRUE);
            MoveWindow(mute_btn,592,y,68,40,TRUE);
            MoveWindow(volume_slider,670,y+5,135,30,TRUE);
            MoveWindow(exit_btn,right-193,y,172,40,TRUE);
            MoveWindow(options_btn,right-368,bottom-175,106,33,TRUE);
            MoveWindow(audio_btn,right-253,bottom-175,108,33,TRUE);
            MoveWindow(subtitle_btn,right-137,bottom-175,117,33,TRUE);
            /* Legacy volume +/- buttons: keyboard arrows/volume slider
               replace them in the compact control bar. */
            ShowWindow(vol_down_btn,SW_HIDE);
            ShowWindow(vol_up_btn,SW_HIDE);
            if(timeline_slider)MoveWindow(timeline_slider,20,bottom-124,right-208,34,TRUE);
            if(timeline_label)MoveWindow(timeline_label,right-184,bottom-123,173,32,TRUE);
        }
        return 0;
    }
    /* All voluntary exit paths use the same deliberate typed confirmation.
       Ctrl+Alt+Del and Windows recovery remain available outside this app. */
    if(m==WM_KEYDOWN&&mp){
        if(w==VK_F11){toggle_fullscreen();return 0;}
        if(w==VK_ESCAPE){
            if(focus_confirm_early_exit(h)&&mp){
                interruptions++;
                finish(L"Sessão encerrada antecipadamente após digitação da frase.");
            }
        }else key(w);
        return 0;
    }
    if(m==WM_CLOSE){
        if(mp&&focus_confirm_early_exit(h)&&mp){
            interruptions++;
            finish(L"Sessão encerrada antecipadamente após digitação da frase.");
        }
        return 0;
    }
    if(m==WM_PAINT){
        PAINTSTRUCT p;HDC dc=BeginPaint(h,&p);WCHAR s[256];RECT rc;
        GetClientRect(h,&rc);RECT bar={0,rc.bottom-188,rc.right,rc.bottom};
        HBRUSH panel=CreateSolidBrush(RGB(15,23,42));FillRect(dc,&bar,panel);DeleteObject(panel);
        RECT track={22,rc.bottom-186,rc.right-22,rc.bottom-181};
        HBRUSH trackbrush=CreateSolidBrush(RGB(55,65,81));FillRect(dc,&track,trackbrush);DeleteObject(trackbrush);
        if(limit>0){RECT progress=track;int pct=(int)(watched*100/limit);if(pct>100)pct=100;
            progress.right=progress.left+MulDiv(progress.right-progress.left,pct,100);
            HBRUSH accent=CreateSolidBrush(RGB(45,212,191));FillRect(dc,&progress,accent);DeleteObject(accent);}
        bar.top=rc.bottom-172;bar.bottom=rc.bottom-135;
        bar.left=22;bar.right=rc.right-390;
        SetBkMode(dc,TRANSPARENT);SetTextColor(dc,RGB(230,230,230));
        int64_t left=limit&&watched<limit?(limit-watched)/1000:0;
        if(overlay_mode&&limit&&watched>=limit)
            swprintf(s,256,L"INTENSO  |  Meta atingida  |  Vídeo permanece até o fim  |  %d interrupções  |  %.2fx",
                interruptions,(float)rate_pct/100.0f);
        else if(overlay_mode&&!limit)
            swprintf(s,256,L"INTENSO  |  Até o fim do vídeo  |  %02lld:%02lld assistidos  |  %d interrupções  |  %.2fx",
                (long long)(watched/60000),(long long)((watched/1000)%60),interruptions,
                (float)rate_pct/100.0f);
        else
            swprintf(s,256,L"FOCO %ls  |  %02lld:%02lld de estudo  |  %02lld:%02lld restantes  |  %d interrupções  |  %.2fx",
                mode==0?L"Normal":mode==1?L"Leve":mode==2?L"Moderado":L"Intenso",
                (long long)(watched/60000),(long long)((watched/1000)%60),
                (long long)(left/60),(long long)(left%60),interruptions,
                (float)rate_pct/100.0f);
        DrawTextW(dc,s,-1,&bar,DT_LEFT|DT_VCENTER|DT_SINGLELINE|DT_END_ELLIPSIS);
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
    /* Intenso is the user-selected always-on-top overlay mode; in the
       dedicated desktop it is selected automatically by the launcher. */
    overlay_mode=(mode==3);
    limit=mode==0?0:minutes*60000LL;
    watched=maxpos=waited=0;interruptions=paused=lost_focus=0;
    needs_speed=1;pause_btn=minus_btn=reset_btn=plus_btn=exit_btn=NULL;
    timeline_slider=timeline_label=volume_slider=mute_btn=audio_btn=subtitle_btn=options_btn=NULL;
    media_length=0;timeline_sync=timeline_drag=0;window_fullscreen=0;
    rewind_btn=vol_down_btn=vol_up_btn=speed_slider=NULL;
    int vx=GetSystemMetrics(SM_XVIRTUALSCREEN),vy=GetSystemMetrics(SM_YVIRTUALSCREEN);
    int vw=GetSystemMetrics(SM_CXVIRTUALSCREEN),vh=GetSystemMetrics(SM_CYVIRTUALSCREEN);
    screen=CreateWindowExW(overlay_mode?WS_EX_TOPMOST:0,
        L"FocusScreen",L"Focus Player - Esc para sair",
        (overlay_mode?WS_POPUP:WS_OVERLAPPEDWINDOW)|WS_VISIBLE|WS_CLIPCHILDREN,
        vx,vy,vw,vh,NULL,NULL,NULL,NULL);
    if(!screen){v_media_player_release(mp);mp=NULL;return;}
    if(overlay_mode&&!SetWindowPos(screen,HWND_TOPMOST,vx,vy,vw,vh,
                                  SWP_NOACTIVATE|SWP_NOOWNERZORDER|SWP_SHOWWINDOW)){
        /* Never silently start an immersive session without its promised
           window priority. The user can still run the Normal mode. */
        finish(L"Não foi possível manter a janela sobre os outros aplicativos.");
        return;
    }
    video_window=CreateWindowExW(0,L"STATIC",L"",WS_CHILD|WS_VISIBLE|WS_DISABLED|SS_BLACKRECT,
        0,0,vw,vh-188,screen,NULL,NULL,NULL);
    pause_btn=CreateWindowExW(0,L"BUTTON",L"PAUSAR",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,20,vh-55,108,37,screen,(HMENU)(INT_PTR)ID_PAUSE,NULL,NULL);
    minus_btn=CreateWindowExW(0,L"BUTTON",L"\\x2212",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,
         247,vh-57,45,40,screen,(HMENU)(INT_PTR)ID_SLOWER,NULL,NULL);
    speed_slider=CreateWindowExW(0,TRACKBAR_CLASSW,L"Velocidade",
         WS_CHILD|WS_VISIBLE|WS_TABSTOP|TBS_HORZ|TBS_NOTICKS,
         296,vh-51,170,30,screen,(HMENU)(INT_PTR)ID_RATE_SLIDER,NULL,NULL);
    if(speed_slider){
         SendMessageW(speed_slider,TBM_SETRANGE,TRUE,MAKELONG(0,100));
         SendMessageW(speed_slider,TBM_SETLINESIZE,0,1);
         SendMessageW(speed_slider,TBM_SETPAGESIZE,0,5);
         SendMessageW(speed_slider,TBM_SETPOS,TRUE,slider_from_speed(rate_pct));
    }
    reset_btn=CreateWindowExW(0,L"BUTTON",L"1.00x  \\x25BE",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,
         471,vh-57,96,40,screen,(HMENU)(INT_PTR)ID_RATE,NULL,NULL);
    plus_btn=CreateWindowExW(0,L"BUTTON",L"+",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,
         575,vh-57,45,40,screen,(HMENU)(INT_PTR)ID_FASTER,NULL,NULL);
    exit_btn=CreateWindowExW(0,L"BUTTON",L"ENCERRAR",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,vw-170,vh-55,150,37,screen,(HMENU)(INT_PTR)ID_EXIT,NULL,NULL);
    rewind_btn=CreateWindowExW(0,L"BUTTON",L"-10 s",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,
        22,vh-57,90,40,screen,(HMENU)(INT_PTR)ID_REWIND,NULL,NULL);
    vol_down_btn=CreateWindowExW(0,L"BUTTON",L"VOL -",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,
        634,vh-57,78,40,screen,(HMENU)(INT_PTR)ID_VOL_DOWN,NULL,NULL);
    vol_up_btn=CreateWindowExW(0,L"BUTTON",L"VOL +",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,
        719,vh-57,78,40,screen,(HMENU)(INT_PTR)ID_VOL_UP,NULL,NULL);
    timeline_slider=CreateWindowExW(0,TRACKBAR_CLASSW,L"Posição do vídeo",
        WS_CHILD|WS_VISIBLE|WS_TABSTOP|TBS_HORZ|TBS_NOTICKS,
        20,vh-124,vw-208,34,screen,(HMENU)(INT_PTR)ID_TIMELINE,NULL,NULL);
    if(timeline_slider){
        SendMessageW(timeline_slider,TBM_SETRANGE,TRUE,MAKELONG(0,10000));
        SendMessageW(timeline_slider,TBM_SETPOS,TRUE,0);
        EnableWindow(timeline_slider,FALSE);
    }
    timeline_label=CreateWindowExW(0,L"STATIC",L"00:00 / --:--",
        WS_CHILD|WS_VISIBLE|SS_CENTER|SS_CENTERIMAGE,
        vw-184,vh-123,173,32,screen,NULL,NULL,NULL);
    if(timeline_label)SendMessageW(timeline_label,WM_SETFONT,(WPARAM)detail_font,TRUE);
    mute_btn=CreateWindowExW(0,L"BUTTON",L"ÁUDIO",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,
        592,vh-57,68,40,screen,(HMENU)(INT_PTR)ID_MUTE,NULL,NULL);
    volume_slider=CreateWindowExW(0,TRACKBAR_CLASSW,L"Volume",
        WS_CHILD|WS_VISIBLE|WS_TABSTOP|TBS_HORZ|TBS_NOTICKS,
        670,vh-52,135,30,screen,(HMENU)(INT_PTR)ID_VOLUME,NULL,NULL);
    if(volume_slider){
        SendMessageW(volume_slider,TBM_SETRANGE,TRUE,MAKELONG(0,200));
        int volume=v_audio_get_volume(mp);
        SendMessageW(volume_slider,TBM_SETPOS,TRUE,volume>=0?volume:100);
    }
    options_btn=CreateWindowExW(0,L"BUTTON",L"OPÇÕES",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,
        vw-368,vh-175,106,33,screen,(HMENU)(INT_PTR)ID_OPTIONS,NULL,NULL);
    audio_btn=CreateWindowExW(0,L"BUTTON",L"FAIXA DE ÁUDIO",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,
        vw-253,vh-175,108,33,screen,(HMENU)(INT_PTR)ID_AUDIO,NULL,NULL);
    subtitle_btn=CreateWindowExW(0,L"BUTTON",L"LEGENDAS",WS_CHILD|WS_VISIBLE|BS_OWNERDRAW,
        vw-137,vh-175,117,33,screen,(HMENU)(INT_PTR)ID_SUBS,NULL,NULL);
    HWND controls[]={rewind_btn,pause_btn,minus_btn,reset_btn,plus_btn,
                     vol_down_btn,vol_up_btn,mute_btn,exit_btn,audio_btn,subtitle_btn,options_btn};
    for(int i=0;i<12;i++)style_button(controls[i]);
    refresh_speed();SendMessageW(screen,WM_SIZE,0,0);
    ShowWindow(setup,SW_HIDE);SetFocus(screen);
    v_media_player_set_hwnd(mp,video_window);
    v_video_set_key_input(mp,0);v_video_set_mouse_input(mp,0);
    if(v_media_player_play(mp)!=0){finish(L"Não foi possível iniciar a reprodução.");return;}
    SetThreadExecutionState(ES_CONTINUOUS|ES_SYSTEM_REQUIRED|ES_DISPLAY_REQUIRED);
    last=GetTickCount64();session_start=last;SetTimer(screen,1,250,NULL);
}
static LRESULT CALLBACK setup_proc(HWND h,UINT m,WPARAM w,LPARAM l){
    if(m==WM_COMMAND){
        int cid=LOWORD(w);
        if(cid==1&&HIWORD(w)==BN_CLICKED){start();return 0;}
        if(HIWORD(w)==BN_CLICKED && cid>=ID_MODE_BASE&&cid<ID_MODE_BASE+4){
            if(!focus_dedicated){
                SendMessageW(modebox,CB_SETCURSEL,cid-ID_MODE_BASE,0);save_settings();refresh_mode_cards();
            }
            return 0;
        }
        if(HIWORD(w)==BN_CLICKED&&cid>=ID_QUICK_BASE&&cid<ID_QUICK_BASE+4){
            WCHAR v[12];swprintf(v,12,L"%d",quick_values[cid-ID_QUICK_BASE]);
            SetWindowTextW(edit,v);save_settings();refresh_quick_buttons();return 0;
        }
        if(cid==404&&HIWORD(w)==EN_CHANGE){refresh_quick_buttons();return 0;}
    }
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
        HPEN edge=CreatePen(PS_SOLID,1,RGB(44,63,85));
        HGDIOBJ oldp=SelectObject(dc,edge),oldb=SelectObject(dc,card_brush);
        RoundRect(dc,dp(24),dp(156),dp(610),dp(582),dp(23),dp(23));
        RoundRect(dc,dp(623),dp(156),dp(915),dp(582),dp(23),dp(23));
        SelectObject(dc,oldb);SelectObject(dc,oldp);DeleteObject(edge);
        /* Native edit control with a Fluent-like rounded container instead
           of a dated 3D sunken client edge. */
        HBRUSH inputbrush=CreateSolidBrush(RGB(30,46,70));
        HPEN inputpen=CreatePen(PS_SOLID,1,RGB(70,94,118));
        HGDIOBJ ob=SelectObject(dc,inputbrush),op=SelectObject(dc,inputpen);
        RoundRect(dc,dp(641),dp(221),dp(896),dp(279),dp(14),dp(14));
        SelectObject(dc,ob);SelectObject(dc,op);
        DeleteObject(inputbrush);DeleteObject(inputpen);
        HBRUSH line=CreateSolidBrush(RGB(45,212,191));
        RECT accent={dp(38),dp(143),dp(174),dp(148)};FillRect(dc,&accent,line);DeleteObject(line);
        HICON logo=LoadIconW(GetModuleHandleW(NULL),MAKEINTRESOURCEW(1));
        if(logo)DrawIconEx(dc,dp(36),dp(37),logo,dp(67),dp(67),0,NULL,DI_NORMAL);
        SetBkMode(dc,TRANSPARENT);SetTextColor(dc,RGB(132,157,179));
        HFONT oldfont=(HFONT)SelectObject(dc,detail_font);
        RECT foot={dp(31),dp(612),dp(910),dp(642)};
        DrawTextW(dc,L"FOCO É UM COMPROMISSO   •   MODO DEDICADO = JANELAS SEPARADAS, NÃO BLOQUEIO DE SEGURANÇA",-1,
                  &foot,DT_SINGLELINE|DT_VCENTER|DT_CENTER);
        SelectObject(dc,oldfont);
        EndPaint(h,&paint);return 0;
    }
    if(m==WM_ERASEBKGND){RECT rc;GetClientRect(h,&rc);FillRect((HDC)w,&rc,setup_brush);return 1;}
    if(m==WM_DESTROY){if(setup_font)DeleteObject(setup_font);
        if(title_font)DeleteObject(title_font);
        if(setup_brush)DeleteObject(setup_brush);
        if(card_brush)DeleteObject(card_brush);if(field_brush)DeleteObject(field_brush);
        if(detail_font)DeleteObject(detail_font);if(subhead_font)DeleteObject(subhead_font);
        PostQuitMessage(0);return 0;}
    return DefWindowProcW(h,m,w,l);
}
int WINAPI wWinMain(HINSTANCE i,HINSTANCE p,PWSTR cmd,int show){
    (void)p;(void)cmd;(void)show;
    SetProcessDPIAware();
    INITCOMMONCONTROLSEX common={sizeof(common),ICC_BAR_CLASSES|ICC_WIN95_CLASSES};
    InitCommonControlsEx(&common);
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
    HDC dc=GetDC(NULL);int d=GetDeviceCaps(dc,LOGPIXELSX);ReleaseDC(NULL,dc);
    /* Keep the preparation window visible at 125–200% display scale. */
    int availw=GetSystemMetrics(SM_CXSCREEN)-24;
    int availh=GetSystemMetrics(SM_CYSCREEN)-62;
    if(availw>0 && MulDiv(944,d,96)>availw)d=MulDiv(availw,96,944);
    if(availh>0 && MulDiv(686,d,96)>availh)d=MulDiv(availh,96,686);
    if(d<72)d=72;
    ui_dpi=d;
#define S(v) MulDiv(v,d,96)
    setup_font=CreateFontW(-S(16),0,0,0,FW_NORMAL,FALSE,FALSE,FALSE,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI");
    title_font=CreateFontW(-S(30),0,0,0,FW_BOLD,FALSE,FALSE,FALSE,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI");
    detail_font=CreateFontW(-S(13),0,0,0,FW_NORMAL,FALSE,FALSE,FALSE,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI");
    subhead_font=CreateFontW(-S(18),0,0,0,FW_SEMIBOLD,FALSE,FALSE,FALSE,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI");
    int ww=S(944),hh=S(686);
    setup=CreateWindowExW(0,L"FocusSetup",L"Focus Player  |  Nova sessão de estudo",
        WS_OVERLAPPED|WS_CAPTION|WS_SYSMENU|WS_VISIBLE,
        (GetSystemMetrics(SM_CXSCREEN)-ww)/2,(GetSystemMetrics(SM_CYSCREEN)-hh)/2,ww,hh,NULL,NULL,i,NULL);
    HWND title=CreateWindowExW(0,L"STATIC",L"Focus Player",WS_CHILD|WS_VISIBLE,
        S(125),S(27),S(750),S(54),setup,NULL,i,NULL);
    HWND subtitle=CreateWindowExW(0,L"STATIC",L"Crie sua sessão e mantenha a atenção no que importa.",
        WS_CHILD|WS_VISIBLE,S(128),S(92),S(750),S(26),setup,NULL,i,NULL);
    level_label=CreateWindowExW(0,L"STATIC",L"ESCOLHA SEU RITMO",WS_CHILD|WS_VISIBLE,
        S(48),S(178),S(480),S(31),setup,NULL,i,NULL);
    duration_label=CreateWindowExW(0,L"STATIC",L"DEFINA A DURAÇÃO",WS_CHILD|WS_VISIBLE,
        S(649),S(185),S(235),S(31),setup,NULL,i,NULL);
    modebox=CreateWindowExW(0,L"COMBOBOX",L"",WS_CHILD|CBS_DROPDOWNLIST,
        0,0,1,1,setup,NULL,i,NULL);
    SendMessageW(modebox,CB_ADDSTRING,0,(LPARAM)L"Normal");
    SendMessageW(modebox,CB_ADDSTRING,0,(LPARAM)L"Leve");
    SendMessageW(modebox,CB_ADDSTRING,0,(LPARAM)L"Moderado");
    SendMessageW(modebox,CB_ADDSTRING,0,(LPARAM)L"Intenso");
    for(int k=0;k<4;k++){
        int col=k%2,row=k/2;
        mode_cards[k]=CreateWindowExW(0,L"BUTTON",mode_titles[k],WS_CHILD|WS_VISIBLE|WS_TABSTOP|BS_OWNERDRAW,
            S(48+col*271),S(226+row*123),S(252),S(109),setup,(HMENU)(INT_PTR)(ID_MODE_BASE+k),i,NULL);
        style_button(mode_cards[k]);
    }
    edit=CreateWindowExW(0,L"EDIT",L"25",
        WS_CHILD|WS_VISIBLE|WS_TABSTOP|ES_NUMBER|ES_AUTOHSCROLL,
        S(655),S(236),S(226),S(31),setup,(HMENU)(INT_PTR)404,i,NULL);
    if(edit){
        SendMessageW(edit,EM_SETMARGINS,EC_LEFTMARGIN|EC_RIGHTMARGIN,MAKELPARAM(10,10));
        SetWindowTheme(edit,L"Explorer",NULL);
    }
    HWND minutes_suffix=CreateWindowExW(0,L"STATIC",
        L"0 = até o fim do vídeo.\nIntenso: minutos são meta, não limite.",
        WS_CHILD|WS_VISIBLE,S(651),S(285),S(240),S(44),setup,NULL,i,NULL);
    for(int k=0;k<4;k++){
        WCHAR t[16];swprintf(t,16,L"%d min",quick_values[k]);
        quick_buttons[k]=CreateWindowExW(0,L"BUTTON",t,
            WS_CHILD|WS_VISIBLE|WS_TABSTOP|BS_OWNERDRAW,
            S(648+k*61),S(341),S(56),S(39),setup,(HMENU)(INT_PTR)(ID_QUICK_BASE+k),i,NULL);
        style_button(quick_buttons[k]);
    }
    HWND button=CreateWindowExW(0,L"BUTTON",focus_dedicated?L"INICIAR SESSÃO":L"ESCOLHER VÍDEO E INICIAR",
        WS_CHILD|WS_VISIBLE|WS_TABSTOP|BS_DEFPUSHBUTTON|BS_OWNERDRAW,
        S(647),S(411),S(242),S(61),setup,(HMENU)(INT_PTR)1,i,NULL);
    style_button(button);
    note_label=CreateWindowExW(0,L"STATIC",focus_dedicated?
        L"AMBIENTE DEDICADO\nTela sempre no topo até concluir o vídeo.\nEsc: saída de emergência.":
        L"MODO INTENSO\nSobreposição até o fim do vídeo.\nEsc: saída de emergência.",
        WS_CHILD|WS_VISIBLE,S(650),S(505),S(240),S(64),setup,NULL,i,NULL);
    HWND controls[]={title,subtitle,level_label,duration_label,edit,minutes_suffix,button,note_label};
    for(int k=0;k<8;k++){
        HFONT font=k==0?title_font:((k==2||k==3)?subhead_font:setup_font);
        SendMessageW(controls[k],WM_SETFONT,(WPARAM)font,TRUE);
    }
    BOOL dark=TRUE;
    DwmSetWindowAttribute(setup,20,&dark,sizeof(dark));
    load_settings();refresh_mode_cards();refresh_quick_buttons();
    if(focus_dedicated){
        /* The isolated desktop always runs a focus configuration. */
        SendMessageW(modebox,CB_SETCURSEL,3,0);
        EnableWindow(modebox,FALSE);
        for(int k=0;k<3;k++)EnableWindow(mode_cards[k],FALSE);
        refresh_mode_cards();
    }
    MSG m;
    while(GetMessageW(&m,NULL,0,0)>0){
        /* Per-process keyboard routing works even when a child button or
           slider has focus. It is not a global keyboard hook. */
        if(mp&&screen&&m.message==WM_KEYDOWN &&
           (m.hwnd==screen||IsChild(screen,m.hwnd)) &&
           (m.wParam==VK_ESCAPE||m.wParam==VK_F11||m.wParam==VK_F12||
            m.wParam==VK_PRIOR||m.wParam==VK_NEXT)){
            SendMessageW(screen,WM_KEYDOWN,m.wParam,m.lParam);
            continue;
        }
        TranslateMessage(&m);DispatchMessageW(&m);
    }
    return 0;
}
