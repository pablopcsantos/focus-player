from pathlib import Path
s = Path("src/focus_player.c").read_text(encoding="utf-8")
for forbidden in ("WH_KEYBOARD_LL", "SetWindowsHookEx", "BlockInput(", "HWND_TOPMOST", "SetForegroundWindow("):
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
assert icon[:4] == b"\\x00\\x00\\x01\\x00" and icon[4] >= 5
