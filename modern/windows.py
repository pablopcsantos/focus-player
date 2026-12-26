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


def startup_state(enable: bool | None = None) -> tuple[bool, bool]:
    """Return (enabled, editable) from Windows, without caching policy in QSettings."""
    if os.name != "nt":
        return False, False
    import asyncio

    async def access():
        from winrt.windows.applicationmodel import StartupTask, StartupTaskState
        task = await StartupTask.get_async("FocusPlayerStartup")
        if enable is True and task.state == StartupTaskState.DISABLED:
            await task.request_enable_async()
        elif enable is False and task.state == StartupTaskState.ENABLED:
            task.disable()
        state = task.state
        return (state in (StartupTaskState.ENABLED, StartupTaskState.ENABLED_BY_POLICY),
                state in (StartupTaskState.ENABLED, StartupTaskState.DISABLED))

    try:
        return asyncio.run(asyncio.wait_for(access(), timeout=5))
    except (ImportError, OSError, RuntimeError, ValueError, AttributeError):
        # Source previews have no package identity or registered startup task.
        return False, False
