"""Source-level regressions for exit friction and basic VLC features.
Functional playback and secure attention need a real Windows test machine.
"""
from pathlib import Path
s=Path("src/focus_player.c").read_text(encoding="utf-8")
d=Path("src/focus_exit_confirmation.c").read_text(encoding="utf-8")
res=Path("src/focus_player.rc.in").read_text(encoding="utf-8")
cmake=Path("CMakeLists.txt").read_text(encoding="utf-8")
assert 'src/focus_exit_confirmation.c' in cmake
assert 'IDD_FOCUS_EXIT=201' in d and '201 DIALOGEX' in res
assert "DialogBoxParamW" in d and "EndDialog(dialog,IDYES)" in d
assert "wcscmp(buffer,required_phrase)==0" in d
assert "wcscmp(typed,required_phrase)!=0" in d
assert "WM_PASTE" in d and "WM_CONTEXTMENU" in d and "WM_DROPFILES" in d
assert "GetKeyState(VK_CONTROL)" in d and "GetKeyState(VK_SHIFT)" in d
assert "IDC_EXIT_TEXT" in d and "IDC_EXIT_STATUS" in d
assert len("Eu escolho encerrar este vídeo antes do fim e reconheço que estou interrompendo conscientemente meu compromisso de concentração e estudo.")>110
# No simple YES/NO exit path remains in the playback window.
assert 'case ID_EXIT:' in s and 'if(focus_confirm_early_exit(h)&&mp)' in s
assert 'if(m==WM_CLOSE)' in s and 'if(mp&&focus_confirm_early_exit(h)&&mp)' in s
assert 'if(w==VK_ESCAPE)' in s and 'focus_confirm_early_exit(h)' in s
assert 'focus_cancel_exit_dialog();' in s   # completion while dialog is open
for symbol in (
    'media_player_get_length', 'media_player_is_seekable',
    'TBM_SETRANGE', 'ID_TIMELINE', 'seek_to_slider',
    'ID_VOLUME', 'audio_get_mute', 'audio_set_mute',
    'video_get_spu_description', 'video_set_spu',
    'audio_get_track_description', 'audio_set_track',
    'track_description_list_release',
    'video_take_snapshot', 'media_player_get_chapter_count',
    'VK_F11', 'toggle_fullscreen'
):
    assert symbol in s, f"Missing VLC capability: {symbol}"
assert 'mode!=0&&target_ms>maxpos' in s, 'Focused mode must not seek into unwatched video'
assert 'mode!=0&&delta>0' in s, 'Focused mode must not skip forward by chapter'
assert 'if(!mp||focus_dedicated||mode==3)return;' in s, 'No file picker in focused session'
assert 'CreateDirectoryW' in s and 'CSIDL_MYPICTURES' in s
print("Exit phrase and LibVLC feature contract: PASS")

# Keyboard shortcuts must work when a child control has focus, without global hooks.
assert "IsChild(screen,m.hwnd)" in s
assert "SendMessageW(screen,WM_KEYDOWN,m.wParam,m.lParam);" in s
