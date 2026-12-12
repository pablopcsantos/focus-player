from pathlib import Path
s = Path("src/focus_player.c").read_text(encoding="utf-8")
for forbidden in ("WH_KEYBOARD_LL", "SetWindowsHookEx", "BlockInput(", "HWND_TOPMOST", "SetForegroundWindow("):
    assert forbidden not in s, f"Prohibited global blocking: {forbidden}"
for required in ("libvlc_", "WM_ACTIVATEAPP", "RegSetValueExW", "VK_ESCAPE"):
    assert required in s, f"Missing feature: {required}"
print("Static checks passed")
