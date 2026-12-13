from pathlib import Path
s = Path("src/focus_player.c").read_text(encoding="utf-8")
# Win32 TOPMOST is now intentionally allowed only for the voluntary Intenso
# overlay. Global keyboard hooks, BlockInput and forced foreground remain banned.
for forbidden in ("WH_KEYBOARD_LL", "SetWindowsHookEx", "BlockInput(", "SetForegroundWindow("):
    assert forbidden not in s, f"Prohibited global blocking: {forbidden}"
for required in ("libvlc_", "WM_ACTIVATEAPP", "RegSetValueExW", "VK_ESCAPE"):
    assert required in s, f"Missing feature: {required}"
print("Static checks passed")

# A focus desktop must choose media before switching desktops.
launcher = Path("src/focus_desktop.c").read_text(encoding="utf-8")
assert launcher.index("GetOpenFileNameW") < launcher.index("SwitchDesktop(isolated)")
assert " --focus-file " in launcher
assert "SwitchDesktop(original)" in launcher
assert "TerminateProcess(pi.hProcess" in launcher   # failure recovery
assert "media_player_set_rate" in s
assert "focus_dedicated" in s
assert "DwmSetWindowAttribute" in s
assert "assets/focus-player.ico" in Path("CMakeLists.txt").read_text(encoding="utf-8")
icon = Path("assets/focus-player.ico").read_bytes()
assert icon[:4] == b"\x00\x00\x01\x00" and icon[4] >= 5

# New interface must retain keyboard-accessible choice, quick minutes,
# visible playback controls, and the non-shell Win32 desktop strategy.
assert "ID_MODE_BASE" in s and "draw_mode_card" in s
assert "quick_values[4]={15,25,45,60}" in s
assert "ID_VOL_UP" in s and "ID_VOL_DOWN" in s and "ID_REWIND" in s
assert "JOB_OBJECT_LIMIT_ACTIVE_PROCESS" in launcher
assert "JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE" in launcher
assert "CreateDesktopW" in launcher and "SwitchDesktop(original)" in launcher
audit = Path("scripts/New-FocusAuditPolicy.ps1").read_text(encoding="utf-8")
assert "EnforcementMode','AuditOnly" in audit
assert "Get-LocalGroupMember" in audit and "Get-LocalUser" in audit
assert "Set-AppLockerPolicy -XMLPolicy" not in audit  # never enforce in this phase
print("Focus UI, recovery and audit-only policy checks passed")

# Dedicated launch must fail closed rather than silently discard Job Object
assert "Continue without job confinement" not in launcher
assert "if(!AssignProcessToJobObject(job,pi.hProcess))" in launcher
assert launcher.index("if(!AssignProcessToJobObject") < launcher.index("ResumeThread(pi.hThread)")
assert "O modo dedicado foi cancelado" in launcher

# Playback speed has a VLC-style continuous logarithmic slider, preset menu,
# fine adjustments, a reset key and a remembered speed preference.
for snippet in ("TRACKBAR_CLASSW", "TBM_GETPOS", "TrackPopupMenu", "powf(", "logf(", "RatePercent", "show_speed_menu", "set_rate_percent(100,0)"):
    assert snippet in s, f"Missing VLC-style speed control: {snippet}"
for snippet in ("SetWindowSubclass", "GradientFill", "WM_MOUSELEAVE", "rounded"):
    assert snippet in s or snippet=="rounded" and "paint_pill" in s
assert "msimg32" in Path("CMakeLists.txt").read_text(encoding="utf-8")
assert "FP_MANIFEST_PATH" in Path("src/focus_player.rc.in").read_text(encoding="utf-8")
assert "Microsoft.Windows.Common-Controls" in Path("assets/focus-player.manifest").read_text(encoding="utf-8")
probe=Path("scripts/Verificar-Politicas-Windows.ps1").read_text(encoding="utf-8")
assert " -lp -json" in probe and "-up" not in probe and "-rp" not in probe
import re
assert re.search(r"(?im)^\\s*(?:&\\s*)?(?:Set-AppLockerPolicy|Start-Service)\\b",probe) is None
print("VLC-speed, Fluent controls and read-only policy probe checks passed")

# Voluntary topmost overlay: limited to Intenso and removed on session finish.
assert "overlay_mode=(mode==3);" in s
assert "WS_EX_TOPMOST" in s
assert "SetWindowPos(screen,HWND_TOPMOST" in s
assert "SetWindowPos(screen,HWND_NOTOPMOST" in s
assert "if(limit&&watched>=limit&&!overlay_mode)" in s
assert "state==ENDED" in s and "state==FAILED" in s
assert "VK_ESCAPE" in s and "saída de emergência" in s
assert "SWP_NOACTIVATE" in s  # never steal focus in a loop
assert "WM_DISPLAYCHANGE" in s
print("Intenso: TOPMOST overlay lifecycle and emergency-exit checks passed")
