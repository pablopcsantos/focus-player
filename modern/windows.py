"""Pequena integração opcional com aparência nativa escura do Windows 11."""
import os


def dark_titlebar(widget) -> bool:
    """Solicita título escuro ao DWM; falhas não impedem abrir a janela."""
    if os.name != "nt":
        return False
    try:
        import ctypes
        handle = ctypes.c_void_p(int(widget.winId()))
        enabled = ctypes.c_int(1)
        library = ctypes.windll.dwmapi
        for attribute in (20, 19):  # Windows 11, fallback Windows 10 recente
            if library.DwmSetWindowAttribute(
                handle, attribute, ctypes.byref(enabled), ctypes.sizeof(enabled)
            ) == 0:
                return True
    except (AttributeError, OSError, TypeError, ValueError):
        pass
    return False
