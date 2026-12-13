#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <commctrl.h>
#include <dwmapi.h>
#include <uxtheme.h>
#include <wchar.h>
#include "focus_exit_confirmation.h"

enum { IDD_FOCUS_EXIT=201, IDC_EXIT_TEXT=2001, IDC_EXIT_PHRASE=2002,
       IDC_EXIT_STATUS=2003 };
static HWND active_dialog;
static HBRUSH dark_brush,field_brush;
static HFONT dialog_font;

/* Deliberately long, but never an irreversible lock: Windows secure
   attention and process recovery remain available to the user. */
static const WCHAR required_phrase[]=
    L"Eu escolho encerrar este vídeo antes do fim e reconheço que estou "
    L"interrompendo conscientemente meu compromisso de concentração e estudo.";

static LRESULT CALLBACK typed_edit_proc(HWND h,UINT msg,WPARAM w,LPARAM l,
                                        UINT_PTR subclass_id,DWORD_PTR ref){
    (void)ref;
    if(msg==WM_PASTE||msg==WM_CONTEXTMENU||msg==WM_DROPFILES||
       (msg==WM_KEYDOWN&&((w==VK_INSERT&&(GetKeyState(VK_SHIFT)&0x8000))||
                        (w=='V'&&(GetKeyState(VK_CONTROL)&0x8000))))||
       (msg==WM_CHAR&&(w==22||w=='\r'||w=='\n'))){
        MessageBeep(MB_ICONEXCLAMATION);
        return 0;
    }
    if(msg==WM_NCDESTROY)RemoveWindowSubclass(h,typed_edit_proc,subclass_id);
    return DefSubclassProc(h,msg,w,l);
}
static void check_phrase(HWND dialog){
    WCHAR buffer[512]={0};
    GetDlgItemTextW(dialog,IDC_EXIT_TEXT,buffer,512);
    BOOL correct=wcscmp(buffer,required_phrase)==0;
    EnableWindow(GetDlgItem(dialog,IDOK),correct);
    SetDlgItemTextW(dialog,IDC_EXIT_STATUS,correct?
        L"Frase correta. Você pode encerrar a sessão.":
        L"Digite a frase completa. Colar texto não é permitido.");
}
static INT_PTR CALLBACK exit_dialog_proc(HWND dialog,UINT msg,WPARAM w,LPARAM l){
    (void)l;
    switch(msg){
        case WM_INITDIALOG:{
            active_dialog=dialog;
            dark_brush=CreateSolidBrush(RGB(17,25,41));
            field_brush=CreateSolidBrush(RGB(35,49,70));
            dialog_font=CreateFontW(-18,0,0,0,FW_NORMAL,FALSE,FALSE,FALSE,
                                   DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI");
            BOOL dark=TRUE;
            DwmSetWindowAttribute(dialog,20,&dark,sizeof(dark));
            SetDlgItemTextW(dialog,IDC_EXIT_PHRASE,required_phrase);
            HWND edit=GetDlgItem(dialog,IDC_EXIT_TEXT);
            SendMessageW(edit,EM_LIMITTEXT,360,0);
            SetWindowSubclass(edit,typed_edit_proc,1,0);
            SetWindowTheme(edit,L"Explorer",NULL);
            const int ids[]={IDC_EXIT_TEXT,IDC_EXIT_PHRASE,IDC_EXIT_STATUS,IDOK,IDCANCEL};
            for(int i=0;i<5;i++){
                HWND h=GetDlgItem(dialog,ids[i]);
                if(h)SendMessageW(h,WM_SETFONT,(WPARAM)dialog_font,TRUE);
            }
            check_phrase(dialog);
            SetFocus(edit);
            return FALSE;
        }
        case WM_ERASEBKGND:{
            RECT r;GetClientRect(dialog,&r);
            HDC dc=(HDC)w;
            if(dark_brush)FillRect(dc,&r,dark_brush);
            else FillRect(dc,&r,(HBRUSH)GetStockObject(BLACK_BRUSH));
            return TRUE;
        }
        case WM_DRAWITEM:{
            DRAWITEMSTRUCT *d=(DRAWITEMSTRUCT*)l;
            if(!d || (d->CtlID!=IDOK && d->CtlID!=IDCANCEL))break;
            BOOL disabled=(d->itemState&ODS_DISABLED)!=0;
            COLORREF fill=d->CtlID==IDOK?RGB(15,156,144):RGB(38,54,77);
            if(disabled)fill=RGB(46,57,72);
            else if(d->itemState&ODS_SELECTED)fill=d->CtlID==IDOK?RGB(13,112,107):RGB(31,43,64);
            RECT rect=d->rcItem;
            HBRUSH brush=CreateSolidBrush(fill);
            HPEN outline=CreatePen(PS_SOLID,1,disabled?RGB(60,72,84):RGB(76,124,132));
            HGDIOBJ oldb=SelectObject(d->hDC,brush),oldp=SelectObject(d->hDC,outline);
            RoundRect(d->hDC,rect.left+1,rect.top+1,rect.right-1,rect.bottom-1,14,14);
            SelectObject(d->hDC,oldb);SelectObject(d->hDC,oldp);
            DeleteObject(brush);DeleteObject(outline);
            SetBkMode(d->hDC,TRANSPARENT);
            SetTextColor(d->hDC,disabled?RGB(146,157,172):RGB(248,252,255));
            HFONT oldfont=(HFONT)SelectObject(d->hDC,dialog_font);
            WCHAR title[80];GetWindowTextW(d->hwndItem,title,80);
            DrawTextW(d->hDC,title,-1,&rect,DT_CENTER|DT_VCENTER|DT_SINGLELINE);
            SelectObject(d->hDC,oldfont);
            if(d->itemState&ODS_FOCUS){
                RECT focus=rect;InflateRect(&focus,-5,-5);DrawFocusRect(d->hDC,&focus);
            }
            return TRUE;
        }
        case WM_COMMAND:{
            int id=LOWORD(w);
            if(id==IDC_EXIT_TEXT&&HIWORD(w)==EN_CHANGE){check_phrase(dialog);return TRUE;}
            if(id==IDOK){
                WCHAR typed[512]={0};GetDlgItemTextW(dialog,IDC_EXIT_TEXT,typed,512);
                if(wcscmp(typed,required_phrase)!=0){check_phrase(dialog);return TRUE;}
                EndDialog(dialog,IDYES);return TRUE;
            }
            if(id==IDCANCEL){EndDialog(dialog,IDCANCEL);return TRUE;}
            break;
        }
        case WM_CLOSE:EndDialog(dialog,IDCANCEL);return TRUE;
        case WM_CTLCOLORSTATIC:{
            HDC dc=(HDC)w;SetBkMode(dc,TRANSPARENT);
            SetTextColor(dc,RGB(226,234,245));
            return (INT_PTR)dark_brush;
        }
        case WM_CTLCOLOREDIT:{
            HDC dc=(HDC)w;SetBkColor(dc,RGB(35,49,70));
            SetTextColor(dc,RGB(250,252,255));
            return (INT_PTR)field_brush;
        }
        case WM_DESTROY:
            active_dialog=NULL;
            if(dialog_font){DeleteObject(dialog_font);dialog_font=NULL;}
            if(dark_brush){DeleteObject(dark_brush);dark_brush=NULL;}
            if(field_brush){DeleteObject(field_brush);field_brush=NULL;}
            return TRUE;
    }
    return FALSE;
}
BOOL focus_confirm_early_exit(HWND owner){
    if(active_dialog)return FALSE;
    INT_PTR result=DialogBoxParamW(GetModuleHandleW(NULL),
                                  MAKEINTRESOURCEW(IDD_FOCUS_EXIT),owner,
                                  exit_dialog_proc,0);
    return result==IDYES;
}
void focus_cancel_exit_dialog(void){
    if(active_dialog&&IsWindow(active_dialog))EndDialog(active_dialog,IDCANCEL);
}
